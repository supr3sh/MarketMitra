"""Fan-out an alert to all enabled channels, respecting preferences + quiet hours."""
from __future__ import annotations

import logging
from datetime import datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import NotificationPreferences
from app.notifiers.base import NotificationPayload
from app.notifiers.email_notifier import EmailNotifier
from app.notifiers.inapp import InAppNotifier
from app.notifiers.sms_stub import SmsStubNotifier
from app.notifiers.telegram import TelegramNotifier

logger = logging.getLogger(__name__)


async def _get_prefs(session: AsyncSession, user_id) -> NotificationPreferences | None:
    res = await session.execute(
        select(NotificationPreferences).where(NotificationPreferences.user_id == user_id)
    )
    return res.scalar_one_or_none()


def _in_quiet_hours(prefs: NotificationPreferences) -> bool:
    if not prefs.quiet_hours_enabled or not (prefs.quiet_hours_start and prefs.quiet_hours_end):
        return False
    try:
        tz = ZoneInfo(prefs.quiet_hours_tz or "Asia/Kolkata")
    except Exception:  # noqa: BLE001
        tz = ZoneInfo("Asia/Kolkata")
    now = datetime.now(tz).time()
    start = time.fromisoformat(prefs.quiet_hours_start)
    end = time.fromisoformat(prefs.quiet_hours_end)
    if start <= end:
        return start <= now <= end
    # wraps midnight
    return now >= start or now <= end


async def dispatch_alert(
    session: AsyncSession,
    payload: NotificationPayload,
    *,
    bypass_quiet_hours: bool = False,
) -> dict:
    """Send the alert to every channel enabled for this user.

    Returns a dict mapping channel -> bool (sent successfully).
    """
    prefs = await _get_prefs(session, payload.user_id)
    if prefs is not None and not prefs.alert_types.get(payload.alert_type, True):
        logger.debug("Alert type %s muted for user %s", payload.alert_type, payload.user_id)
        return {"muted": True}

    quiet = prefs is not None and _in_quiet_hours(prefs)
    if quiet and not bypass_quiet_hours and payload.severity != "red":
        # In quiet hours: only the in-app feed is updated; email/Telegram/SMS skipped.
        sent = {
            "inapp": await InAppNotifier(session).send(payload, prefs),
            "skipped_quiet_hours": True,
        }
        return sent

    notifiers = [
        InAppNotifier(session),
        EmailNotifier(),
        TelegramNotifier(),
        SmsStubNotifier(),
    ]
    results = {}
    for n in notifiers:
        try:
            results[n.name] = await n.send(payload, prefs)
        except Exception:  # noqa: BLE001
            logger.exception("Notifier %s crashed for user %s", n.name, payload.user_id)
            results[n.name] = False
    return results
