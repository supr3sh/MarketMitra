"""Telegram notifier — uses each user's own bot token (Fernet-decrypted)."""
from __future__ import annotations

import logging

import httpx

from app.core.security import fernet
from app.notifiers.base import NotificationPayload, Notifier

logger = logging.getLogger(__name__)


class TelegramNotifier(Notifier):
    name = "telegram"

    @staticmethod
    def _decrypt(blob: bytes | None) -> str | None:
        if not blob:
            return None
        try:
            return fernet.decrypt(blob).decode("utf-8")
        except Exception:  # noqa: BLE001
            logger.exception("Failed to decrypt telegram bot token")
            return None

    async def send(self, payload: NotificationPayload, prefs) -> bool:
        if prefs is None or not prefs.telegram_enabled:
            return False
        token = self._decrypt(prefs.telegram_bot_token_enc)
        chat_id = prefs.telegram_chat_id
        if not (token and chat_id):
            return False

        text = f"*{_escape_md(payload.title)}*\n\n{_escape_md(payload.body)}"
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.post(
                    url,
                    json={
                        "chat_id": chat_id,
                        "text": text,
                        "parse_mode": "MarkdownV2",
                        "disable_web_page_preview": True,
                    },
                )
                r.raise_for_status()
            return True
        except Exception:  # noqa: BLE001
            logger.exception("Telegram send failed for user %s", payload.user_id)
            return False


def _escape_md(text: str) -> str:
    """MarkdownV2 escaping per Telegram spec."""
    chars = r"_*[]()~`>#+-=|{}.!"
    return "".join("\\" + c if c in chars else c for c in text)
