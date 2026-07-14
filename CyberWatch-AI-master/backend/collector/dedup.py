"""
Détection des doublons entre articles.

Stratégie à deux niveaux :
1. Hash exact du contenu nettoyé (sha256) -> doublon strict (même texte republié).
2. Similarité de titre normalisé (Jaccard sur tokens) + fenêtre temporelle
   -> détecte le même événement couvert par plusieurs sources différentes
      (ex : une CVE annoncée par 5 sites le même jour avec des titres proches).
"""
import hashlib
import re
from datetime import datetime, timedelta

SIMILARITY_THRESHOLD = 0.6
TIME_WINDOW_HOURS = 72

STOPWORDS = {
    "the", "a", "an", "of", "in", "on", "for", "to", "and", "is", "are",
    "le", "la", "les", "un", "une", "de", "des", "du", "et", "est", "sont",
    "pour", "dans", "sur", "avec", "par",
}


def normalize_title(title: str) -> str:
    title = title.lower().strip()
    title = re.sub(r"[^\w\s]", "", title)
    tokens = [t for t in title.split() if t not in STOPWORDS]
    return " ".join(tokens)


def content_hash(content: str) -> str:
    cleaned = re.sub(r"\s+", " ", (content or "").strip().lower())
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()


def title_similarity(title_a: str, title_b: str) -> float:
    """Similarité de Jaccard entre deux titres normalisés."""
    tokens_a = set(normalize_title(title_a).split())
    tokens_b = set(normalize_title(title_b).split())
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a & tokens_b
    union = tokens_a | tokens_b
    return len(intersection) / len(union)


def find_duplicate(
    new_title: str,
    new_hash: str,
    new_published_at: datetime | None,
    existing_articles: list[dict],
) -> str | None:
    """
    Compare un nouvel article à une liste d'articles existants récents
    (dicts avec au minimum: id, title, content_hash, published_at).

    Retourne l'id de l'article principal existant si un doublon est trouvé, sinon None.
    """
    for existing in existing_articles:
        # 1. Hash exact -> doublon certain
        if existing.get("content_hash") == new_hash:
            return existing["id"]

        # 2. Similarité de titre + fenêtre temporelle
        existing_published = existing.get("published_at")
        if new_published_at and existing_published:
            delta = abs((new_published_at - existing_published).total_seconds())
            if delta > TIME_WINDOW_HOURS * 3600:
                continue

        similarity = title_similarity(new_title, existing.get("title", ""))
        if similarity >= SIMILARITY_THRESHOLD:
            return existing["id"]

    return None
