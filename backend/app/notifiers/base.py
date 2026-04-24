"""Notifier protocol + the structured payload that flows through it."""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class NotificationPayload:
    user_id: uuid.UUID
    alert_type: str        # price_movement | news_impact | ipo | risk | daily_digest
    severity: str          # red | amber | green | blue
    title: str
    body: str              # plain-text/markdown body
    html: str | None = None
    tickers: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


class Notifier(ABC):
    name: str = "abstract"

    @abstractmethod
    async def send(self, payload: NotificationPayload, prefs: Any) -> bool:
        """Send the notification. Return True on success, False on no-op/skip."""
