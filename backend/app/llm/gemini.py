"""Google Gemini provider (free tier available via aistudio.google.com)."""
from __future__ import annotations

import asyncio
import logging

from app.llm.base import LLMMessage, LLMProvider

logger = logging.getLogger(__name__)


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash") -> None:
        if not api_key:
            raise ValueError("Gemini API key is required.")
        self.api_key = api_key
        self.model_name = model
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self._client = genai.GenerativeModel(model)
        except ImportError as e:
            raise RuntimeError(
                "google-generativeai is not installed. Add it to requirements."
            ) from e

    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.4,
        max_tokens: int = 600,
    ) -> str:
        # Gemini uses an alternating user/model conversation. We coalesce the
        # system message into the first user turn so behaviour stays consistent.
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        user_turns = [m for m in messages if m.role != "system"]
        if not user_turns:
            return ""
        first = user_turns[0]
        prompt_first = (
            f"{system}\n\n{first.content}" if system and first.role == "user" else first.content
        )

        history = []
        for i, m in enumerate(user_turns[:-1]):
            content = prompt_first if i == 0 else m.content
            history.append({"role": "user" if m.role == "user" else "model", "parts": [content]})

        last = user_turns[-1]
        last_text = (
            prompt_first if len(user_turns) == 1 else last.content
        )

        def _sync():
            chat = self._client.start_chat(history=history)
            resp = chat.send_message(
                last_text,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                },
            )
            return (resp.text or "").strip()

        try:
            return await asyncio.to_thread(_sync)
        except Exception:  # noqa: BLE001
            logger.exception("Gemini call failed")
            return ""
