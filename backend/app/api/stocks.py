"""Public read-only stock endpoints (quote, history, info)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth.deps import current_active_user
from app.models.user import User
from app.services import market_data

router = APIRouter()


@router.get("/{ticker}/quote")
async def quote(ticker: str, _: User = Depends(current_active_user)):
    q = await market_data.get_quote(ticker)
    if q is None:
        raise HTTPException(status_code=404, detail=f"No quote for {ticker}")
    return q


@router.get("/{ticker}/history")
async def history(
    ticker: str,
    period: str = Query("6mo", pattern="^(1d|5d|1mo|3mo|6mo|1y|2y|5y|10y|max)$"),
    interval: str = Query("1d", pattern="^(1m|5m|15m|30m|1h|1d|1wk|1mo)$"),
    _: User = Depends(current_active_user),
):
    df = await market_data.get_history(ticker, period=period, interval=interval)
    if df.empty:
        return {"ticker": ticker, "candles": []}
    candles = [
        {
            "t": idx.isoformat(),
            "o": float(row["Open"]),
            "h": float(row["High"]),
            "l": float(row["Low"]),
            "c": float(row["Close"]),
            "v": float(row["Volume"]),
        }
        for idx, row in df.iterrows()
    ]
    return {"ticker": ticker, "candles": candles}


@router.get("/{ticker}/info")
async def info(ticker: str, _: User = Depends(current_active_user)):
    return await market_data.get_info(ticker)


@router.get("/quotes")
async def quotes_bulk(
    tickers: str = Query(..., description="Comma-separated tickers"),
    _: User = Depends(current_active_user),
):
    items = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    return await market_data.get_quotes_bulk(items)
