"""Auth router that bundles fastapi-users routers.

Per-route rate limiting on /login and /register is enforced via the
SlowAPIMiddleware mounted in main.py (default IP-based buckets).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.auth.schemas import UserCreate, UserRead, UserUpdate
from app.auth.users import (
    auth_backend,
    current_active_user,
    fastapi_users,
)
from app.models.user import User

auth_router = APIRouter()

# /auth/login, /auth/logout (cookie backend)
auth_router.include_router(fastapi_users.get_auth_router(auth_backend))

# /auth/register
auth_router.include_router(fastapi_users.get_register_router(UserRead, UserCreate))

# /auth/request-verify-token, /auth/verify
auth_router.include_router(fastapi_users.get_verify_router(UserRead))

# /auth/forgot-password, /auth/reset-password
auth_router.include_router(fastapi_users.get_reset_password_router())

# /auth/users/me, /auth/users/{id}
auth_router.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/users",
)


@auth_router.get("/me", response_model=UserRead, tags=["auth"])
async def whoami(user: User = Depends(current_active_user)):
    return user
