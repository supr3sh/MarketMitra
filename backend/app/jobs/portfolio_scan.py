"""Periodic per-user portfolio scan: trigger price-movement and risk alerts."""
from __future__ import annotations

import logging
from collections import defaultdict

from sqlalchemy import select

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.core.scheduler import scheduler
from app.models.holding import Holding
from app.notifiers import NotificationPayload, dispatch_alert
from app.services import market_data

logger = logging.getLogger(__name__)


PRICE_MOVE_THRESHOLD_PCT = 5.0  # |day-change| >= 5% triggers an alert


async def run_portfolio_scan() -> None:
    logger.info("[portfolio_scan] starting...")
    async with AsyncSessionLocal() as session:
        res = await session.execute(select(Holding))
        holdings = list(res.scalars().all())
        if not holdings:
            return

        by_user: dict = defaultdict(list)
        for h in holdings:
            by_user[h.user_id].append(h)

        unique_tickers = {h.ticker for h in holdings}
        quotes = await market_data.get_quotes_bulk(sorted(unique_tickers))

        for user_id, user_holdings in by_user.items():
            for h in user_holdings:
                q = quotes.get(h.ticker)
                if not q:
                    continue
                change_pct = float(q.get("change_pct") or 0)
                if abs(change_pct) < PRICE_MOVE_THRESHOLD_PCT:
                    continue
                direction = "up" if change_pct > 0 else "down"
                severity = "amber" if abs(change_pct) < 8 else "red"
                pnl_now = (float(q["price"]) - float(h.avg_price)) * float(h.quantity)
                payload = NotificationPayload(
                    user_id=user_id,
                    alert_type="price_movement",
                    severity=severity,
                    title=f"{h.ticker} {direction} {abs(change_pct):.2f}% today",
                    body=(
                        f"{h.ticker} is at Rs {q['price']:.2f} ({change_pct:+.2f}% today).\n"
                        f"Your position: {h.quantity:g} @ avg Rs {h.avg_price:.2f}.\n"
                        f"Unrealised P&L now: Rs {pnl_now:,.0f}."
                    ),
                    tickers=[h.ticker],
                    extra={"change_pct": change_pct, "ltp": q["price"]},
                )
                await dispatch_alert(session, payload)


def register() -> None:
    scheduler.add_job(
        run_portfolio_scan,
        trigger="interval",
        minutes=settings.scan_interval_minutes,
        id="portfolio_scan",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Registered portfolio_scan every %d min", settings.scan_interval_minutes)
