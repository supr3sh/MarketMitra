"""DPDP Act / GDPR-style data export + account deletion endpoints."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.alert import Alert
from app.models.broker_conn import BrokerConnection
from app.models.holding import Holding
from app.models.notification import NotificationPreferences
from app.models.user import User

router = APIRouter()


class DeleteConfirm(BaseModel):
    confirm: str


@router.get("/export")
async def export_my_data(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    holdings = (await session.execute(
        select(Holding).where(Holding.user_id == user.id)
    )).scalars().all()
    alerts = (await session.execute(
        select(Alert).where(Alert.user_id == user.id)
    )).scalars().all()
    prefs = (await session.execute(
        select(NotificationPreferences).where(NotificationPreferences.user_id == user.id)
    )).scalar_one_or_none()
    brokers = (await session.execute(
        select(BrokerConnection).where(BrokerConnection.user_id == user.id)
    )).scalars().all()

    return JSONResponse(
        content={
            "user": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "is_verified": user.is_verified,
            },
            "holdings": [
                {
                    "ticker": h.ticker,
                    "quantity": h.quantity,
                    "avg_price": h.avg_price,
                    "buy_date": h.buy_date.isoformat() if h.buy_date else None,
                    "sector": h.sector,
                    "source": h.source,
                }
                for h in holdings
            ],
            "alerts": [
                {
                    "title": a.title,
                    "body": a.body,
                    "alert_type": a.alert_type,
                    "severity": a.severity,
                    "created_at": a.created_at.isoformat(),
                    "is_read": a.is_read,
                }
                for a in alerts
            ],
            "notification_preferences": (
                {
                    "channels": {
                        "inapp": prefs.inapp_enabled,
                        "email": prefs.email_enabled,
                        "telegram": prefs.telegram_enabled,
                        "sms": prefs.sms_enabled,
                    },
                    "email_recipients": prefs.email_recipients,
                    "alert_types": prefs.alert_types,
                    "quiet_hours": {
                        "enabled": prefs.quiet_hours_enabled,
                        "start": prefs.quiet_hours_start,
                        "end": prefs.quiet_hours_end,
                        "tz": prefs.quiet_hours_tz,
                    },
                }
                if prefs
                else None
            ),
            "broker_connections": [
                {
                    "broker": b.broker,
                    "status": b.status,
                    "last_sync_at": b.last_sync_at.isoformat() if b.last_sync_at else None,
                }
                for b in brokers
            ],
            "exported_at": datetime.now(timezone.utc).isoformat(),
        },
        headers={
            "Content-Disposition": f"attachment; filename=marketmitra-export-{user.id}.json"
        },
    )


@router.post("/delete-account")
async def delete_account(
    payload: DeleteConfirm,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if payload.confirm.strip().lower() != "delete my account":
        raise HTTPException(400, "Type 'delete my account' to confirm.")
    # CASCADE on user deletes holdings/alerts/prefs/brokers via FK ondelete=CASCADE.
    await session.execute(delete(User).where(User.id == user.id))
    await session.commit()
    return {"deleted": True}
