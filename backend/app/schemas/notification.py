"""Pydantic schemas for per-user notification preferences."""
from __future__ import annotations

import re

from pydantic import BaseModel, EmailStr, Field, field_validator


PHONE_RE = re.compile(r"^\+\d{8,15}$")


class NotificationPrefsRead(BaseModel):
    inapp_enabled: bool
    email_enabled: bool
    telegram_enabled: bool
    sms_enabled: bool

    email_recipients: list[EmailStr] = Field(default_factory=list)

    telegram_chat_id: str | None = None
    telegram_bot_name: str | None = None
    telegram_bot_username: str | None = None
    telegram_token_set: bool = False

    phone_e164: str | None = None
    alert_types: dict = Field(default_factory=dict)

    quiet_hours_enabled: bool = False
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    quiet_hours_tz: str = "Asia/Kolkata"

    gemini_key_set: bool = False
    groq_key_set: bool = False
    ollama_base_url: str | None = None


class NotificationPrefsUpdate(BaseModel):
    inapp_enabled: bool | None = None
    email_enabled: bool | None = None
    telegram_enabled: bool | None = None
    sms_enabled: bool | None = None

    email_recipients: list[EmailStr] | None = None
    phone_e164: str | None = None
    alert_types: dict | None = None

    quiet_hours_enabled: bool | None = None
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    quiet_hours_tz: str | None = None

    ollama_base_url: str | None = None

    @field_validator("phone_e164")
    @classmethod
    def _validate_phone(cls, v: str | None):
        if v in (None, ""):
            return None
        if not PHONE_RE.match(v):
            raise ValueError("Phone number must be E.164, e.g. +919876543210")
        return v


class ApiKeyUpdate(BaseModel):
    """Used by both Telegram-token-set and per-user LLM-key-set endpoints."""
    value: str | None = None
