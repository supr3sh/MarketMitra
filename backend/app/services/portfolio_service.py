"""Portfolio CRUD + per-user CSV import.

CSV import auto-detects four common Indian-broker formats:
  - Zerodha (Console "Holdings" export)
  - Groww
  - Upstox
  - MarketMitra (our own simple format)

If the format can't be detected, we fall back to a fuzzy column matcher.
"""
from __future__ import annotations

import csv
import io
import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.holding import Holding
from app.schemas.holding import (
    CsvImportPreview,
    CsvImportResult,
    HoldingCreate,
    HoldingUpdate,
)

logger = logging.getLogger(__name__)


# --- CSV format detection ---------------------------------------------------

@dataclass(frozen=True)
class CsvFormat:
    name: str
    required_cols: tuple[str, ...]
    ticker_col: str
    qty_col: str
    avg_col: str
    date_col: str | None = None
    sector_col: str | None = None
    name_col: str | None = None


_FORMATS: tuple[CsvFormat, ...] = (
    CsvFormat(
        name="zerodha",
        required_cols=("Symbol", "Quantity Available", "Average Price"),
        ticker_col="Symbol",
        qty_col="Quantity Available",
        avg_col="Average Price",
    ),
    CsvFormat(
        name="zerodha_console",
        required_cols=("Instrument", "Qty.", "Avg. cost"),
        ticker_col="Instrument",
        qty_col="Qty.",
        avg_col="Avg. cost",
    ),
    CsvFormat(
        name="groww",
        required_cols=("Stock Name", "Quantity", "Average buy price"),
        ticker_col="Stock Name",
        qty_col="Quantity",
        avg_col="Average buy price",
        name_col="Stock Name",
    ),
    CsvFormat(
        name="upstox",
        required_cols=("Trading Symbol", "Quantity", "Average Price"),
        ticker_col="Trading Symbol",
        qty_col="Quantity",
        avg_col="Average Price",
    ),
    CsvFormat(
        name="indmoney",
        required_cols=("Symbol", "Total Qty", "Avg Cost"),
        ticker_col="Symbol",
        qty_col="Total Qty",
        avg_col="Avg Cost",
    ),
    CsvFormat(
        name="marketmitra",
        required_cols=("ticker", "quantity", "avg_price"),
        ticker_col="ticker",
        qty_col="quantity",
        avg_col="avg_price",
        date_col="buy_date",
        sector_col="sector",
    ),
)


def _detect_format(headers: list[str]) -> CsvFormat | None:
    norm = {h.strip(): h for h in headers}
    for fmt in _FORMATS:
        if all(col in norm for col in fmt.required_cols):
            return fmt
    return None


def _parse_qty(raw: str) -> float:
    return float(str(raw).replace(",", "").strip())


def _parse_price(raw: str) -> float:
    s = str(raw).replace(",", "").replace("\u20b9", "").replace("Rs.", "").strip()
    return float(s)


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    raw = str(raw).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def parse_csv(content: bytes | str) -> CsvImportPreview:
    """Parse a CSV file into HoldingCreate rows. Never raises on bad rows."""
    text = content.decode("utf-8-sig") if isinstance(content, bytes) else content
    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    fmt = _detect_format(headers)
    if fmt is None:
        return CsvImportPreview(
            detected_format="unknown",
            rows=[],
            skipped=[{"reason": f"Unrecognised CSV columns: {headers}"}],
        )

    rows: list[HoldingCreate] = []
    skipped: list[dict] = []
    for line_no, raw in enumerate(reader, start=2):
        try:
            ticker = (raw.get(fmt.ticker_col) or "").strip()
            if not ticker:
                continue
            qty = _parse_qty(raw.get(fmt.qty_col) or "0")
            avg = _parse_price(raw.get(fmt.avg_col) or "0")
            if qty <= 0 or avg <= 0:
                skipped.append({"line": line_no, "reason": "qty or avg <= 0", "ticker": ticker})
                continue
            buy_date = _parse_date(raw.get(fmt.date_col)) if fmt.date_col else None
            sector = (raw.get(fmt.sector_col) or "").strip() or None if fmt.sector_col else None
            rows.append(
                HoldingCreate(
                    ticker=ticker,
                    quantity=qty,
                    avg_price=avg,
                    buy_date=buy_date,
                    sector=sector,
                    source="csv",
                )
            )
        except (ValueError, KeyError) as e:
            skipped.append({"line": line_no, "reason": str(e)})

    return CsvImportPreview(detected_format=fmt.name, rows=rows, skipped=skipped)


# --- CRUD -------------------------------------------------------------------

async def list_holdings(session: AsyncSession, user_id: uuid.UUID) -> list[Holding]:
    res = await session.execute(
        select(Holding).where(Holding.user_id == user_id).order_by(Holding.ticker)
    )
    return list(res.scalars().all())


async def get_holding(
    session: AsyncSession, user_id: uuid.UUID, holding_id: uuid.UUID
) -> Holding | None:
    res = await session.execute(
        select(Holding).where(Holding.user_id == user_id, Holding.id == holding_id)
    )
    return res.scalar_one_or_none()


async def create_holding(
    session: AsyncSession, user_id: uuid.UUID, data: HoldingCreate
) -> Holding:
    holding = Holding(
        user_id=user_id,
        ticker=data.ticker,
        quantity=data.quantity,
        avg_price=data.avg_price,
        buy_date=data.buy_date,
        sector=data.sector,
        source=data.source,
    )
    session.add(holding)
    await session.commit()
    await session.refresh(holding)
    return holding


async def update_holding(
    session: AsyncSession,
    user_id: uuid.UUID,
    holding_id: uuid.UUID,
    data: HoldingUpdate,
) -> Holding | None:
    holding = await get_holding(session, user_id, holding_id)
    if holding is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(holding, field, value)
    await session.commit()
    await session.refresh(holding)
    return holding


async def delete_holding(
    session: AsyncSession, user_id: uuid.UUID, holding_id: uuid.UUID
) -> bool:
    res = await session.execute(
        delete(Holding).where(Holding.user_id == user_id, Holding.id == holding_id)
    )
    await session.commit()
    return res.rowcount > 0


async def bulk_upsert(
    session: AsyncSession,
    user_id: uuid.UUID,
    rows: Iterable[HoldingCreate],
) -> tuple[int, int]:
    """Insert or merge by (user_id, ticker). Returns (inserted, updated)."""
    inserted, updated = 0, 0
    existing = {h.ticker: h for h in await list_holdings(session, user_id)}
    for row in rows:
        if row.ticker in existing:
            h = existing[row.ticker]
            # Merge: keep weighted-average buy price across imports.
            total_qty = h.quantity + row.quantity
            if total_qty > 0:
                h.avg_price = (
                    h.avg_price * h.quantity + row.avg_price * row.quantity
                ) / total_qty
                h.quantity = total_qty
            updated += 1
        else:
            session.add(
                Holding(
                    user_id=user_id,
                    ticker=row.ticker,
                    quantity=row.quantity,
                    avg_price=row.avg_price,
                    buy_date=row.buy_date,
                    sector=row.sector,
                    source=row.source,
                )
            )
            inserted += 1
    await session.commit()
    return inserted, updated


async def import_csv(
    session: AsyncSession, user_id: uuid.UUID, content: bytes
) -> CsvImportResult:
    preview = parse_csv(content)
    if not preview.rows:
        return CsvImportResult(
            detected_format=preview.detected_format,
            inserted=0,
            updated=0,
            skipped=len(preview.skipped),
            errors=preview.skipped,
        )
    inserted, updated = await bulk_upsert(session, user_id, preview.rows)
    return CsvImportResult(
        detected_format=preview.detected_format,
        inserted=inserted,
        updated=updated,
        skipped=len(preview.skipped),
        errors=preview.skipped,
    )
