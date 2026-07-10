"""Inspections API endpoints (section 10)."""

import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Header, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.envelope import ok
from app.core.errors import NotFoundError
from app.core.ratelimit import get_limiter
from app.repositories import DetectionRepository, InspectionRepository
from app.schemas import DetectionOut, InspectionDetailOut, InspectionOut
from app.services import InspectionService, StorageService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/inspections", tags=["inspections"])
limiter = get_limiter()


@router.post("")
@limiter.limit("30/minute")
def create_inspection(
    request: Request,
    file: UploadFile = File(...),
    asset_id: str = Form(...),
    title: str | None = Form(None),
    notes: str = Form(""),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
):
    """Create inspection via multipart upload.

    Args:
        file: Required image or video file.
        asset_id: Required asset ID.
        title: Optional inspection title (defaults to filename).
        notes: Optional notes.
        background_tasks: FastAPI BackgroundTasks for async processing.
        db: Database session.

    Returns:
        Envelope with created InspectionOut (201).

    Raises:
        NotFoundError (404): If asset not found.
        InvalidUploadError (400/413): On extension or size validation.
    """
    from app.repositories import AssetRepository

    settings = get_settings()

    # Verify asset exists
    asset_repo = AssetRepository(db)
    asset = asset_repo.get(asset_id)
    if not asset:
        raise NotFoundError(f"Asset {asset_id} not found")

    # Read file bytes
    file_bytes = file.file.read()
    filename = file.filename or "upload"

    # Create inspection (with validation and storage)
    inspection = InspectionService.create_inspection(
        db=db,
        asset_id=asset_id,
        filename=filename,
        file_bytes=file_bytes,
        title=title,
        notes=notes,
        external_ref=None,
    )

    # Schedule background processing
    background_tasks.add_task(
        InspectionService.process_inspection, inspection.id
    )

    # Return pending inspection
    return ok(
        data=InspectionOut.model_validate(inspection),
        status_code=201,
    )


@router.get("")
@limiter.limit("120/minute")
def list_inspections(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    asset_id: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
):
    """List inspections with pagination and optional filters.

    Args:
        page: Page number (1-indexed).
        page_size: Items per page (max 100).
        asset_id: Optional asset ID filter.
        status: Optional status filter.
        severity: Optional severity filter (filters by summary max_severity).
        date_from: Optional start date (ISO format).
        date_to: Optional end date (ISO format).
        db: Database session.

    Returns:
        Envelope with list[InspectionOut] and meta.
    """
    # Parse dates
    date_from_dt = None
    date_to_dt = None
    if date_from:
        try:
            date_from_dt = datetime.fromisoformat(date_from.replace("Z", "+00:00"))
        except ValueError:
            pass

    if date_to:
        try:
            date_to_dt = datetime.fromisoformat(date_to.replace("Z", "+00:00"))
        except ValueError:
            pass

    repo = InspectionRepository(db)
    items, total = repo.list(
        page=page,
        page_size=page_size,
        asset_id=asset_id,
        status=status,
        severity=severity,
        date_from=date_from_dt,
        date_to=date_to_dt,
    )

    # Load asset for each inspection
    from app.repositories import AssetRepository

    asset_repo = AssetRepository(db)
    data = []
    for item in items:
        asset = asset_repo.get(item.asset_id)
        out = InspectionOut.model_validate(item)
        out.asset = asset  # type: ignore
        data.append(out)

    meta = {"total": total, "page": page, "page_size": page_size}
    return ok(data=data, meta=meta)


@router.get("/{inspection_id}")
@limiter.limit("120/minute")
def get_inspection(request: Request, inspection_id: str, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Get inspection detail with detections and media.

    Args:
        inspection_id: Inspection UUID.
        db: Database session.

    Returns:
        Envelope with InspectionDetailOut or 404.

    Raises:
        NotFoundError (404): If inspection not found.
    """
    repo = InspectionRepository(db)
    inspection = repo.get(inspection_id)

    if not inspection:
        raise NotFoundError(f"Inspection {inspection_id} not found")

    # Load related data
    from app.repositories import AssetRepository, MediaRepository

    asset_repo = AssetRepository(db)
    asset = asset_repo.get(inspection.asset_id)

    media_repo = MediaRepository(db)
    media_list = media_repo.list_for_inspection(inspection_id)

    detection_repo = DetectionRepository(db)
    detections = detection_repo.list_for_inspection(inspection_id)

    # Build output
    out = InspectionDetailOut.model_validate(inspection)
    out.asset = asset  # type: ignore
    out.media = [MediaOut.model_validate(m) for m in media_list]  # type: ignore
    out.detections = [DetectionOut.model_validate(d) for d in detections]  # type: ignore

    return ok(data=out)


@router.delete("/{inspection_id}")
@limiter.limit("30/minute")
def delete_inspection(request: Request, inspection_id: str, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Delete inspection and associated files.

    Args:
        inspection_id: Inspection UUID.
        db: Database session.

    Returns:
        Envelope with {deleted: true} or 404.

    Raises:
        NotFoundError (404): If inspection not found.
    """
    settings = get_settings()
    storage = StorageService(settings.data_dir)

    repo = InspectionRepository(db)
    inspection = repo.get(inspection_id)

    if not inspection:
        raise NotFoundError(f"Inspection {inspection_id} not found")

    # Delete associated files
    try:
        storage.delete_tree(f"uploads/{inspection_id}")
        storage.delete_tree(f"derived/{inspection_id}")
    except Exception as e:
        logger.warning(f"Failed to delete files for inspection {inspection_id}: {e}")

    # Delete inspection (cascades media, detections, reports)
    repo.delete(inspection)
    db.commit()

    return ok(data={"deleted": True})


@router.get("/{inspection_id}/detections")
@limiter.limit("120/minute")
def list_detections(
    request: Request,
    inspection_id: str,
    severity: str | None = None,
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
):
    """List detections for an inspection.

    Args:
        inspection_id: Inspection UUID.
        severity: Optional severity filter.
        db: Database session.

    Returns:
        Envelope with list[DetectionOut] or 404.

    Raises:
        NotFoundError (404): If inspection not found.
    """
    # Verify inspection exists
    repo = InspectionRepository(db)
    inspection = repo.get(inspection_id)
    if not inspection:
        raise NotFoundError(f"Inspection {inspection_id} not found")

    # List detections
    detection_repo = DetectionRepository(db)
    detections = detection_repo.list_for_inspection(inspection_id, severity=severity)

    data = [DetectionOut.model_validate(d) for d in detections]
    return ok(data=data)


# Import MediaOut schema
from app.schemas import MediaOut  # noqa: E402, F401
