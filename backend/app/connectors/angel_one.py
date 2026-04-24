"""Angel One (SmartAPI) connector — token-paste flavour.

Angel One uses a publishable session token model. The user generates a
session token (or an API key + JWT) and pastes it into the app. We treat it
as token-paste for simplicity; full SmartAPI login can be added later via
the SmartAPI Python SDK.

Docs: https://smartapi.angelbroking.com/
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

from app.connectors.base import BrokerConnector, BrokerHolding
from app.core.config import settings

logger = logging.getLogger(__name__)


class AngelOneConnector(BrokerConnector):
    name = "angel_one"
    auth_type = "token_paste"
    display_name = "Angel One (SmartAPI)"
    setup_warnings = [
        "Generate a SmartAPI session token from the SmartAPI portal first.",
        "Tokens expire daily; you'll need to refresh manually.",
    ]

    HOLDINGS_URL = "https://apiconnect.angelbroking.com/rest/secure/angelbroking/portfolio/v1/getHolding"

    def validate_token(self, token: str) -> dict[str, Any]:
        if len(token) < 10:
            raise ValueError("Token looks too short.")
        return {"jwt_token": token, "api_key": settings.angel_one_api_key}

    async def fetch_holdings(self, auth: dict[str, Any]) -> list[BrokerHolding]:
        jwt = auth.get("jwt_token")
        api_key = auth.get("api_key") or settings.angel_one_api_key
        if not jwt:
            raise RuntimeError("Missing Angel One JWT token.")
        headers = {
            "Authorization": f"Bearer {jwt}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-UserType": "USER",
            "X-SourceID": "WEB",
            "X-PrivateKey": api_key,
        }
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(self.HOLDINGS_URL, headers=headers)
            r.raise_for_status()
            data = (r.json() or {}).get("data", []) or []
        results: list[BrokerHolding] = []
        for row in data:
            qty = float(row.get("quantity") or 0)
            avg = float(row.get("averageprice") or 0)
            if qty <= 0 or avg <= 0:
                continue
            results.append(
                BrokerHolding(
                    ticker=str(row.get("tradingsymbol") or "").upper().replace("-EQ", ""),
                    quantity=qty,
                    avg_price=avg,
                    exchange=row.get("exchange") or "NSE",
                )
            )
        return results
