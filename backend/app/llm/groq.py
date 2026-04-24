"""Groq provider (free tier — Llama / Mixtral hosted models)."""
from __future__ import annotations

import logging

import httpx

from app.llm.base import LLMMessage, LLMProvider

logger = logging.getLogger(__name__)


class GroqProvider(LLMProvider):
    name = "groq"
    endpoint = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant") -> None:
        if not api_key:
            raise ValueError("Groq API key is required.")
        self.api_key = api_key
        self.model = model

    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.4,
        max_tokens: int = 600,
    ) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(self.endpoint, json=payload, headers=headers)
                r.raise_for_status()
                data = r.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception:  # noqa: BLE001
            logger.exception("Groq call failed")
            return ""
