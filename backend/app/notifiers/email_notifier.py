"""Email notifier — fan-out to all addresses on the user's preferences."""
from __future__ import annotations

import logging

from app.notifiers.base import NotificationPayload, Notifier
from app.services.email_service import _render, _send

logger = logging.getLogger(__name__)


class EmailNotifier(Notifier):
    name = "email"

    async def send(self, payload: NotificationPayload, prefs) -> bool:
        if prefs is None or not prefs.email_enabled:
            return False
        recipients = prefs.email_recipients or []
        if not recipients:
            return False
        html = payload.html or _render("alert.html", message=payload.body)
        for addr in recipients:
            await _send(addr, payload.title, html)
        return True
