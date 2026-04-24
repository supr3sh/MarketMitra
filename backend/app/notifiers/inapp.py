"""In-app notifier — writes to the `alert` table; UI polls /api/alerts."""
from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert
from app.notifiers.base import NotificationPayload, Notifier

logger = logging.getLogger(__name__)


class InAppNotifier(Notifier):
    name = "inapp"

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def send(self, payload: NotificationPayload, prefs) -> bool:
        if prefs is not None and not prefs.inapp_enabled:
            return False
        alert = Alert(
            user_id=payload.user_id,
            alert_type=payload.alert_type,
            severity=payload.severity,
            title=payload.title[:240],
            body=payload.body,
            tickers=payload.tickers,
            channels_sent=["inapp"],
            extra=payload.extra,
        )
        self.session.add(alert)
        await self.session.commit()
        return True
