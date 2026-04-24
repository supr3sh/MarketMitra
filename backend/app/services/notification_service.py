"""Helpers for the per-user notification preferences row."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import fernet
from app.models.notification import DEFAULT_ALERT_TYPES, NotificationPreferences


async def get_or_create_prefs(session: AsyncSession, user_id) -> NotificationPreferences:
    res = await session.execute(
        select(NotificationPreferences).where(NotificationPreferences.user_id == user_id)
    )
    prefs = res.scalar_one_or_none()
    if prefs is None:
        prefs = NotificationPreferences(
            user_id=user_id,
            alert_types=DEFAULT_ALERT_TYPES.copy(),
            email_recipients=[],
        )
        session.add(prefs)
        await session.commit()
        await session.refresh(prefs)
    return prefs


def encrypt(value: str | None) -> bytes | None:
    if not value:
        return None
    return fernet.encrypt(value.encode("utf-8"))


def decrypt(blob: bytes | None) -> str | None:
    if not blob:
        return None
    try:
        return fernet.decrypt(blob).decode("utf-8")
    except Exception:  # noqa: BLE001
        return None
