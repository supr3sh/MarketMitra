"""Sentiment analysis: FinBERT (optional, free) + lightweight fallback.

When `ENABLE_FINBERT=true`, we lazy-load `ProsusAI/finbert` from
HuggingFace. It's ~440MB but free and CPU-friendly.

Otherwise we fall back to a tiny keyword-weighted scorer that's good enough
for headlines (and ships zero dependencies).
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Literal

from app.core.config import settings

logger = logging.getLogger(__name__)

SentimentLabel = Literal["positive", "neutral", "negative"]


_POS = {
    "beat", "beats", "surge", "surges", "record", "growth", "profit", "rally",
    "upgrade", "upgraded", "buy", "outperform", "expansion", "wins", "approved",
    "dividend", "bullish", "strong", "robust", "raises guidance", "rises",
}
_NEG = {
    "miss", "misses", "fall", "falls", "drop", "drops", "loss", "losses",
    "downgrade", "downgraded", "sell", "underperform", "probe", "fraud",
    "scam", "investigation", "fine", "penalty", "warning", "weak", "bearish",
    "cuts guidance", "plunge", "plunges", "crash", "crashes", "lawsuit",
}


def _fallback_score(text: str) -> tuple[float, SentimentLabel]:
    t = (text or "").lower()
    pos = sum(1 for w in _POS if w in t)
    neg = sum(1 for w in _NEG if w in t)
    if pos == neg == 0:
        return 0.0, "neutral"
    score = (pos - neg) / max(pos + neg, 1)
    label: SentimentLabel = (
        "positive" if score > 0.2 else "negative" if score < -0.2 else "neutral"
    )
    return round(score, 3), label


@lru_cache(maxsize=1)
def _finbert_pipeline():
    if not settings.enable_finbert:
        return None
    try:
        from transformers import pipeline
        logger.info("Loading FinBERT (this may take a moment on first call)...")
        return pipeline(
            "sentiment-analysis",
            model="ProsusAI/finbert",
            top_k=None,
        )
    except Exception:  # noqa: BLE001
        logger.exception("FinBERT failed to load; falling back to keyword scorer.")
        return None


def score(text: str) -> tuple[float, SentimentLabel]:
    """Return (score in [-1, 1], label)."""
    if not text:
        return 0.0, "neutral"
    pipe = _finbert_pipeline()
    if pipe is None:
        return _fallback_score(text)
    try:
        results = pipe(text[:512])
        if isinstance(results, list) and results and isinstance(results[0], list):
            results = results[0]
        scores = {r["label"].lower(): float(r["score"]) for r in results}
        pos = scores.get("positive", 0.0)
        neg = scores.get("negative", 0.0)
        composite = pos - neg
        label: SentimentLabel = (
            "positive" if pos > neg and pos > 0.4 else
            "negative" if neg > pos and neg > 0.4 else "neutral"
        )
        return round(composite, 3), label
    except Exception:  # noqa: BLE001
        logger.exception("FinBERT inference failed; using fallback scorer.")
        return _fallback_score(text)
