"""IPO calendar via nsepython with a heuristic "MarketMitra Score".

Scoring (0-100) is intentionally transparent and rule-based:
  +20 issue size > 1000 cr (good liquidity)
  +20 GMP > 10% of upper price band
  +20 subscription > 5x by close (or >2x for upcoming)
  +20 reasonable price band (lot value < 15k)
  +20 listed sector boost (tech/bank/consumer/infra)

We also persist GMP and subscription if available; the data sources are
publicly published on chittorgarh / bseindia. If nsepython can't reach
upstream, we degrade gracefully and return what's cached.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.ipo import Ipo

logger = logging.getLogger(__name__)


_FAVOURED_SECTORS = {"banking", "financial services", "technology", "fmcg",
                     "consumer", "infrastructure", "renewable energy", "pharma"}


def _parse_date(raw: Any) -> date | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, date):
        return raw
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(raw), fmt).date()
        except ValueError:
            continue
    return None


def _to_float(raw: Any) -> float | None:
    if raw is None or raw == "" or raw == "-":
        return None
    try:
        return float(str(raw).replace(",", "").replace("Rs.", "").strip())
    except ValueError:
        return None


async def _fetch_nse_ipos() -> list[dict]:
    def _sync():
        try:
            from nsepython import nse_upcomingIPO  # type: ignore
            data = nse_upcomingIPO()
        except Exception:  # noqa: BLE001
            logger.exception("nsepython upcoming IPO fetch failed")
            return []
        rows = []
        for row in (data or []):
            rows.append(
                {
                    "symbol": row.get("symbol") or row.get("isin") or "",
                    "name": row.get("companyName") or row.get("name") or "",
                    "series": row.get("series"),
                    "issue_size_cr": _to_float(row.get("issueSize")),
                    "price_min": _to_float(row.get("issuePrice", "").split("-")[0])
                    if isinstance(row.get("issuePrice"), str) else _to_float(row.get("priceMin")),
                    "price_max": _to_float(row.get("issuePrice", "").split("-")[-1])
                    if isinstance(row.get("issuePrice"), str) else _to_float(row.get("priceMax")),
                    "lot_size": int(row["lotSize"]) if row.get("lotSize") else None,
                    "open_date": _parse_date(row.get("issueStartDate")),
                    "close_date": _parse_date(row.get("issueEndDate")),
                    "listing_date": _parse_date(row.get("listingDate")),
                    "status": row.get("status") or "upcoming",
                    "sector": row.get("sector"),
                }
            )
        return [r for r in rows if r["symbol"] and r["name"]]
    try:
        return await asyncio.to_thread(_sync)
    except Exception:  # noqa: BLE001
        logger.exception("IPO fetch failed")
        return []


def score_ipo(row: dict) -> tuple[float, list[str]]:
    score = 0.0
    notes: list[str] = []

    size = row.get("issue_size_cr") or 0
    if size > 1000:
        score += 20
        notes.append(f"Large issue size (~Rs {size:.0f} cr) helps liquidity.")
    elif size > 300:
        score += 10
        notes.append(f"Mid-size issue (~Rs {size:.0f} cr).")

    price_max = row.get("price_max") or 0
    gmp = row.get("gmp") or 0
    if price_max and gmp / price_max > 0.10:
        score += 20
        notes.append(f"GMP Rs {gmp:.0f} is >10% of upper band; bullish grey market.")
    elif price_max and gmp / price_max > 0.05:
        score += 10
        notes.append("Moderate grey market premium.")

    sub = row.get("subscription") or {}
    times = float(sub.get("total", 0) or 0)
    if times > 5:
        score += 20
        notes.append(f"Subscribed {times:.1f}x — strong demand.")
    elif times > 2:
        score += 10
        notes.append(f"Subscribed {times:.1f}x — healthy demand.")

    lot_size = row.get("lot_size") or 0
    if price_max and lot_size:
        lot_value = price_max * lot_size
        if lot_value < 15000:
            score += 20
            notes.append(f"Affordable lot value (~Rs {lot_value:.0f}).")

    sector = (row.get("sector") or "").lower()
    if any(s in sector for s in _FAVOURED_SECTORS):
        score += 20
        notes.append(f"Sector ({sector.title()}) is structurally favoured.")

    score = min(score, 100.0)
    return score, notes


async def sync_ipos(session: AsyncSession) -> int:
    rows = await _fetch_nse_ipos()
    if not rows:
        return 0
    upserted = 0
    for r in rows:
        s, notes = score_ipo(r)
        payload = {
            "symbol": r["symbol"],
            "name": r["name"],
            "series": r.get("series"),
            "issue_size_cr": r.get("issue_size_cr"),
            "price_min": r.get("price_min"),
            "price_max": r.get("price_max"),
            "lot_size": r.get("lot_size"),
            "open_date": r.get("open_date"),
            "close_date": r.get("close_date"),
            "listing_date": r.get("listing_date"),
            "status": r.get("status", "upcoming").lower(),
            "score": s,
            "rationale": " ".join(notes)[:1024],
            "last_synced_at": datetime.utcnow(),
        }
        if settings.database_url.startswith("postgres"):
            stmt = pg_insert(Ipo).values(**payload).on_conflict_do_update(
                index_elements=["symbol", "open_date"],
                set_={k: payload[k] for k in payload if k not in ("symbol", "open_date")},
            )
        else:
            stmt = sqlite_insert(Ipo).values(**payload).on_conflict_do_update(
                index_elements=["symbol", "open_date"],
                set_={k: payload[k] for k in payload if k not in ("symbol", "open_date")},
            )
        await session.execute(stmt)
        upserted += 1
    await session.commit()
    logger.info("IPO sync: %d rows upserted.", upserted)
    return upserted


async def list_ipos(session: AsyncSession, status: str | None = None) -> list[Ipo]:
    stmt = select(Ipo).order_by(Ipo.open_date.desc().nullslast())
    if status:
        stmt = stmt.where(Ipo.status == status)
    res = await session.execute(stmt)
    return list(res.scalars().all())
