"""INDmoney connector — token-paste only (no public API).

INDmoney does not publish a retail-broker API. The user generates a session
token from the INDmoney developer portal (requires IP whitelisting). This
connector validates the token and lets the user manually trigger a sync
which is currently a no-op (we surface a helpful error).

When INDmoney exposes a holdings endpoint, fill in `fetch_holdings`.
"""
from __future__ import annotations

import logging
from typing import Any

from app.connectors.base import BrokerConnector, BrokerHolding

logger = logging.getLogger(__name__)


class IndMoneyConnector(BrokerConnector):
    name = "indmoney"
    auth_type = "token_paste"
    display_name = "INDmoney"
    setup_warnings = [
        "INDmoney requires IP whitelisting in the developer portal.",
        "There is no public retail-broker API; sync uses the developer token.",
        "If INDmoney rejects the request, re-paste the token after IP whitelist updates.",
    ]

    def validate_token(self, token: str) -> dict[str, Any]:
        if len(token) < 12:
            raise ValueError("Token looks too short.")
        return {"token": token}

    async def fetch_holdings(self, auth: dict[str, Any]) -> list[BrokerHolding]:
        raise RuntimeError(
            "INDmoney sync is not yet supported (no public holdings API). "
            "Use CSV import in the meantime."
        )
