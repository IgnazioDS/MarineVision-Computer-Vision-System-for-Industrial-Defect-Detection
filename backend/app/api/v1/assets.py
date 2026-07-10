"""Assets API endpoints (section 10)."""

import logging

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.envelope import ok
from app.core.errors import NotFoundError
from app.core.ratelimit import get_limiter
from app.repositories import AssetRepository
from app.schemas import AssetCreate, AssetOut, AssetUpdate
from app.services import StorageService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assets", tags=["assets"])
limiter = get_limiter()


@router.get("")
@limiter.limit("120/minute")
def list_assets(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    asset_type: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    x_ratelimit_limit: str | None = Header(None),
):
    """List assets with pagination and optional filters.

    Args:
        page: Page number (1-indexed).
        page_size: Items per page (max 100).
        asset_type: Optional asset type filter.
        search: Optional name search (ilike).
        db: Database session.

    Returns:
        Envelope with list[AssetOut] and meta {total, page, page_size}.
    """
    repo = AssetRepository(db)
    items, total = repo.list(
        page=page, page_size=page_size, asset_type=asset_type, search=search
    )

    data = [AssetOut.model_validate(item) for item in items]
    meta = {"total": total, "page": page, "page_size": page_size}

    return ok(data=data, meta=meta)


@router.post("")
@limiter.limit("30/minute")
def create_asset(request: Request, asset_create: AssetCreate, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Create a new asset.

    Args:
        asset_create: Asset creation request.
        db: Database session.

    Returns:
        Envelope with created AssetOut (201).

    Raises:
        DuplicateExternalIdError (409): If external_id already exists.
    """
    repo = AssetRepository(db)
    asset = repo.create(asset_create)
    db.commit()

    return ok(data=AssetOut.model_validate(asset), status_code=201)


@router.get("/{asset_id}")
@limiter.limit("120/minute")
def get_asset(request: Request, asset_id: str, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Get asset by ID.

    Args:
        asset_id: Asset UUID.
        db: Database session.

    Returns:
        Envelope with AssetOut or 404.

    Raises:
        NotFoundError (404): If asset not found.
    """
    repo = AssetRepository(db)
    asset = repo.get(asset_id)

    if not asset:
        raise NotFoundError(f"Asset {asset_id} not found")

    return ok(data=AssetOut.model_validate(asset))


@router.patch("/{asset_id}")
@limiter.limit("30/minute")
def update_asset(
    request: Request, asset_id: str, asset_update: AssetUpdate, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)
):
    """Update asset.

    Args:
        asset_id: Asset UUID.
        asset_update: Asset update request (at least one field).
        db: Database session.

    Returns:
        Envelope with updated AssetOut or 404.

    Raises:
        NotFoundError (404): If asset not found.
    """
    repo = AssetRepository(db)
    asset = repo.get(asset_id)

    if not asset:
        raise NotFoundError(f"Asset {asset_id} not found")

    asset = repo.update(asset, asset_update)
    db.commit()

    return ok(data=AssetOut.model_validate(asset))


@router.delete("/{asset_id}")
@limiter.limit("30/minute")
def delete_asset(request: Request, asset_id: str, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Delete asset (cascades to inspections, media, detections, reports).

    Args:
        asset_id: Asset UUID.
        db: Database session.

    Returns:
        Envelope with {deleted: true} or 404.

    Raises:
        NotFoundError (404): If asset not found.
    """
    from app.core.config import get_settings

    repo = AssetRepository(db)
    asset = repo.get(asset_id)

    if not asset:
        raise NotFoundError(f"Asset {asset_id} not found")

    # Get settings and delete associated files
    settings = get_settings()
    storage = StorageService(settings.data_dir)

    # Delete all files associated with this asset's inspections
    from app.repositories import InspectionRepository

    insp_repo = InspectionRepository(db)
    inspections, _ = insp_repo.list(
        page=1, page_size=10000, asset_id=asset_id
    )

    for inspection in inspections:
        # Delete uploads and derived files
        try:
            storage.delete_tree(f"uploads/{inspection.id}")
            storage.delete_tree(f"derived/{inspection.id}")
        except Exception as e:
            logger.warning(f"Failed to delete files for inspection {inspection.id}: {e}")

    # Delete asset (cascades inspections via FK cascade)
    repo.delete(asset)
    db.commit()

    return ok(data={"deleted": True})
