"""Periodic IPO calendar refresh + per-user IPO alerts (high-score upcoming IPOs)."""
from __future__ import annotations

import logging
from datetime import date, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.core.scheduler import scheduler
from app.models.ipo import Ipo
from app.models.user import User
from app.notifiers import NotificationPayload, dispatch_alert
from app.services import ipo_service

logger = logging.getLogger(__name__)


SCORE_ALERT_THRESHOLD = 60.0
WINDOW_DAYS = 7


async def run_ipo_scan() -> None:
    logger.info("[ipo_scan] starting...")
    async with AsyncSessionLocal() as session:
        await ipo_service.sync_ipos(session)

        today = date.today()
        soon = today + timedelta(days=WINDOW_DAYS)
        res = await session.execute(
            select(Ipo).where(
                Ipo.score >= SCORE_ALERT_THRESHOLD,
                Ipo.open_date.between(today, soon),
            )
        )
        candidates = list(res.scalars().all())
        if not candidates:
            return

        # IPO alerts go to every active user (not tied to holdings).
        res = await session.execute(select(User.id).where(User.is_active.is_(True)))
        user_ids = [uid for (uid,) in res.all()]

        for ipo in candidates:
            band = (
                f"Rs {ipo.price_min:.0f}-{ipo.price_max:.0f}"
                if (ipo.price_min and ipo.price_max) else "TBD"
            )
            for uid in user_ids:
                payload = NotificationPayload(
                    user_id=uid,
                    alert_type="ipo",
                    severity="green" if ipo.score >= 75 else "amber",
                    title=f"IPO Alert: {ipo.name} (score {ipo.score:.0f}/100)",
                    body=(
                        f"{ipo.name} ({ipo.symbol}) opens on "
                        f"{ipo.open_date.isoformat() if ipo.open_date else 'TBD'}.\n"
                        f"Price band: {band} | Lot size: {ipo.lot_size or 'TBD'}\n\n"
                        f"Why MarketMitra likes it: {ipo.rationale or '—'}"
                    ),
                    tickers=[ipo.symbol],
                    extra={"ipo_id": str(ipo.id), "score": ipo.score},
                )
                await dispatch_alert(session, payload)


def register() -> None:
    scheduler.add_job(
        run_ipo_scan,
        trigger="interval",
        minutes=settings.ipo_scan_interval_minutes,
        id="ipo_scan",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Registered ipo_scan every %d min", settings.ipo_scan_interval_minutes)
