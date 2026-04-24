"""Google OAuth router (Sign in with Google)."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status
from httpx_oauth.clients.google import GoogleOAuth2

from app.auth.users import auth_backend, fastapi_users
from app.core.config import settings

logger = logging.getLogger(__name__)


google_router = APIRouter()

if settings.google_client_id and settings.google_client_secret:
    google_oauth_client = GoogleOAuth2(
        settings.google_client_id,
        settings.google_client_secret,
    )

    google_router.include_router(
        fastapi_users.get_oauth_router(
            google_oauth_client,
            auth_backend,
            settings.jwt_secret,
            redirect_url=settings.google_redirect_uri,
            associate_by_email=True,
            is_verified_by_default=True,
        )
    )

    google_router.include_router(
        fastapi_users.get_oauth_associate_router(
            google_oauth_client,
            __import__("app.auth.schemas", fromlist=["UserRead"]).UserRead,
            settings.jwt_secret,
        ),
        prefix="/associate",
    )
else:
    @google_router.get("/login")
    async def google_disabled():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Google OAuth is not configured. Set GOOGLE_CLIENT_ID and "
                "GOOGLE_CLIENT_SECRET in the environment."
            ),
        )
