"""
Schémas Pydantic (validation d'entrée / sérialisation de sortie de l'API).
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, HttpUrl


class SourceBase(BaseModel):
    name: str
    url: str
    source_type: str = "rss"
    is_active: bool = True
    check_interval_minutes: int = 15


class SourceCreate(SourceBase):
    pass


class SourceOut(SourceBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    last_checked_at: datetime | None = None
    created_at: datetime


class ArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    author: str | None
    published_at: datetime | None
    url: str
    summary: str | None
    summary_fr: str | None
    image_url: str | None
    severity: str | None
    criticality_score: float
    cvss_score: float | None
    cve_ids: str | None
    affected_systems: str | None
    affected_companies: str | None
    protection_advice: str | None
    is_duplicate: bool
    source_id: str
    category_id: str | None
    created_at: datetime


class DashboardStats(BaseModel):
    articles_today: int
    new_vulnerabilities_today: int
    critical_attacks_today: int
    total_sources_active: int
    articles_by_severity: dict[str, int]
    articles_by_category: dict[str, int]


class RefreshResponse(BaseModel):
    triggered: bool
    sources_checked: int
    new_articles: int


class SummarizeRequest(BaseModel):
    article_id: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
