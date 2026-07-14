"""
Endpoints du tableau de bord : statistiques agrégées, rafraîchissement manuel,
déclenchement d'analyse IA.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article, Category, Severity, Source
from app.schemas import RefreshResponse, SummarizeRequest
from collector.rss_collector import run_collection_cycle
from ai.analyzer import analyze_article

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
async def dashboard_stats(db: AsyncSession = Depends(get_db)):
    total_articles = await db.scalar(
        select(func.count(Article.id))
        .where(Article.is_duplicate.is_(False))
    )

    critical_articles = await db.scalar(
        select(func.count(Article.id))
        .where(Article.is_duplicate.is_(False))
        .where(or_(Article.severity == Severity.CRITICAL, Article.severity == Severity.HIGH))
    )

    cve_rows = await db.execute(
        select(Article.cve_ids)
        .where(Article.is_duplicate.is_(False))
    )
    total_cves = sum(
        len([value for value in (row[0] or "").split(",") if value and value.strip()])
        for row in cve_rows.all()
    )

    active_sources = await db.scalar(select(func.count(Source.id)).where(Source.is_active.is_(True)))

    severity_rows = await db.execute(
        select(Article.severity, func.count(Article.id))
        .where(Article.is_duplicate.is_(False))
        .group_by(Article.severity)
    )
    by_severity = {(row[0].value if row[0] else "inconnu"): row[1] for row in severity_rows}

    category_rows = await db.execute(
        select(Category.name, func.count(Article.id))
        .join(Article, Article.category_id == Category.id)
        .where(Article.is_duplicate.is_(False))
        .group_by(Category.name)
    )
    by_category = {row[0]: row[1] for row in category_rows}

    return {
        "total_articles": total_articles or 0,
        "total_cves": total_cves,
        "critical_articles": critical_articles or 0,
        "total_sources_active": active_sources or 0,
        "articles_by_severity": by_severity,
        "articles_by_category": by_category,
    }


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_now(db: AsyncSession = Depends(get_db)):
    """Déclenche manuellement un cycle de collecte immédiat."""
    result = await run_collection_cycle(db)
    return RefreshResponse(
        triggered=True,
        sources_checked=result["sources_checked"],
        new_articles=result["new_articles"],
    )


@router.post("/summarize")
async def summarize_article(payload: SummarizeRequest, db: AsyncSession = Depends(get_db)):
    """Déclenche l'analyse IA (résumé, traduction, catégorisation) d'un article précis."""
    article = await db.get(Article, payload.article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article introuvable")

    try:
        analysis = await analyze_article(article.title, article.content or "")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Échec de l'analyse IA: {exc}")

    article.summary = analysis.get("summary_en")
    article.summary_fr = analysis.get("summary_fr")
    article.affected_systems = analysis.get("affected_systems")
    article.affected_companies = analysis.get("affected_companies")
    article.protection_advice = analysis.get("protection_advice")
    article.ai_processed = True

    await db.commit()
    await db.refresh(article)
    return {"status": "ok", "article_id": article.id, "analysis": analysis}


@router.get("/categories")
async def list_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Category))
    return result.scalars().all()
