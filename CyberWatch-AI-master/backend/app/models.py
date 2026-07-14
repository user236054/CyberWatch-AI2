"""
Modèles de données SQLAlchemy pour CyberWatch AI.
"""
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    Column,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import Severity

__all__ = ["Severity"]  # ré-exporté pour compatibilité (imports existants depuis app.models)


def gen_uuid() -> str:
    return str(uuid.uuid4())


# --- Table d'association Article <-> Mot-clé ---
article_keywords = Table(
    "article_keywords",
    Base.metadata,
    Column("article_id", UUID(as_uuid=False), ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
    Column("keyword_id", UUID(as_uuid=False), ForeignKey("keywords.id", ondelete="CASCADE"), primary_key=True),
)


class Source(Base):
    """Une source de veille (flux RSS, blog, CERT, API...)."""
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)
    source_type: Mapped[str] = mapped_column(String(50), default="rss")  # rss, html, api
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    check_interval_minutes: Mapped[int] = mapped_column(Integer, default=15)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    articles: Mapped[list["Article"]] = relationship(back_populates="source")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    articles: Mapped[list["Article"]] = relationship(back_populates="category")


class Keyword(Base):
    __tablename__ = "keywords"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    value: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    articles: Mapped[list["Article"]] = relationship(secondary=article_keywords, back_populates="keywords")


class Article(Base):
    """Une actualité collectée (article principal — les doublons pointent vers lui)."""
    __tablename__ = "articles"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    url: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)

    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)  # sha256 pour dédup
    title_normalized: Mapped[str] = mapped_column(String(500), index=True)  # pour similarité

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_fr: Mapped[str | None] = mapped_column(Text, nullable=True)

    image_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    severity: Mapped[Severity | None] = mapped_column(Enum(Severity), nullable=True)
    criticality_score: Mapped[float] = mapped_column(Float, default=0.0)
    cvss_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    cve_ids: Mapped[str | None] = mapped_column(Text, nullable=True)  # ex: "CVE-2025-1234,CVE-2025-5678"

    affected_systems: Mapped[str | None] = mapped_column(Text, nullable=True)
    affected_companies: Mapped[str | None] = mapped_column(Text, nullable=True)
    protection_advice: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("articles.id", ondelete="SET NULL"), nullable=True
    )

    ai_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    source_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("sources.id", ondelete="CASCADE"))
    category_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    source: Mapped["Source"] = relationship(back_populates="articles")
    category: Mapped["Category | None"] = relationship(back_populates="articles")
    keywords: Mapped[list["Keyword"]] = relationship(secondary=article_keywords, back_populates="articles")

    # Auto-relation : articles secondaires (doublons) pointant vers cet article principal
    duplicates: Mapped[list["Article"]] = relationship(
        "Article",
        backref="primary_article",
        remote_side=[id],
    )


class DailyReport(Base):
    """Bulletin quotidien généré (markdown / html / pdf)."""
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    report_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    markdown_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    html_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    article_count: Mapped[int] = mapped_column(Integer, default=0)
    critical_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class VideoScript(Base):
    """Script vidéo quotidien généré pour YouTube/TikTok/etc."""
    __tablename__ = "video_scripts"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    script_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    title: Mapped[str] = mapped_column(String(500))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    channel: Mapped[str] = mapped_column(String(50))  # telegram, discord, email, slack, webhook
    payload: Mapped[str] = mapped_column(Text)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
