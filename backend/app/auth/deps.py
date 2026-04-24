"""Convenience re-exports of the FastAPI auth dependencies."""
from app.auth.users import (
    current_active_user,
    current_active_verified_user,
    current_optional_user,
)

__all__ = [
    "current_active_user",
    "current_active_verified_user",
    "current_optional_user",
]
