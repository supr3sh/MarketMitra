"""In-app alert feed endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.alert import Alert
from app.models.user import User

router = APIRouter()


@router.get("")
async def list_alerts(
    unread_only: bool = Query(False),
    severity: str | None = Query(None, pattern="^(red|amber|green|blue)$"),
    alert_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = (
        select(Alert)
        .where(Alert.user_id == user.id)
        .order_by(Alert.created_at.desc())
        .limit(limit)
    )
    if unread_only:
        stmt = stmt.where(Alert.is_read.is_(False))
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if alert_type:
        stmt = stmt.where(Alert.alert_type == alert_type)
    res = await session.execute(stmt)
    return [
        {
            "id": str(a.id),
            "alert_type": a.alert_type,
            "severity": a.severity,
            "title": a.title,
            "body": a.body,
            "tickers": a.tickers,
            "channels_sent": a.channels_sent,
            "extra": a.extra,
            "is_read": a.is_read,
            "read_at": a.read_at.isoformat() if a.read_at else None,
            "created_at": a.created_at.isoformat(),
        }
        for a in res.scalars().all()
    ]


@router.get("/unread-count")
async def unread_count(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    res = await session.execute(
        select(func.count(Alert.id)).where(
            Alert.user_id == user.id, Alert.is_read.is_(False)
        )
    )
    return {"count": int(res.scalar() or 0)}


@router.post("/{alert_id}/read")
async def mark_read(
    alert_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    res = await session.execute(
        update(Alert)
        .where(Alert.id == alert_id, Alert.user_id == user.id)
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    if res.rowcount == 0:
        raise HTTPException(404, "Alert not found")
    await session.commit()
    return {"ok": True}


@router.post("/read-all")
async def mark_all_read(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    res = await session.execute(
        update(Alert)
        .where(Alert.user_id == user.id, Alert.is_read.is_(False))
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    await session.commit()
    return {"updated": res.rowcount}
