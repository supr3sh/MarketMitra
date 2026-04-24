"""Current user profile/info endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.auth.deps import current_active_user
from app.auth.schemas import UserRead
from app.models.user import User

router = APIRouter()


@router.get("", response_model=UserRead)
async def me(user: User = Depends(current_active_user)):
    return user
