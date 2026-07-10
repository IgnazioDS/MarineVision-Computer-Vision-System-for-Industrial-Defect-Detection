"""FastAPI application factory and instance."""

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.envelope import fail
from app.core.errors import (
    ConflictError,
    DuplicateExternalIdError,
    InvalidUploadError,
    MarineVisionError,
    NotFoundError,
)
from app.core.logging import configure_logging
from app.core.ratelimit import create_limiter
from app.db.base import Base
from app.db.session import SessionLocal, get_engine

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        Configured FastAPI instance.
    """
    configure_logging()
    settings = get_settings()

    app = FastAPI(title="MarineVision", version="1.0.0")

    limiter = create_limiter(settings.rate_limit)
    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return fail("Rate limit exceeded", status_code=429)

    @app.exception_handler(NotFoundError)
    async def not_found_handler(request: Request, exc: NotFoundError):
        return fail(str(exc), status_code=404)

    @app.exception_handler(DuplicateExternalIdError)
    async def duplicate_external_id_handler(request: Request, exc: DuplicateExternalIdError):
        return fail(str(exc), status_code=409)

    @app.exception_handler(InvalidUploadError)
    async def invalid_upload_handler(request: Request, exc: InvalidUploadError):
        return fail(str(exc), status_code=413)

    @app.exception_handler(ConflictError)
    async def conflict_handler(request: Request, exc: ConflictError):
        return fail(str(exc), status_code=409)

    @app.exception_handler(MarineVisionError)
    async def marine_vision_error_handler(request: Request, exc: MarineVisionError):
        logger.error(f"MarineVisionError: {exc}")
        return fail("Internal server error", status_code=500)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return fail("Validation error", status_code=422)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return fail(exc.detail, status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled exception: {exc}")
        return fail("Internal server error", status_code=500)

    @app.on_event("startup")
    def startup_event() -> None:
        """Initialize application on startup."""
        try:
            data_dir = settings.get_data_dir_path()
            data_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Data directory ready: {data_dir}")
        except Exception as e:
            logger.error(f"Failed to create data directory: {e}")

        if settings.auto_create_tables:
            try:
                import app.models  # noqa: F401
                engine = get_engine()
                Base.metadata.create_all(engine)
                logger.info("Database tables created")
            except Exception as e:
                logger.warning(f"Failed to auto-create tables: {e}")

        if settings.seed_on_startup and settings.auto_create_tables:
            try:
                from app.seed import seed_assets
                db = SessionLocal()
                count = seed_assets(db)
                db.close()
                logger.info(f"Seeded {count} canonical assets")
            except Exception as e:
                logger.warning(f"Failed to seed assets: {e}")

    # Import routers after limiter is created to avoid circular dependency
    from app.api.v1.health import router as health_router
    from app.api.v1.router import router as v1_router

    app.include_router(health_router)
    app.include_router(v1_router, prefix="/api/v1")

    return app


app = create_app()
