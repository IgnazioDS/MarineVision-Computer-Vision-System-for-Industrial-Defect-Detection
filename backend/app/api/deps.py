"""API dependencies."""

import hmac

from fastapi import Header, HTTPException

from app.core.config import get_settings
# Re-export the SAME object (not a wrapper) so that FastAPI dependency overrides
# keyed on either import path resolve to one canonical dependency. A wrapper here
# would be a distinct function object, silently defeating test overrides.
from app.db.session import get_db  # noqa: F401  (re-exported dependency)


def require_api_key(x_api_key: str | None = Header(None)) -> str:
    """Validate API key from X-API-Key header.

    Args:
        x_api_key: API key from request header.

    Returns:
        The API key if valid.

    Raises:
        HTTPException: 401 if key mismatch, 503 if key not configured.
    """
    settings = get_settings()

    if not settings.api_key:
        raise HTTPException(
            status_code=503,
            detail="API key not configured",
        )

    if not hmac.compare_digest(x_api_key or "", settings.api_key):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key",
        )

    return x_api_key
