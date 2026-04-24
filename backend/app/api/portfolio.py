"""Portfolio holdings API: list/create/update/delete + CSV import preview/commit."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.user import User
from app.schemas.holding import (
    CsvImportPreview,
    CsvImportResult,
    HoldingCreate,
    HoldingRead,
    HoldingUpdate,
)
from app.services import analysis_service, portfolio_service

router = APIRouter()


@router.get("/analysis")
async def portfolio_analysis(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Total value, P&L, sector mix, concentration + per-holding LTP/P&L."""
    holdings = await portfolio_service.list_holdings(session, user.id)
    risk = await analysis_service.analyze_portfolio(holdings)
    return {
        "summary": {
            "total_value": risk.total_value,
            "invested": risk.invested,
            "pnl": risk.pnl,
            "pnl_pct": risk.pnl_pct,
            "concentration_top1_pct": risk.concentration_top1_pct,
            "concentration_top3_pct": risk.concentration_top3_pct,
        },
        "sector_breakdown": risk.sector_breakdown,
        "holdings": risk.holdings,
    }


@router.get("/{holding_id}/analysis")
async def stock_analysis(
    holding_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    holding = await portfolio_service.get_holding(session, user.id, holding_id)
    if holding is None:
        raise HTTPException(404, "Holding not found")
    a = await analysis_service.analyze_stock(holding.ticker)
    return {
        "ticker": a.ticker,
        "quote": a.quote,
        "info": a.info,
        "indicators": a.indicators,
        "risk": a.risk,
        "signal": a.signal,
        "recommendation": a.recommendation,
        "rationale": a.rationale,
    }


@router.get("", response_model=list[HoldingRead])
async def list_my_holdings(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    return await portfolio_service.list_holdings(session, user.id)


@router.post("", response_model=HoldingRead, status_code=status.HTTP_201_CREATED)
async def add_holding(
    payload: HoldingCreate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    return await portfolio_service.create_holding(session, user.id, payload)


@router.patch("/{holding_id}", response_model=HoldingRead)
async def edit_holding(
    holding_id: uuid.UUID,
    payload: HoldingUpdate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    holding = await portfolio_service.update_holding(session, user.id, holding_id, payload)
    if holding is None:
        raise HTTPException(status_code=404, detail="Holding not found")
    return holding


@router.delete("/{holding_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_holding(
    holding_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    ok = await portfolio_service.delete_holding(session, user.id, holding_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Holding not found")


@router.post("/import/preview", response_model=CsvImportPreview)
async def import_preview(
    file: UploadFile = File(...),
    user: User = Depends(current_active_user),
):
    content = await file.read()
    preview = portfolio_service.parse_csv(content)
    if preview.detected_format == "unknown":
        raise HTTPException(
            status_code=400,
            detail=(
                "Unable to detect CSV format. Supported: Zerodha, Groww, Upstox, "
                "INDmoney, MarketMitra (ticker, quantity, avg_price)."
            ),
        )
    return preview


@router.post("/import", response_model=CsvImportResult)
async def import_csv(
    file: UploadFile = File(...),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    content = await file.read()
    return await portfolio_service.import_csv(session, user.id, content)
