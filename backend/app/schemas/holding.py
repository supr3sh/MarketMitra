"""Pydantic schemas for portfolio holdings."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


HoldingSource = Literal["manual", "csv", "broker"]


class HoldingBase(BaseModel):
    ticker: str = Field(min_length=1, max_length=32)
    quantity: float = Field(gt=0)
    avg_price: float = Field(gt=0)
    buy_date: date | None = None
    sector: str | None = None

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, v: str) -> str:
        return v.strip().upper().replace(" ", "")


class HoldingCreate(HoldingBase):
    source: HoldingSource = "manual"


class HoldingUpdate(BaseModel):
    quantity: float | None = Field(default=None, gt=0)
    avg_price: float | None = Field(default=None, gt=0)
    buy_date: date | None = None
    sector: str | None = None


class HoldingRead(HoldingBase):
    id: uuid.UUID
    source: HoldingSource
    created_at: datetime

    model_config = {"from_attributes": True}


class CsvImportPreview(BaseModel):
    detected_format: str
    rows: list[HoldingCreate]
    skipped: list[dict]


class CsvImportResult(BaseModel):
    detected_format: str
    inserted: int
    updated: int
    skipped: int
    errors: list[dict] = Field(default_factory=list)
