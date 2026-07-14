"""Crée le schéma et insère les données de référence au démarrage de la stack."""
import asyncio
import logging

from sqlalchemy import select

from app.database import AsyncSessionLocal, init_db
from app.models import Category, Source
from collector.sources_seed import DEFAULT_SOURCES

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cyberwatch.bootstrap")

DEFAULT_CATEGORIES = [
    "Malware", "Ransomware", "Phishing", "Cloud", "Linux", "Windows",
    "Android", "Apple", "IoT", "IA", "Pentest", "Vulnérabilité",
    "Zero-Day", "Fuite de données", "Patch", "Dark Web", "OSINT", "Réseau",
]


async def seed_initial_data():
    async with AsyncSessionLocal() as db:
        existing = await db.execute(select(Source.id).limit(1))
        if existing.scalar_one_or_none() is None:
            for src in DEFAULT_SOURCES:
                db.add(Source(**src))
            logger.info("Sources par défaut insérées (%d)", len(DEFAULT_SOURCES))

        existing_cat = await db.execute(select(Category.id).limit(1))
        if existing_cat.scalar_one_or_none() is None:
            for name in DEFAULT_CATEGORIES:
                db.add(Category(name=name))
            logger.info("Catégories par défaut insérées (%d)", len(DEFAULT_CATEGORIES))

        await db.commit()


async def main():
    await init_db()
    await seed_initial_data()
    logger.info("Initialisation de la base terminée")


if __name__ == "__main__":
    asyncio.run(main())
