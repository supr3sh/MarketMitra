"""Build a concrete LLMProvider, optionally with per-user key overrides."""
from __future__ import annotations

import logging

from app.core.config import settings
from app.llm.base import LLMProvider
from app.llm.gemini import GeminiProvider
from app.llm.groq import GroqProvider
from app.llm.noop import NoopProvider
from app.llm.ollama import OllamaProvider

logger = logging.getLogger(__name__)


def get_llm(
    provider: str | None = None,
    *,
    user_overrides: dict | None = None,
) -> LLMProvider:
    """Construct an LLMProvider.

    `user_overrides` may contain any of:
      - gemini_api_key
      - groq_api_key
      - ollama_base_url
    These supersede the operator-scoped settings when non-empty.
    """
    chosen = (provider or settings.llm_provider or "noop").lower()
    overrides = user_overrides or {}

    try:
        if chosen == "gemini":
            key = overrides.get("gemini_api_key") or settings.gemini_api_key
            if key:
                return GeminiProvider(key)
        elif chosen == "groq":
            key = overrides.get("groq_api_key") or settings.groq_api_key
            if key:
                return GroqProvider(key)
        elif chosen == "ollama":
            base = overrides.get("ollama_base_url") or settings.ollama_base_url
            return OllamaProvider(base, model=settings.ollama_model)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to construct LLM provider %s; falling back to noop", chosen)

    if chosen != "noop":
        logger.warning("LLM '%s' not configured; using rule-based fallback.", chosen)
    return NoopProvider()
