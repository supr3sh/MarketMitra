"""Broker connection endpoints (OAuth + token-paste + sync + disconnect)."""
from __future__ import annotations

import json
import logging
import secrets
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.connectors import get_connector, supported_brokers
from app.core.config import settings
from app.core.db import get_async_session
from app.core.security import fernet
from app.models.broker_conn import BrokerConnection
from app.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter()


class TokenPayload(BaseModel):
    token: str


# --- List supported brokers + per-user status -------------------------------

@router.get("")
async def list_brokers(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    res = await session.execute(
        select(BrokerConnection).where(BrokerConnection.user_id == user.id)
    )
    conns = {c.broker: c for c in res.scalars().all()}

    out = []
    for b in supported_brokers():
        c = conns.get(b.name)
        out.append(
            {
                "name": b.name,
                "display_name": b.display_name,
                "auth_type": b.auth_type,
                "warnings": b.setup_warnings,
                "status": c.status if c else "not_connected",
                "last_sync_at": c.last_sync_at.isoformat() if c and c.last_sync_at else None,
                "last_sync_error": c.last_sync_error if c else None,
                "deployed_public_ip": settings.deployed_public_ip if b.name == "indmoney" else None,
            }
        )
    return out


# --- OAuth start / callback -------------------------------------------------

@router.get("/{broker}/oauth/start")
async def oauth_start(
    broker: str,
    request: Request,
    user: User = Depends(current_active_user),
):
    try:
        connector = get_connector(broker)
    except KeyError:
        raise HTTPException(404, "Unknown broker") from None
    if connector.auth_type != "oauth":
        raise HTTPException(400, f"{broker} does not use OAuth")

    state = secrets.token_urlsafe(24)
    request.session[f"oauth_state_{broker}"] = state
    request.session[f"oauth_user_{broker}"] = str(user.id)
    return {"authorize_url": connector.authorize_url(state=state)}


@router.get("/{broker}/callback")
async def oauth_callback(
    broker: str,
    request: Request,
    code: str = Query(...),
    state: str = Query(...),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        connector = get_connector(broker)
    except KeyError:
        raise HTTPException(404, "Unknown broker") from None

    expected_state = request.session.get(f"oauth_state_{broker}")
    user_id = request.session.get(f"oauth_user_{broker}")
    if not expected_state or expected_state != state or not user_id:
        raise HTTPException(400, "Invalid OAuth state. Restart the flow.")

    try:
        tokens = await connector.exchange_code(code)
    except Exception as e:  # noqa: BLE001
        logger.exception("OAuth exchange failed for %s", broker)
        raise HTTPException(400, f"Token exchange failed: {e}") from e

    await _upsert_connection(session, user_id, broker, connector.auth_type, tokens)
    request.session.pop(f"oauth_state_{broker}", None)
    request.session.pop(f"oauth_user_{broker}", None)
    return RedirectResponse(url=f"{settings.app_base_url}/settings/brokers?connected={broker}")


# --- Token-paste flow -------------------------------------------------------

@router.post("/{broker}/token")
async def submit_token(
    broker: str,
    payload: TokenPayload = Body(...),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        connector = get_connector(broker)
    except KeyError:
        raise HTTPException(404, "Unknown broker") from None
    if connector.auth_type != "token_paste":
        raise HTTPException(400, f"{broker} uses OAuth, not token paste")
    try:
        auth = connector.validate_token(payload.token)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    await _upsert_connection(session, user.id, broker, connector.auth_type, auth)
    return {"status": "connected"}


# --- Manual sync + disconnect ----------------------------------------------

@router.post("/{broker}/sync")
async def sync_now(
    broker: str,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    res = await session.execute(
        select(BrokerConnection).where(
            BrokerConnection.user_id == user.id,
            BrokerConnection.broker == broker,
        )
    )
    conn = res.scalar_one_or_none()
    if conn is None:
        raise HTTPException(404, "Broker not connected")
    try:
        connector = get_connector(broker)
        n = await connector.sync_holdings(session, conn)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Sync failed: {e}") from e
    return {"synced": n}


@router.delete("/{broker}")
async def disconnect(
    broker: str,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    from sqlalchemy import delete
    await session.execute(
        delete(BrokerConnection).where(
            BrokerConnection.user_id == user.id,
            BrokerConnection.broker == broker,
        )
    )
    await session.commit()
    return {"disconnected": broker}


# --- Helpers ---------------------------------------------------------------

async def _upsert_connection(
    session: AsyncSession,
    user_id,
    broker: str,
    auth_type: str,
    auth: dict[str, Any],
) -> None:
    encrypted = fernet.encrypt(json.dumps(auth).encode("utf-8"))
    res = await session.execute(
        select(BrokerConnection).where(
            BrokerConnection.user_id == user_id,
            BrokerConnection.broker == broker,
        )
    )
    conn = res.scalar_one_or_none()
    if conn is None:
        session.add(
            BrokerConnection(
                user_id=user_id,
                broker=broker,
                auth_type=auth_type,
                auth_blob_encrypted=encrypted,
                status="connected",
            )
        )
    else:
        conn.auth_blob_encrypted = encrypted
        conn.auth_type = auth_type
        conn.status = "connected"
        conn.last_sync_error = None
    await session.commit()
