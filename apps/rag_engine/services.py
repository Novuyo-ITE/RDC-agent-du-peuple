"""
Core RAG Service & LangChain Pipeline for DRC Government Digital Assistant.
Features:
1. Native Local Ollama ChatOllama client (qwen2.5:7b) with a 24-hour keep-alive.
2. Zero-Hallucination, Multi-lingual System Prompt with Code-Switching (French, Lingala, DRC Swahili).
3. Hybrid Vector Retrieval (BAAI/bge-m3 + pgvector) and Fallback Tool Calling (Tavily & MCP).
4. Mandatory FRD v1.1 Source Verification metadata synthesis.
5. Streaming token generator for WebSockets and Server-Sent Events (SSE).
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional, Generator
from datetime import datetime
from threading import Lock
import time
from .citations import cited_sources, citation_chunks, numbered_citation_chunks, validate_citation_paragraphs, answer_references
from .generation_guard import bounded_chunks
from .geographic_scope import DRC_SCOPE_INSTRUCTIONS
from .source_briefs import source_excerpt, snapshot_source_passages

from django.conf import settings
from django.utils import timezone

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_ollama import ChatOllama

from apps.rag_engine.models import KnowledgeBase, DocumentChunk, OfficialServiceRegistry, QueryAuditLog
from apps.rag_engine.mcp_tools import RAG_AGENT_TOOLS, format_mandatory_citation, TavilyDRCSearchTool

logger = logging.getLogger(__name__)


def generation_sources(sources):
    """Prioritise illustrated recent evidence in the model's writing plan."""
    from django.utils.dateparse import parse_datetime, parse_date
    from datetime import datetime, time
    now = timezone.now()
    def rank(source):
        raw = source.get('published_at') or ''
        try:
            published = parse_datetime(raw)
            if published is None and parse_date(raw):
                published = datetime.combine(parse_date(raw), time.min)
            if published and timezone.is_naive(published):
                published = timezone.make_aware(published)
        except (TypeError, ValueError):
            published = None
        dated = bool(published and published <= now)
        return (dated, published.timestamp() if dated else 0, bool(source.get('image_url')))
    return sorted(sources or [], key=rank, reverse=True)

# Singleton instances for GPU memory efficiency
_LLM_INSTANCE = None
_LINGALA_LLM_INSTANCE = None
_EMBEDDER_INSTANCE = None
_EMBEDDER_LOCK = Lock()
_EMBEDDER_RETRY_AT = 0.0


def get_embedding_model():
    """Load once per process, even when requests arrive concurrently."""
    global _EMBEDDER_INSTANCE, _EMBEDDER_RETRY_AT
    if _EMBEDDER_INSTANCE is not None:
        return _EMBEDDER_INSTANCE
    with _EMBEDDER_LOCK:
        if _EMBEDDER_INSTANCE is not None:
            return _EMBEDDER_INSTANCE
        if time.monotonic() < _EMBEDDER_RETRY_AT:
            return None
        model_name = getattr(settings, 'EMBEDDING_MODEL_NAME', 'BAAI/bge-m3')
        try:
            from sentence_transformers import SentenceTransformer
            logger.info('Loading embedding model %s once in process %s', model_name, os.getpid())
            try:
                model = SentenceTransformer(model_name, local_files_only=True)
            except Exception:
                if not getattr(settings, 'EMBEDDING_ALLOW_DOWNLOAD', False):
                    raise
                model = SentenceTransformer(model_name)
            _EMBEDDER_INSTANCE = model
            return model
        except Exception:
            _EMBEDDER_RETRY_AT = time.monotonic() + 300
            logger.warning('Embedding model unavailable; using other sources. Next loading attempt in five minutes.')
            return None


def get_llm_provider():
    """Resolve the explicit override or development/production default."""
    from django.core.exceptions import ImproperlyConfigured
    provider = settings.LLM_PROVIDER
    if provider == 'auto':
        return 'ollama' if settings.DEBUG else 'gemini'
    if provider not in ('ollama', 'gemini'):
        raise ImproperlyConfigured('LLM_PROVIDER must be auto, ollama, or gemini.')
    return provider


def get_chat_ollama(user_language: str = "fr"):
    """
    Initializes and returns the persistent LangChain ChatOllama client.
    Requests a 24-hour keep-alive from Ollama, configurable in settings.
    Ollama manages the model's lifetime independently of this Django process.
    """
    # Retain this entry point for existing callers; all languages use Gemini in production.
    if get_llm_provider() == 'gemini':
        from .gemini import get_gemini_chat
        return get_gemini_chat()
    global _LLM_INSTANCE, _LINGALA_LLM_INSTANCE
    lingala_model = getattr(settings, 'OLLAMA_LINGALA_MODEL', '')
    use_lingala = user_language == 'ln' and bool(lingala_model)
    instance = _LINGALA_LLM_INSTANCE if use_lingala else _LLM_INSTANCE
    if instance is None:
        base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
        model = lingala_model if use_lingala else getattr(settings, 'OLLAMA_MODEL', 'qwen2.5:7b')
        keep_alive = getattr(settings, 'OLLAMA_KEEP_ALIVE', '24h')
        temperature = getattr(settings, 'OLLAMA_TEMPERATURE', 0.2)
        num_ctx = getattr(settings, 'OLLAMA_NUM_CTX', 8192)

        logger.info(f"Initializing ChatOllama [model={model}, keep_alive={keep_alive}, url={base_url}]")
        instance = ChatOllama(
            base_url=base_url,
            model=model,
            reasoning=False,
            temperature=temperature,
            num_ctx=num_ctx,
            num_predict=1200,
            repeat_penalty=1.15,
            repeat_last_n=256,
            client_kwargs={'timeout': getattr(settings, 'OLLAMA_REQUEST_TIMEOUT', 300)},
            keep_alive=keep_alive,
        )
        if use_lingala:
            _LINGALA_LLM_INSTANCE = instance
        else:
            _LLM_INSTANCE = instance
    return instance


class DRCRagService:
    """Coordinate stored evidence, web research, and chat generation."""

    def __init__(self):
        self.llm = get_chat_ollama()

    def retrieve_context(self, query: str, top_k: int = 4, search_web: bool = True, *, focused: bool = False) -> Dict[str, Any]:
        """
        Retrieval from stored document text, the service catalogue, and optional web research.
        Every source entry carries an exact URL for citation in the LLM answer.
        """
        context_chunks = []
        sources = []
        is_official_service_match = False

        # Service directory entries identify sources; they are not procedural evidence.
        import re
        from django.db.models import Q
        from apps.rag_engine.official_service_portal import get_official_snapshot
        from .social_research import news_request
        explicit_news_request = news_request(query)
        terms = [term for term in re.findall(r"\w{4,}", query.lower())
                 if term not in {'comment', 'quelles', 'quels', 'obtenir', 'voudrais', 'service', 'demande', 'pour', 'avec', 'dans', 'faire'}]
        service_filter = Q()
        for term in terms:
            service_filter |= Q(service_name__icontains=term) | Q(service_code__icontains=term)
        matched_services = list(OfficialServiceRegistry.objects.filter(service_filter, is_active=True)[:2]) if terms else []
        for service in matched_services:
            snapshot = get_official_snapshot(service) if search_web and not focused else get_official_snapshot(service, allow_network=False)
            passages = snapshot_source_passages(snapshot, limit=16000)
            context_chunks.append(json.dumps({
                'service': service.service_name, 'institution': service.institution,
                'source_url': service.official_portal_url, 'source_checked_at': snapshot.get('checked_at'),
                'source_available': snapshot.get('available', False), 'supported_facts': snapshot.get('facts', {}),
                'source_text_excerpt': (snapshot.get('text') or '')[:16000] if snapshot.get('available') else '',
                'instruction': 'Use only these source-supported facts for fees, documents, deadlines and procedure. '
                               'Follow the published steps in order. Missing information is unknown; do not fill gaps '
                               'from memory, seed data or assumptions. Cite the page URL for each factual claim.',
            }, ensure_ascii=False))
            urls = {service.official_portal_url} if service.official_portal_url else set()
            for value in snapshot.get('facts', {}).values():
                for fact in value if isinstance(value, list) else [value]:
                    if isinstance(fact, dict) and fact.get('url'):
                        urls.add(fact['url'])
            for url in urls:
                sources.append({'institution': service.institution, 'title': service.service_name,
                                'url': url, 'verified_at': snapshot.get('checked_at', '')[:10],
                                'excerpt': source_excerpt(passages.get(url, '')), '_content': passages.get(url, ''),
                                'excerpt_label': 'Extrait de la page'})
        # 2. Check Verified Official News (Current events, Security in the East, Government briefings)
        from apps.rag_engine.models import OfficialNews
        news_q = Q()
        q_lower = query.lower()
        
        east_keywords = [
            'kivu', 'goma', 'sake', 'ituri', 'securite', 'sécurité', 'masisi', 'fardc', 'm23',
            'luanda', 'vita', 'bienye bina endeleya'
        ]
        is_news_or_east_query = any(re.search(r'(?<!\w)' + re.escape(k) + r'(?!\w)', q_lower)
                                    for k in east_keywords)
        is_news_or_east_query |= bool(re.search(r"(?:à|a|dans)\s+l['’]est\b|\best\s+(?:de|du|congolais)\b", q_lower))
        
        if is_news_or_east_query:
            news_q |= Q(category='securite') | Q(region__icontains='Est') | Q(region__icontains='Nord-Kivu') | Q(region__icontains='Ituri')

        stopwords = {'les', 'des', 'une', 'aux', 'sur', 'par', 'est', 'avec', 'dans', 'pour', 'contre', 'quel', 'quels', 'quelle', 'quelles',
                     'comment', 'combien', 'cette', 'cela', 'plus', 'sont', 'etre', 'être',
                     'actualité', 'actualite', 'actualités', 'actualites', 'dernière', 'derniere',
                     'dernières', 'dernieres', 'nouvelle', 'nouvelles', 'news', 'latest', 'information',
                     'informations', 'fait', 'faire', 'tout', 'tous', 'nous', 'vous', 'leur', 'leurs',
                     'rdc', 'congo', 'congolaises', 'congolaise', 'congolais', 'pays',
                     'the', 'and', 'for', 'what', 'about', 'from'}
        query_words = [w for w in re.findall(r"\w+", q_lower) if len(w) >= 3 and w not in stopwords]
        for w in query_words:
            news_q |= Q(title__icontains=w) | Q(summary__icontains=w) | Q(region__icontains=w)

        matched_news = []
        if is_news_or_east_query or query_words or explicit_news_request:
            from datetime import timedelta
            from django.db.models import Case, When, Value, IntegerField
            relevance = Value(0, output_field=IntegerField())
            for word in query_words:
                relevance = relevance + Case(When(title__icontains=word, then=Value(3)),
                    When(summary__icontains=word, then=Value(1)), default=Value(0), output_field=IntegerField())
            candidates = list(OfficialNews.objects.approved().filter(news_q, is_verified=True,
                published_at__lte=timezone.now()).annotate(topic_score=relevance).order_by('-topic_score', '-published_at')[:30])
            if candidates and candidates[0].topic_score >= 6:
                best_score = candidates[0].topic_score
                candidates = [n for n in candidates if n.topic_score >= max(3, best_score // 2)]
            # Prefer photographs among comparably fresh reports, never revive old news for a picture.
            recent_candidates = [n for n in candidates if n.published_at >= timezone.now() - timedelta(days=7)]
            pool = recent_candidates or candidates
            matched_news = sorted(pool, key=lambda n: (n.published_at, n.topic_score, bool(n.image_url)), reverse=True)[:3]
            for n in matched_news:
                news_content = (
                    f"[ARTICLE ENREGISTRÉ: {n.title}]\n"
                    f"Catégorie: {n.get_category_display()}\n"
                    f"Région: {n.region}\n"
                    f"Date: {n.published_at.strftime('%d/%m/%Y à %H:%M')}\n"
                    f"Source: {n.source_name}\n"
                    f"Résumé: {n.summary}\n"
                    f"Développements: {n.full_content}\n"
                    f"URL EXACTE DE LA SOURCE: {n.source_url}\n"
                )
                context_chunks.append(news_content)
                if not any(src.get("url") == n.source_url for src in sources):
                    sources.append({
                        "institution": n.source_name,
                        "title": n.title,
                        "url": n.source_url,
                        "image_url": n.image_url or '',
                        "source_kind": "news",
                        "region": n.region or '',
                        "excerpt": source_excerpt(n.summary or n.full_content),
                        "_content": n.full_content or n.summary or '',
                        "excerpt_label": "Résumé enregistré",
                        "published_at": n.published_at.isoformat(),
                        "verified_at": ""
                    })

        # 3. Check Verified Official DRC Portals Registry (the 30 verified official government portals)
        from apps.rag_engine.official_portals import find_matching_official_portals
        matched_portals = find_matching_official_portals(query, max_results=2)
        for p in matched_portals:
            p_content = (
                f"[PORTAIL GOUVERNEMENTAL OFFICIEL VÉRIFIÉ: {p['name']}]\n"
                f"Catégorie: {p['category']}\n"
                f"Missions & Attributions: {p['description']}\n"
                f"URL EXACTE DU SITE OFFICIEL: {p['url']}\n"
                "Type: annuaire institutionnel uniquement. Ne prouve aucune actualité, loi nouvelle ou annonce."
            )
            context_chunks.append(p_content)
            # Avoid duplicate URLs in sources
            if not any(src.get("url") == p["url"] for src in sources):
                sources.append({
                    "institution": p["name"],
                    "title": f"Portail officiel {p['name']}",
                    "url": p["url"],
                    "verified_at": "",
                    "source_kind": "directory",
                    "_content": p['description']
                })

        # This query filters stored chunks by text and does not use a vector.
        if query_words:
            try:
                relevant = Q()
                for word in query_words:
                    relevant |= Q(content__icontains=word) | Q(knowledge_base__title__icontains=word)
                chunks = DocumentChunk.objects.select_related('knowledge_base').filter(relevant)[:top_k] if query_words else []
                for chk in chunks:
                    exact_url = chk.knowledge_base.original_url
                    if not exact_url:
                        continue
                    context_chunks.append(
                        f"[EXTRAIT OFFICIEL - {chk.knowledge_base.institution}]\n"
                        f"Titre: {chk.knowledge_base.title}\n"
                        f"Contenu: {chk.content}\n"
                        f"URL EXACTE DU SITE OFFICIEL: {exact_url}\n"
                        f"Date de vérification: {chk.knowledge_base.verified_at.strftime('%d/%m/%Y')}"
                    )
                    if not any(src.get("url") == exact_url for src in sources):
                        sources.append({
                            "institution": chk.knowledge_base.institution,
                            "title": chk.knowledge_base.title,
                            "url": exact_url,
                            "excerpt": source_excerpt(chk.content),
                            "_content": chk.content,
                            "excerpt_label": "Extrait du document",
                            "verified_at": chk.knowledge_base.verified_at.strftime("%d/%m/%Y")
                        })
            except Exception as e:
                logger.warning(f"Vector search failed, falling back: {e}")

        if not search_web:
            return {'context_text': '\n\n'.join(context_chunks) if context_chunks else 'Aucun document interne trouvé.',
                    'sources': sources, 'fallback_used': False, 'has_context': bool(context_chunks),
                    'web_search_performed': False}

        # 4. Research the question from several independent perspectives.
        fallback_used = False
        logger.info('Starting %s web research', 'focused' if focused else 'multi-perspective')
        search_tool = TavilyDRCSearchTool(max_results=5)
        include_social = not focused and (explicit_news_request or bool(matched_news and matched_news[0].topic_score >= 6))
        social_results = []
        from .research_plan import merge_web_results, research_queries, search_perspectives
        social_search = None
        if include_social:
            from .social_research import search_live_x, stored_x_sources
            try:
                social_results = stored_x_sources(query_words)
            except Exception:
                logger.warning('Publications X enregistrées temporairement indisponibles', exc_info=True)
            social_search = lambda: search_live_x(query)
        queries = [query] if focused else research_queries(query)
        search_results, live_social = search_perspectives(search_tool, queries, social_search)
        social_results.extend(live_social)
        if include_social:
            social_urls = set()
            for post in social_results:
                url = post.get('url', '')
                if not url or url in social_urls or any(source.get('url') == url for source in sources):
                    continue
                social_urls.add(url)
                context_chunks.append(
                    f"[PUBLICATION X NON VÉRIFIÉE : {post['institution']}]\n"
                    f"URL exacte : {url}\n"
                    f"Date de publication : {post.get('published_at') or 'inconnue'}\n"
                    f"Date de découverte : {post.get('retrieved_at') or 'inconnue'}\n"
                    f"Texte de la publication ou extrait indexé : {post.get('text', '')}\n"
                    "Attribuer ces propos au compte, sans les présenter comme des faits confirmés.")
                sources.append({**post, '_content': post.get('text', '')})
        web_results = merge_web_results(search_results)
        if web_results:
            web_entries = []
            for r in generation_sources(web_results):
                title = r.get("title", "Portail Officiel")
                url   = r.get("url", "")
                from urllib.parse import urlsplit
                host = (urlsplit(url).hostname or '').lower().removeprefix('www.')
                if host in ('x.com', 'twitter.com', 'mobile.x.com', 'mobile.twitter.com'):
                    # X posts use the account-checked path above, never generic page images.
                    continue
                snippet = r.get("snippet", "")
                page_text = r.get("raw_content", "")
                if title and url and (snippet or page_text):
                    web_entries.append(
                        f"[RÉSULTAT WEB À VÉRIFIER: {title}]\n"
                        f"Source URL: {url}\n"
                        f"Date de publication: {r.get('published_at') or 'inconnue'}\n"
                        f"Photo de cet article disponible : {'oui' if r.get('image_url') else 'non'}\n"
                        f"Date de consultation: {r.get('retrieved_at') or timezone.now().isoformat()}\n"
                        f"Extrait de la source: {snippet}\n"
                        f"Contenu de la page récupérée (peut être partiel): {page_text[:1400]}"
                    )
                    if not any(src.get("url") == url for src in sources):
                        sources.append({
                            "institution": title[:60],
                            "title": title,
                            "url": url,
                            "image_url": r.get('image_url', ''),
                            "excerpt": source_excerpt(snippet or page_text),
                            "_content": page_text or snippet,
                            "excerpt_label": "Extrait retrouvé sur le web",
                            "published_at": r.get('published_at', ''),
                            "retrieved_at": r.get('retrieved_at') or timezone.now().isoformat(),
                            "verified_at": ""
                        })
            if web_entries:
                fallback_used = True
                context_chunks.append("\n\n".join(web_entries))
        if not fallback_used:
            context_chunks.append('Recherche web : aucun résultat exploitable disponible ; ne prétends pas avoir vérifié le web.')
        elif any(result.get('status') == 'error' or not result.get('status') for result in search_results):
            context_chunks.append('Recherche web : certaines recherches ont échoué ; ne prétends pas à une vérification exhaustive.')

        return {
            "context_text": "\n\n".join(context_chunks) if context_chunks else "Aucun document interne trouvé.",
            "sources": sources,
            "fallback_used": fallback_used,
            "has_context": bool(context_chunks),
            "web_search_performed": True,
        }

    def validate_retrieval(self, question, retrieval):
        from .source_validation import validate_sources, reviewed_context
        sources = validate_sources(question, retrieval.get('sources', []), self.llm)
        context = reviewed_context(sources)
        if retrieval.get('web_search_performed') is False:
            context += '\nAucune recherche Internet en direct pour cette question ; les sources sont enregistrées ou en cache. Ne prétends pas les avoir vérifiées en direct.'
        return {**retrieval, 'sources': sources, 'context_text': context,
                'has_context': bool(sources)}

    def retrieve_for_route(self, question, decision):
        if not decision['web_search']:
            return self.retrieve_context(question, search_web=False)
        if decision['web_reason'] == 'focused_current_fact':
            return self.retrieve_context(question, focused=True)
        return self.retrieve_context(question)

    def conversation_history(self, session_id):
        if not session_id:
            return []
        try:
            from .chroma_session_manager import ChromaSessionManager
            return ChromaSessionManager().get_session_history(session_id)
        except Exception:
            logger.warning('Conversation history unavailable')
            return []

    def build_prompt_messages(self, query: str, context: str, user_language: str = "fr",
                              sources: Optional[List[Dict]] = None, history=None) -> List[Any]:
        """Keep instructions separate from retrieved evidence and the user turn."""
        from .chat_prompts import NEWS_RULES, RESEARCH_RULES, identity_and_language
        from .conversation_history import model_history
        from .news_answers import news_question

        instructions = [
            identity_and_language(user_language),
            f"Date actuelle en RDC : {timezone.localdate().isoformat()}.",
            DRC_SCOPE_INSTRUCTIONS,
            RESEARCH_RULES,
        ]
        if news_question(query):
            instructions.append(NEWS_RULES)
        messages = [SystemMessage(content="\n\n".join(instructions))]
        for turn in model_history(history or []):
            message_type = HumanMessage if turn['role'] == 'user' else AIMessage
            messages.append(message_type(content=turn['content']))

        references = [
            {
                "number": number,
                "institution": source.get("institution"),
                "title": source.get("title"),
                "url": source["url"],
                "excerpt": source.get("excerpt"),
                "published_at": source.get("published_at"),
                "retrieved_at": source.get("retrieved_at") or source.get("verified_at"),
                "source_kind": source.get("source_kind"),
            }
            for number, source in enumerate(generation_sources(sources), 1)
            if (source.get("url") or "").startswith(("https://", "http://"))
        ]
        if context or references:
            evidence = json.dumps({"extraits": context, "sources": references}, ensure_ascii=False, default=str)
            messages.append(HumanMessage(content="Données documentaires pour la question suivante :\n" + evidence))
        messages.append(HumanMessage(content=query))
        return messages

    def response_model(self, user_language):
        if user_language == 'ln' and getattr(settings, 'OLLAMA_LINGALA_MODEL', ''):
            return get_chat_ollama('ln')
        return self.llm

    def answer_query(self, query: str, user_language: str = "fr", session_id=None,
                     web_search=None, context_only=None) -> Dict[str, Any]:
        """
        Executes a complete RAG query synchronously.
        Logs to QueryAuditLog for auditability and compliance.
        """
        start_time = datetime.now()
        from .local_translation import PIVOT_LANGUAGES, prepare_french_prompt, translate_reply
        original_query, original_language = query, user_language
        translate_locally = user_language in PIVOT_LANGUAGES and get_llm_provider() == 'ollama'
        from .conversation_history import retrieval_question
        history = self.conversation_history(session_id)
        if translate_locally:
            query, history = prepare_french_prompt(query, history, user_language)
            user_language = 'fr'
        from .langgraph_router import classify_query_intent, web_search_node
        decision = web_search_node({'query': query, 'history': history})
        if web_search is not None:
            decision['web_search'] = bool(web_search)
        if context_only is not None:
            decision['context_only'] = bool(context_only)
        direct_answer = classify_query_intent(query, user_language) == 'casual' or decision['context_only']
        if direct_answer:
            from .conversation import conversation_messages
            retrieval = {'context_text': '', 'sources': [], 'fallback_used': False}
            messages = conversation_messages(query, user_language, history)
        else:
            search_query = retrieval_question(query, history)
            candidates = self.retrieve_for_route(search_query, decision)
            retrieval = self.validate_retrieval(search_query, candidates)
            messages = self.build_prompt_messages(query, retrieval["context_text"], user_language,
                                                  sources=retrieval["sources"], history=history)

        try:
            response = self.response_model(user_language).invoke(messages)
            if direct_answer:
                answer_text = response.content
            else:
                from types import SimpleNamespace
                resolved = ''.join(chunk.content for chunk in numbered_citation_chunks(
                    [SimpleNamespace(content=response.content)], generation_sources(retrieval['sources'])))
                answer_text = validate_citation_paragraphs(resolved, retrieval['sources'])

            if translate_locally:
                answer_text = translate_reply(answer_text, original_language)
            from .source_validation import public_sources
            retrieval['sources'] = public_sources(cited_sources(answer_text, retrieval['sources']))

            elapsed_ms = int((datetime.now() - start_time).total_seconds() * 1000)

            # Record audit log
            QueryAuditLog.objects.create(
                query_text=original_query,
                detected_language=original_language,
                response_text=answer_text,
                sources_cited=retrieval["sources"],
                tool_fallback_used=retrieval["fallback_used"],
                execution_time_ms=elapsed_ms
            )

            return {
                "status": "success",
                "query": original_query,
                "answer": answer_text,
                "sources": retrieval["sources"],
                "fallback_used": retrieval["fallback_used"],
                "execution_time_ms": elapsed_ms
            }

        except Exception as e:
            logger.error(f"Error in DRCRagService.answer_query: {e}")
            return {
                "status": "error",
                "query": original_query,
                "answer": (
                    "Désolé, le service d'assistance gouvernementale rencontre actuellement "
                    "une indisponibilité technique temporaire. Veuillez réessayer dans quelques instants "
                    "ou vous rapprocher du bureau d'information ministériel."
                ),
                "error": str(e),
                "sources": []
            }

    def stream_query(self, query: str, user_language: str = "fr", session_id=None) -> Generator[str, None, None]:
        """
        Streams response tokens in real-time for SSE / WebSockets.
        """
        from .conversation_history import retrieval_question
        from .langgraph_router import classify_query_intent, web_search_node
        history = self.conversation_history(session_id)
        decision = web_search_node({'query': query, 'history': history})
        direct_answer = classify_query_intent(query, user_language) == 'casual' or decision['context_only']
        if direct_answer:
            from .conversation import conversation_messages
            retrieval = {'sources': []}
            messages = conversation_messages(query, user_language, history)
        else:
            search_query = retrieval_question(query, history)
            candidates = self.retrieve_for_route(search_query, decision)
            retrieval = self.validate_retrieval(search_query, candidates)
            messages = self.build_prompt_messages(query, retrieval["context_text"], user_language,
                                                  sources=retrieval["sources"], history=history)

        try:
            chunks = bounded_chunks(self.response_model(user_language).stream(messages))
            if not direct_answer:
                chunks = numbered_citation_chunks(chunks, generation_sources(retrieval['sources']))
                chunks = citation_chunks(chunks, retrieval['sources'])
            for chunk in chunks:
                yield chunk.content
        except Exception as e:
            logger.error(f"Error during streaming: {e}")
            yield f"\n\n[Erreur technique: {str(e)}]"

    def stream_query_events(self, query: str, user_language: str = "fr", session_id: Optional[str] = None, history=None):
        """
        Structured streaming generator yielding JSON-compatible events:
        - {"type": "sources", "sources": [...], "fallback_used": bool}
        - {"type": "token", "token": "..."}
        - {"type": "done", "session_id": "...", "full_answer": "..."}
        
        Uses the intent classifier to skip document retrieval for small talk.
        Both conversational and researched answers stream directly from the model.
        """
        from apps.rag_engine.langgraph_router import classify_query_intent, web_search_node
        from .conversation_history import retrieval_question
        from .conversation_history import read_history
        from .local_translation import PIVOT_LANGUAGES, prepare_french_prompt, translate_reply
        history = read_history(history) if history is not None else self.conversation_history(session_id)
        original_query, original_language = query, user_language
        translate_locally = user_language in PIVOT_LANGUAGES and get_llm_provider() == 'ollama'
        if translate_locally:
            yield {'type': 'status', 'message': 'Traduction de votre question…'}
            query, history = prepare_french_prompt(query, history, user_language)
            user_language = 'fr'
        intent = classify_query_intent(query, user_language)
        decision = web_search_node({'query': query, 'history': history})
        direct_answer = intent == 'casual' or decision['context_only']
        
        if direct_answer:
            from .conversation import conversation_messages
            retrieval = {'context_text': '', 'sources': [], 'fallback_used': False}
            messages = conversation_messages(query, user_language, history)
        else:
            search_query = retrieval_question(query, history)
            yield {'type': 'status', 'message': 'Recherche sur Internet…' if decision['web_search'] else 'Consultation des informations enregistrées…'}
            candidates = self.retrieve_for_route(search_query, decision)
            yield {'type': 'status', 'message': 'Vérification de la pertinence des sources…'}
            retrieval = self.validate_retrieval(search_query, candidates)
            messages = self.build_prompt_messages(query, retrieval['context_text'], user_language,
                                                 sources=retrieval['sources'], history=history)

        from .source_validation import public_sources
        yield {
            "type": "sources",
            "sources": [{**source, 'reference_only': True} for source in public_sources(retrieval["sources"])],
            "fallback_used": retrieval["fallback_used"],
            "classification": intent,
            "web_search_performed": bool(not direct_answer and decision['web_search'])
        }

        accumulated_tokens = []
        try:
            if translate_locally:
                yield {'type': 'status', 'message': 'Génération de la réponse en français…'}
            chunks = bounded_chunks(self.response_model(user_language).stream(messages))
            if not direct_answer:
                chunks = numbered_citation_chunks(chunks, generation_sources(retrieval['sources']))
                chunks = citation_chunks(chunks, retrieval['sources'])
            for chunk in chunks:
                token = chunk.content
                if token:
                    accumulated_tokens.append(token)
                    if not translate_locally:
                        yield {"type": "token", "token": token}
            if translate_locally and accumulated_tokens:
                yield {'type': 'status', 'message': 'Traduction de la réponse…'}
                answer = translate_reply("".join(accumulated_tokens), original_language)
                accumulated_tokens = [answer]
                yield {"type": "token", "token": answer}
        except Exception as e:
            logger.error(f"Error during streaming: {e}")
            if translate_locally:
                yield {"type": "error", "message": "Impossible de générer ou traduire la réponse pour le moment."}
                return
            yield {
                "type": "token",
                "token": f"\n\n[Indisponibilité technique: {str(e)}]"
            }

        full_answer = "".join(accumulated_tokens)
        retrieval['sources'] = public_sources(answer_references(full_answer, retrieval['sources']))

        # Save turn to ChromaDB vector store
        history_saved = None
        if session_id:
            try:
                from apps.rag_engine.chroma_session_manager import ChromaSessionManager
                cm = ChromaSessionManager()
                user_saved = cm.save_message(session_id, role="user", content=original_query)
                ai_saved = cm.save_message(session_id, role="assistant", content=full_answer, sources=retrieval["sources"])
                history_saved = bool(user_saved and ai_saved)
            except Exception as e:
                history_saved = False
                logger.error(f"Error writing to ChromaDB: {e}")

        yield {
            "type": "done",
            "session_id": session_id,
            "full_answer": full_answer,
            "history_saved": history_saved,
            "sources": retrieval["sources"]
        }

