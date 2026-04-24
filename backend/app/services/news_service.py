"""News aggregation from Indian financial RSS feeds + sentiment + ticker mapping.

We use only free RSS feeds (no scraping). Each item is deduped by GUID and
stored in `news_item`. For each item we extract a sentiment score and a list
of mentioned tickers (best-effort match against the user's holdings).
"""
from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.holding import Holding
from app.models.news import NewsItem
from app.services import sentiment

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Feed:
    name: str
    url: str


FEEDS: tuple[Feed, ...] = (
    Feed("Moneycontrol", "https://www.moneycontrol.com/rss/MCtopnews.xml"),
    Feed("Moneycontrol Markets", "https://www.moneycontrol.com/rss/marketreports.xml"),
    Feed("Economic Times Markets", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
    Feed("LiveMint Markets", "https://www.livemint.com/rss/markets"),
    Feed("Business Standard Markets", "https://www.business-standard.com/rss/markets-106.rss"),
)


# --- Ticker extraction -----------------------------------------------------

# Common Indian companies -> NSE symbol. Extend as needed.
_COMPANY_ALIASES: dict[str, str] = {
    "reliance industries": "RELIANCE", "reliance": "RELIANCE",
    "tata consultancy services": "TCS", "tcs": "TCS",
    "hdfc bank": "HDFCBANK",
    "icici bank": "ICICIBANK",
    "infosys": "INFY",
    "state bank of india": "SBIN", "sbi": "SBIN",
    "bharti airtel": "BHARTIARTL", "airtel": "BHARTIARTL",
    "itc": "ITC",
    "larsen & toubro": "LT", "larsen and toubro": "LT", "l&t": "LT",
    "axis bank": "AXISBANK",
    "kotak mahindra bank": "KOTAKBANK",
    "asian paints": "ASIANPAINT",
    "maruti suzuki": "MARUTI",
    "mahindra & mahindra": "M&M",
    "tata motors": "TATAMOTORS",
    "tata steel": "TATASTEEL",
    "wipro": "WIPRO",
    "hindustan unilever": "HINDUNILVR",
    "sun pharmaceutical": "SUNPHARMA", "sun pharma": "SUNPHARMA",
    "ntpc": "NTPC",
    "power grid": "POWERGRID",
    "adani enterprises": "ADANIENT",
    "adani ports": "ADANIPORTS",
    "bajaj finance": "BAJFINANCE",
    "bajaj finserv": "BAJAJFINSV",
    "jsw steel": "JSWSTEEL",
    "ultratech cement": "ULTRACEMCO",
    "tech mahindra": "TECHM",
    "hcl technologies": "HCLTECH",
    "nestle india": "NESTLEIND",
    "zomato": "ZOMATO",
    "paytm": "PAYTM",
    "nykaa": "NYKAA",
    "lic": "LICI",
}


def extract_tickers(text: str, known_tickers: set[str]) -> list[str]:
    """Return tickers mentioned in `text`, biased toward those the user holds.

    Strategy:
      1. Word-boundary regex match for any ticker in `known_tickers`.
      2. Fuzzy match by company alias (case-insensitive substring).
    """
    if not text:
        return []
    found: set[str] = set()
    upper = text.upper()
    for ticker in known_tickers:
        if re.search(rf"\b{re.escape(ticker)}\b", upper):
            found.add(ticker)
    lowered = text.lower()
    for alias, symbol in _COMPANY_ALIASES.items():
        if alias in lowered:
            found.add(symbol)
    return sorted(found)


# --- Aggregation -----------------------------------------------------------

def _parse_published(entry) -> datetime:
    raw = (
        getattr(entry, "published", None)
        or getattr(entry, "updated", None)
        or ""
    )
    try:
        return parsedate_to_datetime(raw).astimezone(timezone.utc)
    except (TypeError, ValueError):
        return datetime.now(timezone.utc)


async def _fetch_feed(feed: Feed) -> list[dict]:
    def _sync():
        parsed = feedparser.parse(feed.url)
        items = []
        for entry in parsed.entries[:50]:
            items.append(
                {
                    "guid": getattr(entry, "id", None) or entry.link,
                    "source": feed.name,
                    "title": entry.title,
                    "summary": getattr(entry, "summary", "") or "",
                    "url": entry.link,
                    "published_at": _parse_published(entry),
                }
            )
        return items
    try:
        return await asyncio.to_thread(_sync)
    except Exception:  # noqa: BLE001
        logger.exception("Feed fetch failed: %s", feed.url)
        return []


async def fetch_all() -> list[dict]:
    results = await asyncio.gather(*(_fetch_feed(f) for f in FEEDS))
    return [item for batch in results for item in batch]


async def ingest_news(session: AsyncSession, known_tickers: set[str] | None = None) -> int:
    """Fetch all feeds, score sentiment, attach tickers, upsert by GUID.

    Returns the number of newly-inserted items.
    """
    items = await fetch_all()
    if not items:
        return 0

    if known_tickers is None:
        res = await session.execute(select(Holding.ticker).distinct())
        known_tickers = {t for (t,) in res.all()}

    inserted = 0
    for item in items:
        text = f"{item['title']} {item['summary']}"
        score, label = sentiment.score(text)
        tickers = extract_tickers(text, known_tickers)

        payload = {
            "guid": item["guid"],
            "source": item["source"],
            "title": item["title"][:512],
            "summary": item["summary"][:8000] or None,
            "url": item["url"][:1024],
            "published_at": item["published_at"],
            "sentiment_score": score,
            "sentiment_label": label,
            "tickers": tickers,
        }

        # Dialect-aware UPSERT keyed on `guid`
        if settings.database_url.startswith("postgres"):
            stmt = pg_insert(NewsItem).values(**payload).on_conflict_do_nothing(
                index_elements=["guid"]
            )
        else:
            stmt = sqlite_insert(NewsItem).values(**payload).on_conflict_do_nothing(
                index_elements=["guid"]
            )
        result = await session.execute(stmt)
        if result.rowcount:
            inserted += 1

    await session.commit()
    logger.info("News ingest: %d new items.", inserted)
    return inserted


# --- Read APIs -------------------------------------------------------------

async def list_news(
    session: AsyncSession,
    tickers: list[str] | None = None,
    sentiment_filter: str | None = None,
    sources: list[str] | None = None,
    limit: int = 50,
) -> list[NewsItem]:
    stmt = select(NewsItem).order_by(NewsItem.published_at.desc()).limit(limit)
    if sentiment_filter:
        stmt = stmt.where(NewsItem.sentiment_label == sentiment_filter)
    if sources:
        stmt = stmt.where(NewsItem.source.in_(sources))
    res = await session.execute(stmt)
    items = list(res.scalars().all())
    if tickers:
        wanted = {t.upper() for t in tickers}
        items = [n for n in items if wanted.intersection(set(n.tickers or []))]
    return items


async def list_news_for_user(
    session: AsyncSession, user_id, limit: int = 50
) -> list[NewsItem]:
    """News that mentions any of the user's holdings."""
    res = await session.execute(
        select(Holding.ticker).where(Holding.user_id == user_id).distinct()
    )
    tickers = [t for (t,) in res.all()]
    if not tickers:
        return await list_news(session, limit=limit)
    return await list_news(session, tickers=tickers, limit=limit)
