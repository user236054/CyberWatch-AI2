"""
Endpoints liés aux articles : listing, détail, filtres, recherche.
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article, Severity
from app.schemas import ArticleOut

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("", response_model=list[ArticleOut])
async def list_articles(
    db: AsyncSession = Depends(get_db),
    q: str | None = Query(None, description="Recherche mot-clé (titre/contenu)"),
    cve: str | None = Query(None, description="Filtrer par identifiant CVE"),
    severity: Severity | None = Query(None),
    category_id: str | None = Query(None),
    source_id: str | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    include_duplicates: bool = Query(False),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    stmt = select(Article)

    if not include_duplicates:
        stmt = stmt.where(Article.is_duplicate.is_(False))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Article.title.ilike(like), Article.content.ilike(like)))
    if cve:
        stmt = stmt.where(Article.cve_ids.ilike(f"%{cve}%"))
    if severity:
        stmt = stmt.where(Article.severity == severity)
    if category_id:
        stmt = stmt.where(Article.category_id == category_id)
    if source_id:
        stmt = stmt.where(Article.source_id == source_id)
    if date_from:
        stmt = stmt.where(Article.published_at >= date_from)
    if date_to:
        stmt = stmt.where(Article.published_at <= date_to)

    stmt = stmt.order_by(Article.published_at.desc().nullslast()).offset(offset).limit(limit)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/today", response_model=list[ArticleOut])
async def articles_today(db: AsyncSession = Depends(get_db)):
    start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    stmt = (
        select(Article)
        .where(Article.is_duplicate.is_(False))
        .where(Article.created_at >= start_of_day)
        .order_by(Article.criticality_score.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/critical", response_model=list[ArticleOut])
async def articles_critical(
    db: AsyncSession = Depends(get_db),
    days: int = Query(7, le=90),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(Article)
        .where(Article.is_duplicate.is_(False))
        .where(Article.severity == Severity.CRITICAL)
        .where(Article.created_at >= since)
        .order_by(Article.criticality_score.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{article_id}", response_model=ArticleOut)
async def get_article(article_id: str, db: AsyncSession = Depends(get_db)):
    article = await db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article introuvable")
    return article
