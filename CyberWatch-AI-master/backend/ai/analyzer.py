"""
Analyse IA des articles via l'API Anthropic (Claude).

Pour chaque article non encore traité, on demande au modèle :
- un résumé court (2-3 phrases) en anglais si l'original est en anglais
- une traduction/résumé en français
- les systèmes et entreprises concernés
- des conseils de protection courts
- une catégorie parmi une liste fermée
- des mots-clés

La sortie est demandée strictement en JSON pour un parsing fiable.
"""
import json
import logging

from anthropic import AsyncAnthropic

from app.config import get_settings

logger = logging.getLogger("cyberwatch.ai")
settings = get_settings()

CATEGORIES = [
    "Malware", "Ransomware", "Phishing", "Cloud", "Linux", "Windows",
    "Android", "Apple", "IoT", "IA", "Pentest", "Vulnérabilité",
    "Zero-Day", "Fuite de données", "Patch", "Dark Web", "OSINT", "Réseau",
]

SYSTEM_PROMPT = f"""Tu es un analyste en cybersécurité. Pour chaque article fourni, \
réponds UNIQUEMENT avec un objet JSON valide (aucun texte avant ou après, \
aucun bloc markdown), avec exactement ces clés :

{{
  "summary_en": "résumé de 2-3 phrases en anglais",
  "summary_fr": "résumé de 2-3 phrases en français",
  "category": "une valeur parmi {CATEGORIES}",
  "affected_systems": "systèmes concernés, courte liste séparée par des virgules ou null",
  "affected_companies": "entreprises concernées, courte liste séparée par des virgules ou null",
  "protection_advice": "1-2 phrases de conseils de protection concrets",
  "keywords": ["liste", "de", "5", "mots-cles", "maximum"]
}}
"""


def _get_client() -> AsyncAnthropic:
    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY n'est pas configurée dans .env")
    return AsyncAnthropic(api_key=settings.anthropic_api_key)


async def analyze_article(title: str, content: str) -> dict:
    """
    Envoie un article au modèle et retourne l'analyse structurée.
    Lève une exception si l'appel échoue ou si le JSON est invalide.
    """
    client = _get_client()

    user_message = f"Titre: {title}\n\nContenu: {(content or '')[:6000]}"

    response = await client.messages.create(
        model=settings.ai_model,
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw_text = "".join(block.text for block in response.content if block.type == "text").strip()

    # Sécurité : retirer d'éventuels ```json fences si le modèle en ajoute
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.startswith("json"):
            raw_text = raw_text[4:].strip()

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        logger.error("Réponse IA non-JSON pour l'article '%s': %s", title, raw_text[:200])
        raise ValueError("Réponse IA invalide") from exc

    return data


async def analyze_articles_batch(articles: list[dict], max_concurrency: int = 5) -> dict[str, dict]:
    """
    Analyse un lot d'articles en parallèle (limité par sémaphore).
    articles: liste de dicts {id, title, content}
    Retourne {article_id: analyse_dict} — les échecs individuels sont omis.
    """
    import asyncio

    semaphore = asyncio.Semaphore(max_concurrency)
    results: dict[str, dict] = {}

    async def _process(article: dict):
        async with semaphore:
            try:
                analysis = await analyze_article(article["title"], article["content"])
                results[article["id"]] = analysis
            except Exception as exc:
                logger.error("Échec de l'analyse IA pour l'article %s: %s", article["id"], exc)

    await asyncio.gather(*(_process(a) for a in articles))
    return results
