"""Application configuration loaded from environment variables.

All settings here are operator-scoped (set once per deployment). Per-user
settings live in the database.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Public URLs
    app_base_url: str = "http://localhost:5173"
    api_base_url: str = "http://localhost:8000"

    # Auth
    jwt_secret: str = Field("dev-only-change-me", min_length=8)
    jwt_lifetime_seconds: int = 60 * 60 * 24 * 7
    cookie_secure: bool = False
    cookie_domain: str | None = "localhost"
    cookie_name: str = "marketmitra_session"

    # SMTP
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "MarketMitra <noreply@marketmitra.local>"
    smtp_tls: bool = True
    smtp_ssl: bool = False

    # Google OAuth
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/auth/google/callback"

    # Encryption (Fernet)
    app_fernet_key: str = ""

    # LLM
    llm_provider: Literal["gemini", "groq", "ollama", "noop"] = "noop"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Brokers
    upstox_client_id: str = ""
    upstox_client_secret: str = ""
    upstox_redirect_uri: str = "http://localhost:8000/api/brokers/upstox/callback"
    angel_one_api_key: str = ""
    angel_one_client_code: str = ""
    angel_one_redirect_uri: str = "http://localhost:8000/api/brokers/angel-one/callback"

    # Database
    database_url: str = "sqlite+aiosqlite:///./marketmitra.db"

    # Scheduler intervals
    scan_interval_minutes: int = 30
    news_interval_minutes: int = 15
    broker_sync_interval_minutes: int = 60
    ipo_scan_interval_minutes: int = 720

    # Rate limits
    rate_limit_login: str = "5/minute"
    rate_limit_register: str = "3/minute"
    rate_limit_api_read: str = "60/minute"
    rate_limit_api_write: str = "30/minute"

    # Public IP (shown in INDmoney IP-whitelist warnings)
    deployed_public_ip: str = "127.0.0.1"

    # Optional FinBERT
    enable_finbert: bool = False

    # CORS
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def database_url_sync(self) -> str:
        """Sync URL used by Alembic offline migrations."""
        return (
            self.database_url
            .replace("+aiosqlite", "")
            .replace("+asyncpg", "")
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
