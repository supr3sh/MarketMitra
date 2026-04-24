"""Periodic broker portfolio sync.

Iterates over connected brokers per user and pulls latest holdings via the
appropriate connector. The connector layer is implemented in app/connectors;
this job is a thin scheduler entry-point so the system stays connector-agnostic.
"""
from __future__ import annotations

import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.core.scheduler import scheduler
from app.models.broker_conn import BrokerConnection

logger = logging.getLogger(__name__)


async def run_broker_sync() -> None:
    logger.info("[broker_sync] starting...")
    try:
        from app.connectors.factory import get_connector  # noqa: WPS433
    except ImportError:
        logger.info("Broker connectors not yet implemented; skipping sync.")
        return
    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(BrokerConnection).where(BrokerConnection.status == "connected")
        )
        for conn in res.scalars().all():
            try:
                connector = get_connector(conn.broker)
                await connector.sync_holdings(session, conn)
            except Exception:  # noqa: BLE001
                logger.exception("Broker sync failed for user %s broker %s",
                                 conn.user_id, conn.broker)


def register() -> None:
    scheduler.add_job(
        run_broker_sync,
        trigger="interval",
        minutes=settings.broker_sync_interval_minutes,
        id="broker_sync",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Registered broker_sync every %d min", settings.broker_sync_interval_minutes)
