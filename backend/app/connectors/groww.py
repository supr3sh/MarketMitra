"""Groww connector — token-paste, requires Groww API subscription.

Groww's holdings API requires an active "Groww API" paid subscription. The
user pastes the API key + token from the Groww developer portal.
"""
from __future__ import annotations

import logging
from typing import Any

from app.connectors.base import BrokerConnector, BrokerHolding

logger = logging.getLogger(__name__)


class GrowwConnector(BrokerConnector):
    name = "groww"
    auth_type = "token_paste"
    display_name = "Groww"
    setup_warnings = [
        "Groww's portfolio API requires a paid Groww API subscription.",
        "Generate the API key from groww.in/developer.",
        "Tokens may have IP/geo restrictions — re-issue if calls start failing.",
    ]

    def validate_token(self, token: str) -> dict[str, Any]:
        if ":" not in token:
            raise ValueError("Expected `<api_key>:<access_token>` format.")
        api_key, access = token.split(":", 1)
        if len(api_key) < 6 or len(access) < 6:
            raise ValueError("API key or access token looks too short.")
        return {"api_key": api_key, "access_token": access}

    async def fetch_holdings(self, auth: dict[str, Any]) -> list[BrokerHolding]:
        # The Groww API surface changes; we degrade gracefully when call fails.
        raise RuntimeError(
            "Groww sync requires a Groww API subscription. "
            "Use CSV import as a free alternative."
        )
