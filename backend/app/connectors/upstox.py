"""Upstox OAuth 2.0 connector.

Docs: https://upstox.com/developer/api-documentation/
"""
from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

import httpx

from app.connectors.base import BrokerConnector, BrokerHolding
from app.core.config import settings

logger = logging.getLogger(__name__)


class UpstoxConnector(BrokerConnector):
    name = "upstox"
    auth_type = "oauth"
    display_name = "Upstox"

    AUTH_URL = "https://api.upstox.com/v2/login/authorization/dialog"
    TOKEN_URL = "https://api.upstox.com/v2/login/authorization/token"
    HOLDINGS_URL = "https://api.upstox.com/v2/portfolio/long-term-holdings"

    def authorize_url(self, *, state: str) -> str:
        params = {
            "response_type": "code",
            "client_id": settings.upstox_client_id,
            "redirect_uri": settings.upstox_redirect_uri,
            "state": state,
        }
        return f"{self.AUTH_URL}?{urlencode(params)}"

    async def exchange_code(self, code: str) -> dict[str, Any]:
        if not (settings.upstox_client_id and settings.upstox_client_secret):
            raise RuntimeError("Upstox client_id/secret not configured")
        data = {
            "code": code,
            "client_id": settings.upstox_client_id,
            "client_secret": settings.upstox_client_secret,
            "redirect_uri": settings.upstox_redirect_uri,
            "grant_type": "authorization_code",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(
                self.TOKEN_URL,
                data=data,
                headers={"Accept": "application/json"},
            )
            r.raise_for_status()
            return r.json()

    async def fetch_holdings(self, auth: dict[str, Any]) -> list[BrokerHolding]:
        token = auth.get("access_token")
        if not token:
            raise RuntimeError("Missing Upstox access_token")
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(self.HOLDINGS_URL, headers=headers)
            r.raise_for_status()
            data = r.json().get("data", [])
        results: list[BrokerHolding] = []
        for row in data:
            qty = float(row.get("quantity") or 0)
            avg = float(row.get("average_price") or 0)
            if qty <= 0 or avg <= 0:
                continue
            results.append(
                BrokerHolding(
                    ticker=str(row.get("trading_symbol") or row.get("symbol") or "").upper(),
                    quantity=qty,
                    avg_price=avg,
                    exchange=row.get("exchange") or "NSE",
                    name=row.get("company_name"),
                )
            )
        return results
