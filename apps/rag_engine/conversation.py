"""Model-generated conversation without stored greeting templates."""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from .chat_prompts import identity_and_language
from .conversation_history import model_history
from .geographic_scope import DRC_SCOPE_INSTRUCTIONS


def conversation_messages(query, language='fr', history=None):
    messages = [SystemMessage(content=identity_and_language(language) + '\n' + DRC_SCOPE_INSTRUCTIONS + '\n' + (
        'Réponds naturellement au dernier message en tenant compte de la conversation. '
        'Sois bref pour une salutation ou un remerciement. Évite les présentations répétitives, les slogans '
        'et les réponses toutes faites. Ne prétends pas être une administration ni avoir déposé une demande. '
        'Pour une explication générale, va droit au point et donne un exemple seulement s’il aide. '
        'Indique ton incertitude si nécessaire et ne prétends pas avoir consulté de sources. '
        'Les messages précédents permettent de comprendre la conversation, sans constituer des sources officielles.'
    ))]
    for turn in model_history(history or []):
        cls = HumanMessage if turn['role'] == 'user' else AIMessage
        messages.append(cls(content=turn['content']))
    messages.append(HumanMessage(content=query))
    return messages
