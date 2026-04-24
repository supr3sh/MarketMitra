"""Broker connector registry."""
from __future__ import annotations

from app.connectors.angel_one import AngelOneConnector
from app.connectors.base import BrokerConnector
from app.connectors.groww import GrowwConnector
from app.connectors.indmoney import IndMoneyConnector
from app.connectors.upstox import UpstoxConnector

_REGISTRY: dict[str, type[BrokerConnector]] = {
    UpstoxConnector.name: UpstoxConnector,
    AngelOneConnector.name: AngelOneConnector,
    IndMoneyConnector.name: IndMoneyConnector,
    GrowwConnector.name: GrowwConnector,
}


def supported_brokers() -> list[BrokerConnector]:
    return [cls() for cls in _REGISTRY.values()]


def get_connector(broker: str) -> BrokerConnector:
    cls = _REGISTRY.get(broker.lower())
    if cls is None:
        raise KeyError(f"Unknown broker: {broker}")
    return cls()
