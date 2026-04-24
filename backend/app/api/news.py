"""News feed endpoints (per-user holdings impact + global filters)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_active_user
from app.core.db import get_async_session
from app.models.user import User
from app.services import news_service

router = APIRouter()


@router.get("")
async def list_news(
    holdings_only: bool = Query(False, description="Only news mentioning my holdings"),
    sentiment: str | None = Query(None, pattern="^(positive|neutral|negative)$"),
    source: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if holdings_only:
        items = await news_service.list_news_for_user(session, user.id, limit=limit)
    else:
        items = await news_service.list_news(
            session,
            sentiment_filter=sentiment,
            sources=[source] if source else None,
            limit=limit,
        )
    return [
        {
            "id": str(n.id),
            "title": n.title,
            "summary": n.summary,
            "url": n.url,
            "source": n.source,
            "published_at": n.published_at.isoformat(),
            "sentiment_score": n.sentiment_score,
            "sentiment_label": n.sentiment_label,
            "tickers": n.tickers or [],
        }
        for n in items
    ]


@router.post("/refresh")
async def refresh_news(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Manual trigger so users can pull-to-refresh from the UI."""
    new_count = await news_service.ingest_news(session)
    return {"new_items": new_count}
