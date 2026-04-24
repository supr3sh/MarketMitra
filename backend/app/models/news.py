"""News items aggregated from RSS feeds + per-user holding mapping.

News is global (not per-user); the per-user "impact" is computed by joining
against `holding` on ticker.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, utcnow


class NewsItem(Base, TimestampMixin):
    __tablename__ = "news_item"
    __table_args__ = (UniqueConstraint("guid", name="uq_news_guid"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    guid: Mapped[str] = mapped_column(String(512), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    # Sentiment: -1.0 .. +1.0 (from FinBERT or fallback scorer)
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    sentiment_label: Mapped[str | None] = mapped_column(String(16), nullable=True)

    # Tickers mentioned (uppercase). Stored as JSON list for portability.
    tickers: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
