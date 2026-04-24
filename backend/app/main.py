"""FastAPI application factory."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.api import (
    alerts,
    brokers,
    gdpr,
    ipos,
    me,
    news,
    notifications,
    portfolio,
    stocks,
    telegram,
)
from app.auth.google_oauth import google_router
from app.auth.routes import auth_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.rate_limit import limiter
from app.core.scheduler import shutdown_scheduler, start_scheduler
from app.jobs import register_jobs

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting MarketMitra backend...")
    register_jobs()
    start_scheduler()
    yield
    logger.info("Shutting down MarketMitra backend...")
    shutdown_scheduler()


def create_app() -> FastAPI:
    app = FastAPI(
        title="MarketMitra API",
        version="0.1.0",
        description="Indian stock portfolio analysis, news, alerts.",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={"detail": f"Rate limit exceeded: {exc.detail}"},
        )

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.jwt_secret,
        same_site="lax",
        https_only=settings.cookie_secure,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router, prefix="/auth", tags=["auth"])
    app.include_router(google_router, prefix="/auth/google", tags=["auth"])

    app.include_router(me.router, prefix="/api/me", tags=["me"])
    app.include_router(portfolio.router, prefix="/api/portfolio", tags=["portfolio"])
    app.include_router(stocks.router, prefix="/api/stocks", tags=["stocks"])
    app.include_router(news.router, prefix="/api/news", tags=["news"])
    app.include_router(ipos.router, prefix="/api/ipos", tags=["ipos"])
    app.include_router(alerts.router, prefix="/api/alerts", tags=["alerts"])
    app.include_router(brokers.router, prefix="/api/brokers", tags=["brokers"])
    app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
    app.include_router(telegram.router, prefix="/api/telegram", tags=["telegram"])
    app.include_router(gdpr.router, prefix="/api/gdpr", tags=["gdpr"])

    @app.get("/health", tags=["meta"])
    async def health():
        return {
            "status": "ok",
            "version": app.version,
            "llm_provider": settings.llm_provider,
        }

    @app.get("/", tags=["meta"])
    async def root():
        return {
            "service": "MarketMitra API",
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
