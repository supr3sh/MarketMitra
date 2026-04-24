"""Slowapi rate limiter shared across the app."""
from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(key_func=get_remote_address, default_limits=[])

LIMIT_LOGIN = settings.rate_limit_login
LIMIT_REGISTER = settings.rate_limit_register
LIMIT_API_READ = settings.rate_limit_api_read
LIMIT_API_WRITE = settings.rate_limit_api_write
