"""Per-user portfolio holdings."""
from __future__ import annotations

import uuid
from datetime import datetime, date

from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Holding(Base, TimestampMixin):
    __tablename__ = "holding"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True, nullable=False
    )

    ticker: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    exchange: Mapped[str] = mapped_column(String(8), default="NSE", nullable=False)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    avg_price: Mapped[float] = mapped_column(Float, nullable=False)
    buy_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    sector: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(
        String(32), default="manual", nullable=False
    )  # manual | csv | upstox | angel_one | indmoney | groww
    source_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
