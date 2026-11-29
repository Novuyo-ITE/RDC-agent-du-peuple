"""Instructions for answering news questions from the application's retrieved evidence."""

import re
import unicodedata


def news_question(query):
    """Recognize news requests without treating a 'nouvelle carte' as a news topic."""
    return bool(re.search(
        r'\b(?:actualit[eé]s?|news|habari|sango|twitter|tweeter)\b|x\.com|'
        r'\b(?:quelles?\s+sont\s+les|des|derni[eè]res)\s+nouvelles\b|'
        r'\b(?:derni[eè]res|r[eé]centes)\s+informations\b', query, re.I))


def general_drc_news_question(query):
    """Recognize an untargeted local-news overview, not a topic or foreign location."""
    if not news_question(query):
        return False
    text = ''.join(ch for ch in unicodedata.normalize('NFKD', query.lower()) if not unicodedata.combining(ch))
    words = set(re.findall(r'[a-z0-9]+', text))
    generic = {'a', 'au', 'aux', 'bonjour', 'bonsoir', 'ce', 'cette', 'ces', 'congo', 'd', 'de', 'des',
               'du', 'en', 'est', 'et', 'informations', 'information', 'journal', 'l', 'la', 'le',
               'les', 'montrer', 'montre', 'moi', 'nouvelles', 'nouvelle', 'actualite', 'actualites',
               'news', 'rdc', 'recent', 'recente', 'recentes', 'recents', 'derniere', 'dernieres',
               'dernier', 'derniers', 'quelle', 'quelles', 'quoi', 'sont', 'sur', 'the', 'today',
               'what', 'is', 'are', 'latest', 'recently', 'actuel', 'actuelles', 'actuelle',
               'aujourd', 'hui', 'donne', 'donnez', 'donner', 'desormais', 'maintenant'}
    return not (words - generic)
