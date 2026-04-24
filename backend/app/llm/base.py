"""Abstract LLM provider interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal


Role = Literal["system", "user", "assistant"]


@dataclass
class LLMMessage:
    role: Role
    content: str


class LLMProvider(ABC):
    name: str = "abstract"

    @abstractmethod
    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.4,
        max_tokens: int = 600,
    ) -> str:
        """Return the assistant's reply text."""

    async def explain(self, prompt: str, *, system: str | None = None) -> str:
        msgs: list[LLMMessage] = []
        if system:
            msgs.append(LLMMessage("system", system))
        msgs.append(LLMMessage("user", prompt))
        return await self.complete(msgs)
