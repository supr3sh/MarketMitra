"""Telegram bot setup wizard endpoints.

Flow:
  1. User pastes the bot token from BotFather -> POST /token
     We call Telegram's getMe to verify and store the bot's name + username.
  2. UI shows "Open https://t.me/<bot_username>?start=mm-<short-code>" and
     polls /chat-id?short_code=<...> until we capture it via getUpdates.
  3. User triggers POST /test to send a hello.
"""
from __future__ import annotations

import hashlib
import logging
import secrets
from typing import Any

import httpx
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.user import User
from app.notifiers import NotificationPayload, dispatch_alert
from app.services import notification_service

logger = logging.getLogger(__name__)
router = APIRouter()


class TokenIn(BaseModel):
    token: str


@router.post("/token")
async def set_telegram_token(
    payload: TokenIn = Body(...),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    token = payload.token.strip()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(f"https://api.telegram.org/bot{token}/getMe")
        data = r.json()
        if not data.get("ok"):
            raise HTTPException(400, f"Telegram rejected token: {data.get('description', 'unknown')}")
        bot = data["result"]
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"Could not reach Telegram: {e}") from e

    prefs = await notification_service.get_or_create_prefs(session, user.id)
    prefs.telegram_bot_token_enc = notification_service.encrypt(token)
    prefs.telegram_bot_name = bot.get("first_name")
    prefs.telegram_bot_username = bot.get("username")
    await session.commit()

    short_code = _short_code(user.id)
    deep_link = f"https://t.me/{bot.get('username')}?start=mm-{short_code}"
    return {
        "bot_name": bot.get("first_name"),
        "bot_username": bot.get("username"),
        "short_code": short_code,
        "deep_link": deep_link,
    }


@router.get("/chat-id")
async def capture_chat_id(
    short_code: str = Query(..., min_length=4, max_length=64),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    prefs = await notification_service.get_or_create_prefs(session, user.id)
    token = notification_service.decrypt(prefs.telegram_bot_token_enc)
    if not token:
        raise HTTPException(400, "Set a Telegram bot token first.")

    expected_code = _short_code(user.id)
    if short_code != expected_code:
        raise HTTPException(400, "Short code mismatch. Re-open the deep link.")

    chat_id = await _find_chat_id(token, expected_code)
    if not chat_id:
        return {"chat_id": None, "found": False}

    prefs.telegram_chat_id = str(chat_id)
    prefs.telegram_enabled = True
    await session.commit()
    return {"chat_id": str(chat_id), "found": True}


@router.post("/test")
async def send_test(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    payload = NotificationPayload(
        user_id=user.id,
        alert_type="risk",
        severity="blue",
        title="MarketMitra Telegram test",
        body="If you can read this, your Telegram bot is wired up correctly.",
    )
    return await dispatch_alert(session, payload, bypass_quiet_hours=True)


# --- Helpers ---------------------------------------------------------------

def _short_code(user_id) -> str:
    return hashlib.sha1(str(user_id).encode("utf-8")).hexdigest()[:8]


async def _find_chat_id(token: str, short_code: str) -> int | None:
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url, params={"timeout": 0})
        data = r.json()
        if not data.get("ok"):
            return None
        marker = f"/start mm-{short_code}".lower()
        for upd in reversed(data.get("result", [])):
            msg = upd.get("message") or upd.get("edited_message") or {}
            text = (msg.get("text") or "").lower()
            chat = (msg.get("chat") or {}).get("id")
            if chat and (marker in text or text.endswith(short_code.lower())):
                return chat
        # If no marker matched but there's any private DM, assume that user.
        for upd in reversed(data.get("result", [])):
            msg = upd.get("message") or upd.get("edited_message") or {}
            if (msg.get("chat") or {}).get("type") == "private":
                return msg["chat"]["id"]
    except Exception:  # noqa: BLE001
        logger.exception("Telegram getUpdates failed")
    return None
