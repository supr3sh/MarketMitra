"""Pluggable LLM providers (Gemini / Groq / Ollama / Noop).

Per-user override: if `NotificationPreferences` has a non-empty key for the
provider, we use it; otherwise we fall back to the operator-scoped key from
settings. Choice of provider is operator-scoped (LLM_PROVIDER env).
"""
from app.llm.base import LLMMessage, LLMProvider
from app.llm.factory import get_llm

__all__ = ["LLMProvider", "LLMMessage", "get_llm"]
