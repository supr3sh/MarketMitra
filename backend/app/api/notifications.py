"""Per-user notification preferences endpoints (channels, recipients, quiet hours, LLM keys)."""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.user import User
from app.notifiers import NotificationPayload, dispatch_alert
from app.schemas.notification import (
    ApiKeyUpdate,
    NotificationPrefsRead,
    NotificationPrefsUpdate,
)
from app.services import notification_service

router = APIRouter()


def _to_read(prefs) -> NotificationPrefsRead:
    return NotificationPrefsRead(
        inapp_enabled=prefs.inapp_enabled,
        email_enabled=prefs.email_enabled,
        telegram_enabled=prefs.telegram_enabled,
        sms_enabled=prefs.sms_enabled,
        email_recipients=prefs.email_recipients or [],
        telegram_chat_id=prefs.telegram_chat_id,
        telegram_bot_name=prefs.telegram_bot_name,
        telegram_bot_username=prefs.telegram_bot_username,
        telegram_token_set=bool(prefs.telegram_bot_token_enc),
        phone_e164=prefs.phone_e164,
        alert_types=prefs.alert_types or {},
        quiet_hours_enabled=prefs.quiet_hours_enabled,
        quiet_hours_start=prefs.quiet_hours_start,
        quiet_hours_end=prefs.quiet_hours_end,
        quiet_hours_tz=prefs.quiet_hours_tz,
        gemini_key_set=bool(prefs.gemini_api_key_enc),
        groq_key_set=bool(prefs.groq_api_key_enc),
        ollama_base_url=prefs.ollama_base_url,
    )


@router.get("", response_model=NotificationPrefsRead)
async def get_prefs(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    prefs = await notification_service.get_or_create_prefs(session, user.id)
    return _to_read(prefs)


@router.patch("", response_model=NotificationPrefsRead)
async def update_prefs(
    payload: NotificationPrefsUpdate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    prefs = await notification_service.get_or_create_prefs(session, user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, field, value)
    await session.commit()
    await session.refresh(prefs)
    return _to_read(prefs)


@router.put("/keys/gemini")
async def set_gemini_key(
    payload: ApiKeyUpdate = Body(...),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    prefs = await notification_service.get_or_create_prefs(session, user.id)
    prefs.gemini_api_key_enc = notification_service.encrypt(payload.value)
    await session.commit()
    return {"key_set": bool(prefs.gemini_api_key_enc)}


@router.put("/keys/groq")
async def set_groq_key(
    payload: ApiKeyUpdate = Body(...),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    prefs = await notification_service.get_or_create_prefs(session, user.id)
    prefs.groq_api_key_enc = notification_service.encrypt(payload.value)
    await session.commit()
    return {"key_set": bool(prefs.groq_api_key_enc)}


@router.post("/test")
async def send_test(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    payload = NotificationPayload(
        user_id=user.id,
        alert_type="risk",
        severity="blue",
        title="Test alert from MarketMitra",
        body="This is a test notification. If you can see it in any channel, that channel is wired correctly.",
    )
    return await dispatch_alert(session, payload, bypass_quiet_hours=True)
