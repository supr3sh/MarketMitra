"""Technical / fundamental / risk analysis for individual stocks and portfolios.

Pure-pandas + `ta`. We deliberately avoid any paid APIs.
The output is consumed by:
  - the per-stock detail page (right drawer in UI)
  - the dashboard "top movers" / "risk" tiles
  - the LLM rationale pipeline (analysis dict is fed in as ground truth)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands

from app.services import market_data

logger = logging.getLogger(__name__)


# Nifty 50 used as benchmark for beta / relative-strength
BENCHMARK = "^NSEI"


# --- Technical indicators ---------------------------------------------------

def compute_indicators(df: pd.DataFrame) -> dict[str, Any]:
    if df is None or df.empty or "Close" not in df:
        return {}
    close = df["Close"].astype(float)
    if len(close) < 30:
        return {}
    rsi = RSIIndicator(close=close, window=14).rsi()
    macd = MACD(close=close)
    bb = BollingerBands(close=close, window=20, window_dev=2)

    last_close = float(close.iloc[-1])
    return {
        "rsi": _safe_last(rsi),
        "macd": _safe_last(macd.macd()),
        "macd_signal": _safe_last(macd.macd_signal()),
        "macd_hist": _safe_last(macd.macd_diff()),
        "bb_upper": _safe_last(bb.bollinger_hband()),
        "bb_lower": _safe_last(bb.bollinger_lband()),
        "bb_mid": _safe_last(bb.bollinger_mavg()),
        "sma_50": _safe_last(close.rolling(50).mean()),
        "sma_200": _safe_last(close.rolling(200).mean()),
        "last_close": last_close,
    }


def _safe_last(series: pd.Series) -> float | None:
    if series is None or series.empty:
        return None
    val = series.iloc[-1]
    if pd.isna(val):
        return None
    return float(round(val, 4))


# --- Risk metrics -----------------------------------------------------------

def compute_risk(df: pd.DataFrame, benchmark_df: pd.DataFrame | None = None) -> dict[str, Any]:
    if df is None or df.empty or len(df) < 30:
        return {}
    close = df["Close"].astype(float)
    returns = close.pct_change().dropna()
    if returns.empty:
        return {}

    annualized_vol = float(returns.std() * np.sqrt(252) * 100)
    cumulative = (1 + returns).cumprod()
    peak = cumulative.cummax()
    drawdown = (cumulative / peak) - 1.0
    max_drawdown = float(drawdown.min() * 100)

    beta = None
    if benchmark_df is not None and not benchmark_df.empty:
        bench_returns = benchmark_df["Close"].astype(float).pct_change().dropna()
        aligned = pd.concat([returns, bench_returns], axis=1, join="inner").dropna()
        if len(aligned) > 30 and aligned.iloc[:, 1].var() > 0:
            cov = aligned.iloc[:, 0].cov(aligned.iloc[:, 1])
            beta = float(round(cov / aligned.iloc[:, 1].var(), 3))

    return {
        "annualized_volatility_pct": round(annualized_vol, 2),
        "max_drawdown_pct": round(max_drawdown, 2),
        "beta": beta,
        "sample_size": int(len(returns)),
    }


# --- Per-stock + per-portfolio analysis ------------------------------------

@dataclass
class StockAnalysis:
    ticker: str
    quote: dict[str, Any] | None
    info: dict[str, Any]
    indicators: dict[str, Any]
    risk: dict[str, Any]
    signal: str          # bullish | bearish | neutral
    recommendation: str  # buy | sell | hold
    rationale: list[str]


async def analyze_stock(ticker: str) -> StockAnalysis:
    quote, info, df, bench_df = await _gather_inputs(ticker)
    indicators = compute_indicators(df)
    risk = compute_risk(df, bench_df)
    signal, rec, rationale = _summarize(quote, indicators, risk, info)
    return StockAnalysis(
        ticker=ticker.upper(),
        quote=quote,
        info=info,
        indicators=indicators,
        risk=risk,
        signal=signal,
        recommendation=rec,
        rationale=rationale,
    )


async def _gather_inputs(ticker: str):
    import asyncio
    quote, info, df, bench = await asyncio.gather(
        market_data.get_quote(ticker),
        market_data.get_info(ticker),
        market_data.get_history(ticker, period="1y"),
        market_data.get_history(BENCHMARK, period="1y"),
    )
    return quote, info, df, bench


def _summarize(
    quote: dict[str, Any] | None,
    ind: dict[str, Any],
    risk: dict[str, Any],
    info: dict[str, Any],
) -> tuple[str, str, list[str]]:
    rationale: list[str] = []
    bull, bear = 0, 0

    rsi = ind.get("rsi")
    if rsi is not None:
        if rsi < 30:
            bull += 1
            rationale.append(f"RSI {rsi:.1f} suggests oversold conditions.")
        elif rsi > 70:
            bear += 1
            rationale.append(f"RSI {rsi:.1f} suggests overbought conditions.")
        else:
            rationale.append(f"RSI {rsi:.1f} is in neutral territory.")

    macd_hist = ind.get("macd_hist")
    if macd_hist is not None:
        if macd_hist > 0:
            bull += 1
            rationale.append("MACD histogram is positive (bullish momentum).")
        elif macd_hist < 0:
            bear += 1
            rationale.append("MACD histogram is negative (bearish momentum).")

    sma50, sma200 = ind.get("sma_50"), ind.get("sma_200")
    if sma50 and sma200:
        if sma50 > sma200:
            bull += 1
            rationale.append("Price trend: 50-DMA > 200-DMA (golden cross territory).")
        else:
            bear += 1
            rationale.append("Price trend: 50-DMA < 200-DMA (death cross territory).")

    pe = info.get("pe_ratio")
    if pe is not None:
        if 0 < pe < 15:
            bull += 1
            rationale.append(f"P/E {pe:.1f} appears attractive.")
        elif pe > 50:
            bear += 1
            rationale.append(f"P/E {pe:.1f} is elevated.")

    vol = risk.get("annualized_volatility_pct")
    if vol is not None:
        if vol > 50:
            rationale.append(f"High volatility ({vol:.1f}% annualised).")
        elif vol < 15:
            rationale.append(f"Low volatility ({vol:.1f}% annualised).")

    if bull - bear >= 2:
        return "bullish", "buy", rationale
    if bear - bull >= 2:
        return "bearish", "sell", rationale
    return "neutral", "hold", rationale


# --- Portfolio-level aggregation -------------------------------------------

@dataclass
class PortfolioRisk:
    total_value: float
    invested: float
    pnl: float
    pnl_pct: float
    concentration_top1_pct: float
    concentration_top3_pct: float
    sector_breakdown: dict[str, float]
    holdings: list[dict[str, Any]]


async def analyze_portfolio(holdings: list[Any]) -> PortfolioRisk:
    """Holdings is a list of objects with .ticker, .quantity, .avg_price.

    Returns total exposure, P&L, sector mix, and concentration.
    """
    if not holdings:
        return PortfolioRisk(
            total_value=0.0,
            invested=0.0,
            pnl=0.0,
            pnl_pct=0.0,
            concentration_top1_pct=0.0,
            concentration_top3_pct=0.0,
            sector_breakdown={},
            holdings=[],
        )

    tickers = [h.ticker for h in holdings]
    quotes, sectors = await _gather_portfolio(tickers)

    rows: list[dict[str, Any]] = []
    total_value = 0.0
    invested = 0.0
    sectors_value: dict[str, float] = {}

    for h in holdings:
        q = quotes.get(h.ticker) or {}
        price = float(q.get("price") or h.avg_price)
        value = float(h.quantity) * price
        cost = float(h.quantity) * float(h.avg_price)
        pnl = value - cost
        sector = sectors.get(h.ticker) or "Unknown"
        rows.append(
            {
                "ticker": h.ticker,
                "quantity": float(h.quantity),
                "avg_price": float(h.avg_price),
                "ltp": price,
                "value": round(value, 2),
                "invested": round(cost, 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round((pnl / cost) * 100 if cost else 0, 2),
                "sector": sector,
            }
        )
        total_value += value
        invested += cost
        sectors_value[sector] = sectors_value.get(sector, 0.0) + value

    rows.sort(key=lambda r: r["value"], reverse=True)
    top1 = (rows[0]["value"] / total_value * 100) if rows and total_value else 0.0
    top3 = sum(r["value"] for r in rows[:3]) / total_value * 100 if total_value else 0.0
    sector_breakdown = {
        s: round((v / total_value) * 100, 2) for s, v in sectors_value.items()
    } if total_value else {}

    return PortfolioRisk(
        total_value=round(total_value, 2),
        invested=round(invested, 2),
        pnl=round(total_value - invested, 2),
        pnl_pct=round((total_value - invested) / invested * 100, 2) if invested else 0.0,
        concentration_top1_pct=round(top1, 2),
        concentration_top3_pct=round(top3, 2),
        sector_breakdown=sector_breakdown,
        holdings=rows,
    )


async def _gather_portfolio(tickers: list[str]):
    import asyncio
    quotes, infos = await asyncio.gather(
        market_data.get_quotes_bulk(tickers),
        asyncio.gather(*(market_data.get_info(t) for t in tickers)),
    )
    sectors = {t: (info or {}).get("sector") for t, info in zip(tickers, infos, strict=True)}
    return quotes, sectors
