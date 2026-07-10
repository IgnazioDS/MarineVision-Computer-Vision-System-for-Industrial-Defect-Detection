"""Report API endpoints (section 10)."""

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Header, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.envelope import ok, fail
from app.core.errors import ConflictError, NotFoundError
from app.core.ratelimit import get_limiter
from app.models.enums import ReportFormat
from app.repositories import ReportRepository
from app.schemas import ReportCreate, ReportOut
from app.services.report_service import ReportService
from starlette.responses import FileResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["reports"])
# Report creation is a nested resource on an inspection (§10:
# POST /api/v1/inspections/{id}/reports), so it lives on an inspections-prefixed
# router while listing/downloading stay under /reports.
create_router = APIRouter(prefix="/inspections", tags=["reports"])
limiter = get_limiter()


@create_router.post("/{inspection_id}/reports", status_code=201)
@limiter.limit("10/minute")
async def create_report(
    request: Request,
    inspection_id: str,
    body: ReportCreate,
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
) -> dict:
    """Generate a report for a completed inspection.

    Args:
        inspection_id: Inspection ID.
        body: Report creation request.
        db: Database session.

    Returns:
        ReportOut on success.

    Raises:
        404: Inspection not found.
        409: Inspection is not completed.
        422: Invalid report format.
    """
    try:
        service = ReportService(db)
        report = service.generate_report(inspection_id, body.format)
        return ok(ReportOut.model_validate(report), status_code=201)
    except NotFoundError as e:
        return fail(str(e), status_code=404)
    except ConflictError as e:
        return fail(str(e), status_code=409)
    except ValueError as e:
        return fail(str(e), status_code=422)
    except Exception as e:
        logger.error(f"Failed to create report: {e}")
        return fail("Failed to generate report", status_code=500)


@router.get("/", status_code=200)
@limiter.limit("60/minute")
async def list_reports(
    request: Request,
    page: int = 1,
    page_size: int = 20,
    inspection_id: str | None = None,
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
) -> dict:
    """List reports with pagination.

    Args:
        page: Page number (1-indexed).
        page_size: Items per page (max 100).
        inspection_id: Filter by inspection ID (optional).
        db: Database session.

    Returns:
        List of ReportOut with metadata.
    """
    try:
        page_size = min(page_size, 100)
        repo = ReportRepository(db)
        items, total = repo.list(page, page_size, inspection_id)
        reports = [ReportOut.model_validate(r) for r in items]
        meta = {"total": total, "page": page, "page_size": page_size}
        return ok(reports, meta=meta)
    except Exception as e:
        logger.error(f"Failed to list reports: {e}")
        return fail("Failed to list reports", status_code=500)


@router.get("/{report_id}/file", response_model=None)
@limiter.limit("120/minute")
async def get_report_file(
    request: Request,
    report_id: str,
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
) -> FileResponse | dict:
    """Download a report file.

    Args:
        report_id: Report ID.
        db: Database session.

    Returns:
        FileResponse with report content or error envelope.
    """
    try:
        settings = get_settings()
        repo = ReportRepository(db)
        report = repo.get(report_id)

        if not report:
            return fail("Report not found", status_code=404)

        file_path = Path(settings.data_dir) / report.file_path
        if not file_path.exists():
            logger.error(f"Report file not found at {file_path}")
            return fail("Report file not found", status_code=404)

        # Determine media type
        media_type = "application/json"
        if report.format == "html":
            media_type = "text/html; charset=utf-8"
        elif report.format == "pdf":
            media_type = "application/pdf"

        return FileResponse(
            path=file_path,
            media_type=media_type,
            filename=f"report-{report_id}.{report.format}",
        )
    except Exception as e:
        logger.error(f"Failed to serve report file: {e}")
        return fail("Failed to retrieve report file", status_code=500)
