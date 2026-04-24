"""SMS notifier stub.

Currently logs only — no real SMS provider is configured (per the user's
choice to stay free). Wiring a real provider (MSG91, Fast2SMS, Twilio test
mode) only needs replacing the body of `send`.
"""
from __future__ import annotations

import logging

from app.notifiers.base import NotificationPayload, Notifier

logger = logging.getLogger(__name__)


class SmsStubNotifier(Notifier):
    name = "sms"

    async def send(self, payload: NotificationPayload, prefs) -> bool:
        if prefs is None or not prefs.sms_enabled:
            return False
        if not prefs.phone_e164:
            return False
        logger.info(
            "[SMS-STUB] to=%s title=%s body=%s",
            prefs.phone_e164,
            payload.title,
            payload.body[:160],
        )
        return True
