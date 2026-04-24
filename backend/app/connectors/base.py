"""Broker connector abstract base.

Each connector is responsible for:
  - producing the OAuth login URL (OAuth brokers only)
  - exchanging the auth code for tokens, and for token-paste brokers,
    accepting a pre-fetched bearer token from the user
  - syncing holdings into the `holding` table

We keep the surface narrow on purpose. INDmoney/Groww have no public APIs,
so their connectors mostly handle credential storage + a periodic
no-op sync that surfaces a helpful error in the UI.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import fernet
from app.models.broker_conn import BrokerConnection


@dataclass
class BrokerHolding:
    ticker: str
    quantity: float
    avg_price: float
    exchange: str = "NSE"
    name: str | None = None


class BrokerConnector(ABC):
    """All broker adapters implement this protocol."""

    name: str = "abstract"
    auth_type: str = "oauth"  # "oauth" or "token_paste"
    display_name: str = "Broker"
    setup_warnings: list[str] = []

    # --- OAuth flow (token-paste connectors raise NotImplementedError) -------
    def authorize_url(self, *, state: str) -> str:
        raise NotImplementedError(f"{self.name} does not use OAuth.")

    async def exchange_code(self, code: str) -> dict[str, Any]:
        raise NotImplementedError(f"{self.name} does not use OAuth.")

    # --- Token-paste flow (OAuth connectors raise NotImplementedError) ------
    def validate_token(self, token: str) -> dict[str, Any]:
        raise NotImplementedError(f"{self.name} does not support token-paste.")

    # --- Common: sync holdings into DB --------------------------------------
    @abstractmethod
    async def fetch_holdings(self, auth: dict[str, Any]) -> list[BrokerHolding]:
        ...

    async def sync_holdings(self, session: AsyncSession, conn: BrokerConnection) -> int:
        """Decrypt creds, fetch holdings, upsert into the user's portfolio."""
        from app.schemas.holding import HoldingCreate
        from app.services import portfolio_service

        try:
            auth = json.loads(fernet.decrypt(conn.auth_blob_encrypted).decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            conn.status = "error"
            conn.last_sync_error = f"Could not decrypt credentials: {e}"
            await session.commit()
            return 0

        try:
            rows = await self.fetch_holdings(auth)
        except Exception as e:  # noqa: BLE001
            conn.status = "error"
            conn.last_sync_error = str(e)[:500]
            await session.commit()
            raise

        creates = [
            HoldingCreate(
                ticker=r.ticker,
                quantity=r.quantity,
                avg_price=r.avg_price,
                source="csv",  # marked as broker via source_ref below
            )
            for r in rows
        ]
        # Wipe and re-insert this broker's prior holdings so quantities stay accurate.
        # (We use source_ref to identify rows that came from this broker connection.)
        from sqlalchemy import delete
        from app.models.holding import Holding
        await session.execute(
            delete(Holding).where(
                Holding.user_id == conn.user_id,
                Holding.source_ref == self.name,
            )
        )
        for c, raw in zip(creates, rows, strict=True):
            session.add(
                Holding(
                    user_id=conn.user_id,
                    ticker=c.ticker,
                    quantity=c.quantity,
                    avg_price=c.avg_price,
                    name=raw.name,
                    exchange=raw.exchange,
                    source=self.name,
                    source_ref=self.name,
                )
            )
        conn.last_sync_at = datetime.utcnow()
        conn.last_sync_error = None
        conn.status = "connected"
        await session.commit()
        return len(rows)
