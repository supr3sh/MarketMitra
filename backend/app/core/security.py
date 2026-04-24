"""Encryption and crypto helpers.

JWT and password hashing are delegated to fastapi-users; this module only
exposes Fernet wrappers used for encrypting secrets at rest in the database
(broker tokens, telegram bot tokens, user-supplied LLM API keys).
"""
from __future__ import annotations

import base64
import logging
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_fernet() -> Fernet:
    key = settings.app_fernet_key
    if not key:
        # Dev fallback so the app boots without a key. Production deployments
        # MUST set APP_FERNET_KEY (see .env.example).
        logger.warning(
            "APP_FERNET_KEY not set - using ephemeral dev key. Encrypted "
            "secrets will not survive restarts.",
        )
        key = base64.urlsafe_b64encode(b"marketmitra-dev-key-32bytes!!").decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


_fernet: Optional[Fernet] = None


def fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = _get_fernet()
    return _fernet


def encrypt(plaintext: str) -> bytes:
    return fernet().encrypt(plaintext.encode("utf-8"))


def decrypt(token: bytes) -> str:
    try:
        return fernet().decrypt(token).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Encrypted blob could not be decrypted") from exc


def generate_fernet_key() -> str:
    """Convenience helper used by the README setup instructions."""
    return Fernet.generate_key().decode()
