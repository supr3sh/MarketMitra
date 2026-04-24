"""Rule-based fallback provider used when no LLM is configured.

Stitches together the user's existing structured analysis into prose so the
UI never shows an empty rationale. Useful for offline / CI / first-run.
"""
from __future__ import annotations

from app.llm.base import LLMMessage, LLMProvider


class NoopProvider(LLMProvider):
    name = "noop"

    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.4,
        max_tokens: int = 600,
    ) -> str:
        last_user = next(
            (m.content for m in reversed(messages) if m.role == "user"), ""
        )
        first_lines = [ln.strip() for ln in last_user.splitlines() if ln.strip()]
        head = first_lines[:8]
        return (
            "MarketMitra summary (LLM not configured — using rule-based fallback):\n"
            + "\n".join(f"- {line}" for line in head)
            + "\n\nNote: Configure LLM_PROVIDER + an API key in .env to enable richer "
            "AI-generated rationales."
        )
