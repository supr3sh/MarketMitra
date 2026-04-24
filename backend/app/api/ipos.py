"""IPO calendar endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.user import User
from app.services import ipo_service

router = APIRouter()


@router.get("")
async def list_ipos(
    status: str | None = Query(None, pattern="^(upcoming|open|closed|listed)$"),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    items = await ipo_service.list_ipos(session, status=status)
    return [
        {
            "id": str(i.id),
            "symbol": i.symbol,
            "name": i.name,
            "issue_size_cr": i.issue_size_cr,
            "price_min": i.price_min,
            "price_max": i.price_max,
            "lot_size": i.lot_size,
            "open_date": i.open_date.isoformat() if i.open_date else None,
            "close_date": i.close_date.isoformat() if i.close_date else None,
            "listing_date": i.listing_date.isoformat() if i.listing_date else None,
            "status": i.status,
            "gmp": i.gmp,
            "subscription": i.subscription,
            "score": i.score,
            "rationale": i.rationale,
        }
        for i in items
    ]


@router.post("/refresh")
async def refresh_ipos(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    n = await ipo_service.sync_ipos(session)
    return {"upserted": n}
