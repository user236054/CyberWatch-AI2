"""
Collecteur RSS asynchrone.

Pour chaque source active :
1. télécharge le flux RSS/Atom
2. parse chaque entrée
3. nettoie le contenu HTML
4. vérifie les doublons (hash + similarité de titre)
5. insère les nouveaux articles en base (sans analyse IA — faite séparément)

Ce module privilégie explicitement les flux RSS officiels plutôt que le
scraping HTML, conformément aux contraintes du projet.
"""
import asyncio
import logging
from datetime import datetime, timezone

import aiohttp
import feedparser
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Article, Source
from app.scoring import compute_criticality_score, extract_cve_ids
from collector.dedup import content_hash, find_duplicate, normalize_title

logger = logging.getLogger("cyberwatch.collector")
settings = get_settings()


def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "lxml")
    return soup.get_text(separator=" ", strip=True)


def _parse_entry_date(entry) -> datetime | None:
    for field in ("published_parsed", "updated_parsed"):
        value = getattr(entry, field, None)
        if value:
            return datetime(*value[:6], tzinfo=timezone.utc)
    return None


async def fetch_feed(session: aiohttp.ClientSession, source: Source) -> feedparser.FeedParserDict | None:
    headers = {"User-Agent": settings.collect_user_agent}
    try:
        async with session.get(source.url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            if resp.status != 200:
                logger.warning("Source %s a répondu %s", source.name, resp.status)
                return None
            raw = await resp.text()
            return feedparser.parse(raw)
    except Exception as exc:
        logger.error("Erreur de récupération pour la source %s: %s", source.name, exc)
        return None


async def get_recent_articles_for_dedup(db: AsyncSession, limit: int = 500) -> list[dict]:
    """Récupère les articles récents (non-doublons) pour comparaison de dédup."""
    result = await db.execute(
        select(Article.id, Article.title, Article.content_hash, Article.published_at)
        .where(Article.is_duplicate.is_(False))
        .order_by(Article.created_at.desc())
        .limit(limit)
    )
    rows = result.all()
    return [
        {"id": r.id, "title": r.title, "content_hash": r.content_hash, "published_at": r.published_at}
        for r in rows
    ]


async def process_source(
    session: aiohttp.ClientSession,
    db: AsyncSession,
    source: Source,
    recent_articles_cache: list[dict],
) -> int:
    """Traite une source : retourne le nombre de nouveaux articles insérés."""
    feed = await fetch_feed(session, source)
    if feed is None:
        return 0

    new_count = 0
    stats = {
        "seen": 0,
        "invalid": 0,
        "already_exists": 0,
        "duplicates": 0,
        "inserted": 0,
    }

    for entry in feed.entries:
        stats["seen"] += 1
        url = entry.get("link")
        title = entry.get("title", "").strip()
        if not url or not title:
            stats["invalid"] += 1
            continue

        # Ignorer si déjà en base (par URL)
        existing = await db.execute(select(Article.id).where(Article.url == url))
        if existing.scalar_one_or_none():
            stats["already_exists"] += 1
            continue

        author = entry.get("author")
        published_at = _parse_entry_date(entry)
        raw_content = entry.get("summary", "") or entry.get("description", "")
        content = clean_html(raw_content)
        image_url = None
        if "media_content" in entry and entry.media_content:
            image_url = entry.media_content[0].get("url")

        c_hash = content_hash(content or title)

        # Détection de doublon (même sujet couvert par une autre source)
        duplicate_of_id = find_duplicate(title, c_hash, published_at, recent_articles_cache)
        if duplicate_of_id is not None:
            stats["duplicates"] += 1

        cve_ids = extract_cve_ids(f"{title} {content}")
        score, severity = compute_criticality_score(title, content)

        article = Article(
            title=title,
            author=author,
            published_at=published_at,
            url=url,
            content=content,
            content_hash=c_hash,
            title_normalized=normalize_title(title),
            image_url=image_url,
            severity=severity,
            criticality_score=score,
            cve_ids=",".join(cve_ids) if cve_ids else None,
            is_duplicate=duplicate_of_id is not None,
            duplicate_of_id=duplicate_of_id,
            source_id=source.id,
            ai_processed=False,
        )
        db.add(article)
        new_count += 1
        stats["inserted"] += 1

        # Ajoute au cache local pour détecter les doublons dans le même batch
        recent_articles_cache.append(
            {"id": article.id, "title": title, "content_hash": c_hash, "published_at": published_at}
        )

    source.last_checked_at = datetime.now(timezone.utc)
    await db.commit()

    logger.info(
        "[%s] RSS: %d lus | %d invalides | %d déjà connus | %d doublons | %d insérés",
        source.name,
        stats["seen"],
        stats["invalid"],
        stats["already_exists"],
        stats["duplicates"],
        stats["inserted"],
    )

    return new_count


async def run_collection_cycle(db: AsyncSession) -> dict:
    """Lance un cycle complet de collecte sur toutes les sources actives."""
    result = await db.execute(select(Source).where(Source.is_active.is_(True)))
    sources = result.scalars().all()

    recent_cache = await get_recent_articles_for_dedup(db)

    semaphore = asyncio.Semaphore(settings.collect_max_concurrency)
    total_new = 0

    async with aiohttp.ClientSession() as session:

        async def bounded_process(source: Source):
            nonlocal total_new
            async with semaphore:
                count = await process_source(session, db, source, recent_cache)
                total_new += count

        for source in sources:
            await bounded_process(source)

    logger.info("Cycle de collecte terminé : %d sources, %d nouveaux articles", len(sources), total_new)
    return {"sources_checked": len(sources), "new_articles": total_new}
