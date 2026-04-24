"""Per-user notification preferences."""
from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, JSON, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin

DEFAULT_ALERT_TYPES = {
    "price_movement": True,
    "news_impact": True,
    "ipo": True,
    "risk": True,
    "daily_digest": False,
}


class NotificationPreferences(Base, TimestampMixin):
    __tablename__ = "notification_preferences"
    __table_args__ = (UniqueConstraint("user_id", name="uq_notif_pref_user"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True, nullable=False
    )

    inapp_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    telegram_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    email_recipients: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    telegram_bot_token_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telegram_bot_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    telegram_bot_username: Mapped[str | None] = mapped_column(String(64), nullable=True)

    phone_e164: Mapped[str | None] = mapped_column(String(20), nullable=True)

    alert_types: Mapped[dict] = mapped_column(JSON, default=DEFAULT_ALERT_TYPES.copy, nullable=False)

    quiet_hours_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quiet_hours_start: Mapped[str | None] = mapped_column(String(8), default="22:00", nullable=True)
    quiet_hours_end: Mapped[str | None] = mapped_column(String(8), default="08:00", nullable=True)
    quiet_hours_tz: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)

    # Per-user LLM API key overrides (Fernet-encrypted blobs)
    gemini_api_key_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    groq_api_key_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    ollama_base_url: Mapped[str | None] = mapped_column(String(200), nullable=True)
