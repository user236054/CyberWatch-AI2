"""
Processus planificateur autonome de CyberWatch AI.

Tâches :
- collecte des sources toutes les X minutes (configurable)
- analyse IA des articles non traités toutes les X minutes
- génération du bulletin quotidien + script vidéo chaque matin (ex: 06h00)

Ce processus tourne dans son propre conteneur Docker (service `scheduler`
dans docker-compose.yml), séparé de l'API pour ne pas bloquer les requêtes HTTP.
"""
import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select

from app.config import get_settings
from app.database import AsyncSessionLocal, init_db
from app.models import Article
from collector.rss_collector import run_collection_cycle
from ai.analyzer import analyze_article

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cyberwatch.scheduler")

settings = get_settings()


async def job_collect_sources():
    logger.info("Démarrage du cycle de collecte planifié")
    async with AsyncSessionLocal() as db:
        try:
            result = await run_collection_cycle(db)
            logger.info("Collecte terminée: %s", result)
        except Exception as exc:
            logger.exception("Erreur pendant la collecte planifiée: %s", exc)


async def job_analyze_pending_articles(batch_size: int = 10):
    logger.info("Recherche d'articles en attente d'analyse IA")
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Article)
            .where(Article.ai_processed.is_(False))
            .where(Article.is_duplicate.is_(False))
            .limit(batch_size)
        )
        pending = result.scalars().all()

        if not pending:
            logger.info("Aucun article en attente d'analyse")
            return

        for article in pending:
            try:
                analysis = await analyze_article(article.title, article.content or "")
                article.summary = analysis.get("summary_en")
                article.summary_fr = analysis.get("summary_fr")
                article.affected_systems = analysis.get("affected_systems")
                article.affected_companies = analysis.get("affected_companies")
                article.protection_advice = analysis.get("protection_advice")
                article.ai_processed = True
            except Exception as exc:
                logger.error("Échec de l'analyse IA pour '%s': %s", article.title, exc)

        await db.commit()
        logger.info("Analyse IA terminée pour %d article(s)", len(pending))


async def job_generate_daily_report():
    """Placeholder — la génération complète du bulletin/script est dans reports/ (à développer)."""
    logger.info("Génération du bulletin quotidien et du script vidéo (à implémenter)")
    # Voir module dédié à créer : reports/daily_report.py et reports/video_script.py


async def main():
    await init_db()

    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    scheduler.add_job(
        job_collect_sources,
        trigger=IntervalTrigger(minutes=settings.collect_interval_minutes),
        id="collect_sources",
         # démarre immédiatement au premier tick de l'intervalle
        max_instances=1,
        coalesce=True,
    )

    scheduler.add_job(
        job_analyze_pending_articles,
        trigger=IntervalTrigger(minutes=5),
        id="analyze_pending",
        max_instances=1,
        coalesce=True,
    )

    scheduler.add_job(
        job_generate_daily_report,
        trigger=CronTrigger(hour=6, minute=0),
        id="daily_report",
        max_instances=1,
    )

    scheduler.start()
    logger.info(
        "Scheduler démarré — collecte toutes les %d min, analyse IA toutes les 5 min, "
        "bulletin quotidien à 06h00 (%s)",
        settings.collect_interval_minutes,
        settings.timezone,
    )

    # Lance un premier cycle de collecte immédiatement au démarrage
    await job_collect_sources()

    # Maintient le processus vivant
    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())
