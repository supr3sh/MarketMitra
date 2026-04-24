"""SMTP-backed email sender for verification + reset emails.

Uses fastapi-mail for async SMTP; falls back to a logging stub when SMTP is
not configured (so local dev never blocks on email).
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import settings

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "auth" / "email_templates"

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)


def _build_mailer() -> FastMail | None:
    if not (settings.smtp_user and settings.smtp_pass):
        return None
    config = ConnectionConfig(
        MAIL_USERNAME=settings.smtp_user,
        MAIL_PASSWORD=settings.smtp_pass,
        MAIL_FROM=settings.smtp_user,
        MAIL_FROM_NAME=settings.smtp_from,
        MAIL_PORT=settings.smtp_port,
        MAIL_SERVER=settings.smtp_host,
        MAIL_STARTTLS=settings.smtp_tls,
        MAIL_SSL_TLS=settings.smtp_ssl,
        USE_CREDENTIALS=True,
        VALIDATE_CERTS=True,
    )
    return FastMail(config)


_mailer: FastMail | None = _build_mailer()


async def _send(to: str, subject: str, html: str) -> None:
    if _mailer is None:
        logger.warning(
            "SMTP not configured. Would have sent to=%s subject=%s\n--- HTML ---\n%s",
            to,
            subject,
            html,
        )
        return
    message = MessageSchema(
        subject=subject,
        recipients=[to],
        body=html,
        subtype=MessageType.html,
    )
    try:
        await _mailer.send_message(message)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to send email to %s", to)


def _render(template: str, **ctx) -> str:
    return _env.get_template(template).render(**ctx)


async def send_verification(email: str, token: str) -> None:
    link = f"{settings.app_base_url}/auth/verify-email?token={token}"
    html = _render("verification.html", link=link, email=email)
    await _send(email, "Verify your MarketMitra account", html)


async def send_password_reset(email: str, token: str) -> None:
    link = f"{settings.app_base_url}/auth/reset-password?token={token}"
    html = _render("reset.html", link=link, email=email)
    await _send(email, "Reset your MarketMitra password", html)


async def send_test_alert(email: str, message: str) -> None:
    html = _render("alert.html", message=message)
    await _send(email, "MarketMitra: Test alert", html)
