"""Helper to build a placeholder router that returns 'not implemented' errors.

Each domain router (portfolio/stocks/news/...) starts as a stub and is
fleshed out in its dedicated todo. Keeping the import surface stable means
main.py never breaks while we iterate.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status


def make_stub_router(name: str) -> APIRouter:
    router = APIRouter()

    @router.get("/_stub", include_in_schema=False)
    async def _stub():
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"{name} router not implemented yet.",
        )

    return router
