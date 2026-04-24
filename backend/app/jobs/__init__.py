"""APScheduler job registration. Concrete jobs added in scheduled_jobs todo."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def register_jobs() -> None:
    """Register all scheduled jobs.

    Real implementations live in submodules and are wired here once each
    service (market_data, news, ipo, broker_sync) is implemented.
    """
    try:
        from app.jobs import portfolio_scan, news_scan, ipo_scan, broker_sync  # noqa: F401
        portfolio_scan.register()
        news_scan.register()
        ipo_scan.register()
        broker_sync.register()
    except ImportError:
        logger.info("Scheduled job modules not yet available; skipping registration.")
