"""Per-user alerts (in-app feed + history of fan-out to other channels)."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin

ALERT_TYPES = ("price_movement", "news_impact", "ipo", "risk", "daily_digest")
SEVERITIES = ("red", "amber", "green", "blue")


class Alert(Base, TimestampMixin):
    __tablename__ = "alert"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True, nullable=False
    )

    alert_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(8), default="blue", nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    tickers: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    channels_sent: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    extra: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
