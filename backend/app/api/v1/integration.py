"""Integration API endpoints (section 10, 11)."""

import logging

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.core.envelope import ok, fail
from app.core.errors import ConflictError, InvalidUploadError, MarineVisionError
from app.core.ratelimit import get_limiter
from app.schemas import IntegrationInspectionIn, IntegrationInspectionOut
from app.services.integration_service import IntegrationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integration", tags=["integration"])
limiter = get_limiter()


@router.post("/inspections", status_code=202)
@limiter.limit("30/minute")
async def create_integration_inspection(
    request: Request,
    body: IntegrationInspectionIn,
    api_key: str = Depends(require_api_key),
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
) -> dict:
    """Create an inspection from an external integration submission.

    Returns 202 Accepted, as processing happens asynchronously.

    Args:
        body: Integration inspection request.
        api_key: Required X-API-Key header (validated by dependency).
        db: Database session.

    Returns:
        IntegrationInspectionOut on success.

    Raises:
        400: Validation error (invalid image source, URL not allowed, SSRF rejection, size exceeded).
        401: Invalid API key.
        409: Duplicate external_ref.
        503: API key not configured.
    """
    try:
        service = IntegrationService(db)
        result = service.create_inspection_from_integration(body)
        return ok(result, status_code=202)
    except ConflictError as e:
        return fail(str(e), status_code=409)
    except InvalidUploadError as e:
        return fail(str(e), status_code=400)
    except MarineVisionError as e:
        logger.error(f"Integration error: {e}")
        return fail(str(e), status_code=400)
    except Exception as e:
        logger.error(f"Failed to create integration inspection: {e}")
        return fail("Internal server error", status_code=500)


@router.get("/inspections/{external_ref}")
@limiter.limit("60/minute")
async def get_integration_inspection(
    request: Request,
    external_ref: str,
    api_key: str = Depends(require_api_key),
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
) -> dict:
    """Get inspection status by external reference.

    Args:
        external_ref: External reference ID.
        api_key: Required X-API-Key header.
        db: Database session.

    Returns:
        IntegrationInspectionOut.

    Raises:
        401: Invalid API key.
        404: Inspection not found.
        503: API key not configured.
    """
    try:
        service = IntegrationService(db)
        result = service.get_inspection_by_external_ref(external_ref)
        return ok(result)
    except MarineVisionError as e:
        return fail(str(e), status_code=404)
    except Exception as e:
        logger.error(f"Failed to get integration inspection: {e}")
        return fail("Internal server error", status_code=500)
