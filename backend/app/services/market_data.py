"""yfinance-backed market data with TTL caching.

We default to NSE (suffix `.NS`) since the app targets the Indian market and
fall back to BSE (`.BO`) when an NSE ticker has no data.
yfinance has rate limits; the in-process cache below is the simplest defense.
For a multi-instance deploy, replace with a SQL/Redis cache.
"""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


# --- TTL cache --------------------------------------------------------------

_QUOTE_TTL_S = 60          # quotes refreshed every minute
_HISTORY_TTL_S = 60 * 30   # OHLCV refreshed every 30 minutes
_INFO_TTL_S = 60 * 60 * 6  # company info refreshed twice a day


@dataclass
class _CacheEntry:
    value: Any
    expires_at: float


_cache: dict[str, _CacheEntry] = {}
_lock = asyncio.Lock()


def _cache_get(key: str) -> Any | None:
    entry = _cache.get(key)
    if entry is None:
        return None
    if entry.expires_at < time.time():
        _cache.pop(key, None)
        return None
    return entry.value


def _cache_set(key: str, value: Any, ttl_s: int) -> None:
    _cache[key] = _CacheEntry(value=value, expires_at=time.time() + ttl_s)


# --- Ticker normalization ---------------------------------------------------

def _candidates(ticker: str) -> list[str]:
    """Return yfinance ticker candidates for an Indian symbol."""
    t = ticker.strip().upper()
    if "." in t:
        return [t]
    return [f"{t}.NS", f"{t}.BO"]


# --- Public API -------------------------------------------------------------

async def get_quote(ticker: str) -> dict[str, Any] | None:
    """Return latest quote dict: price, change, change_pct, prev_close, day_high/low."""
    key = f"quote:{ticker.upper()}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    async with _lock:
        cached = _cache_get(key)
        if cached is not None:
            return cached

        for candidate in _candidates(ticker):
            try:
                data = await asyncio.to_thread(_fetch_quote_sync, candidate)
            except Exception as e:  # noqa: BLE001
                logger.debug("Quote fetch failed for %s: %s", candidate, e)
                continue
            if data is not None:
                _cache_set(key, data, _QUOTE_TTL_S)
                return data
        _cache_set(key, None, _QUOTE_TTL_S)
        return None


def _fetch_quote_sync(ticker: str) -> dict[str, Any] | None:
    yt = yf.Ticker(ticker)
    fast = getattr(yt, "fast_info", None)
    if fast is None:
        return None
    try:
        last = float(fast.last_price)
        prev = float(fast.previous_close)
    except (AttributeError, TypeError, ValueError):
        return None
    if last <= 0 or prev <= 0:
        return None
    change = last - prev
    change_pct = (change / prev) * 100.0
    return {
        "ticker": ticker,
        "price": round(last, 2),
        "prev_close": round(prev, 2),
        "change": round(change, 2),
        "change_pct": round(change_pct, 2),
        "day_high": float(getattr(fast, "day_high", 0) or 0) or None,
        "day_low": float(getattr(fast, "day_low", 0) or 0) or None,
        "currency": getattr(fast, "currency", "INR"),
    }


async def get_history(ticker: str, period: str = "6mo", interval: str = "1d") -> pd.DataFrame:
    """Return historical OHLCV as a pandas DataFrame (may be empty)."""
    key = f"hist:{ticker.upper()}:{period}:{interval}"
    cached = _cache_get(key)
    if cached is not None:
        return cached
    async with _lock:
        cached = _cache_get(key)
        if cached is not None:
            return cached
        for candidate in _candidates(ticker):
            try:
                df = await asyncio.to_thread(
                    _fetch_history_sync, candidate, period, interval
                )
            except Exception as e:  # noqa: BLE001
                logger.debug("History fetch failed for %s: %s", candidate, e)
                continue
            if df is not None and not df.empty:
                _cache_set(key, df, _HISTORY_TTL_S)
                return df
        empty = pd.DataFrame()
        _cache_set(key, empty, _HISTORY_TTL_S)
        return empty


def _fetch_history_sync(ticker: str, period: str, interval: str) -> pd.DataFrame:
    df = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=False)
    return df if df is not None else pd.DataFrame()


async def get_info(ticker: str) -> dict[str, Any]:
    """Return company info (sector, industry, market cap, P/E, etc.)."""
    key = f"info:{ticker.upper()}"
    cached = _cache_get(key)
    if cached is not None:
        return cached
    async with _lock:
        cached = _cache_get(key)
        if cached is not None:
            return cached
        for candidate in _candidates(ticker):
            try:
                info = await asyncio.to_thread(_fetch_info_sync, candidate)
            except Exception as e:  # noqa: BLE001
                logger.debug("Info fetch failed for %s: %s", candidate, e)
                continue
            if info:
                _cache_set(key, info, _INFO_TTL_S)
                return info
        _cache_set(key, {}, _INFO_TTL_S)
        return {}


def _fetch_info_sync(ticker: str) -> dict[str, Any]:
    yt = yf.Ticker(ticker)
    info = yt.info or {}
    if not info:
        return {}
    return {
        "ticker": ticker,
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "pb_ratio": info.get("priceToBook"),
        "dividend_yield": info.get("dividendYield"),
        "beta": info.get("beta"),
        "52w_high": info.get("fiftyTwoWeekHigh"),
        "52w_low": info.get("fiftyTwoWeekLow"),
        "currency": info.get("currency", "INR"),
        "summary": info.get("longBusinessSummary"),
    }


async def get_quotes_bulk(tickers: list[str]) -> dict[str, dict[str, Any] | None]:
    """Fetch many quotes concurrently. Errors per-ticker are swallowed."""
    results = await asyncio.gather(
        *(get_quote(t) for t in tickers), return_exceptions=False
    )
    return dict(zip(tickers, results, strict=True))


def clear_cache() -> None:
    _cache.clear()
