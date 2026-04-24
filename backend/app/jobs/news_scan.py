"""Periodic news ingest + per-user impact-alert dispatch."""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.core.scheduler import scheduler
from app.models.holding import Holding
from app.models.news import NewsItem
from app.notifiers import NotificationPayload, dispatch_alert
from app.services import news_service

logger = logging.getLogger(__name__)


SENTIMENT_ALERT_THRESHOLD = 0.5  # |score| >= 0.5 == strongly positive/negative


async def run_news_scan() -> None:
    logger.info("[news_scan] starting...")
    async with AsyncSessionLocal() as session:
        await news_service.ingest_news(session)

        cutoff = datetime.now(timezone.utc) - timedelta(
            minutes=settings.news_interval_minutes * 2
        )
        res = await session.execute(
            select(NewsItem).where(NewsItem.published_at >= cutoff)
        )
        recent = list(res.scalars().all())
        if not recent:
            return

        res = await session.execute(select(Holding.user_id, Holding.ticker))
        ticker_to_users: dict[str, set] = defaultdict(set)
        for user_id, ticker in res.all():
            ticker_to_users[ticker].add(user_id)

        for n in recent:
            if n.sentiment_score is None or abs(n.sentiment_score) < SENTIMENT_ALERT_THRESHOLD:
                continue
            for ticker in n.tickers or []:
                for user_id in ticker_to_users.get(ticker, ()):
                    severity = "red" if n.sentiment_score <= -0.6 else "amber" if n.sentiment_score < 0 else "green"
                    payload = NotificationPayload(
                        user_id=user_id,
                        alert_type="news_impact",
                        severity=severity,
                        title=f"{ticker}: {n.sentiment_label.title()} news ({n.source})",
                        body=f"{n.title}\n\n{(n.summary or '')[:280]}\n\nLink: {n.url}",
                        tickers=[ticker],
                        extra={
                            "sentiment_score": n.sentiment_score,
                            "sentiment_label": n.sentiment_label,
                            "url": n.url,
                            "news_id": str(n.id),
                        },
                    )
                    await dispatch_alert(session, payload)


def register() -> None:
    scheduler.add_job(
        run_news_scan,
        trigger="interval",
        minutes=settings.news_interval_minutes,
        id="news_scan",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Registered news_scan every %d min", settings.news_interval_minutes)
