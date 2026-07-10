"""Media file serving endpoints (section 10)."""

import logging

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.core.ratelimit import get_limiter
from app.repositories import MediaRepository
from app.services.storage_service import StorageService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/media", tags=["media"])
limiter = get_limiter()


@router.get("/{media_id}/file")
@limiter.limit("300/minute")
def get_media_file(request: Request, media_id: str, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Serve media file by ID.

    Args:
        media_id: Media UUID.
        db: Database session.

    Returns:
        FileResponse with image file or 404.

    Raises:
        NotFoundError (404): If media not found or file missing.
    """
    repo = MediaRepository(db)
    media = repo.get(media_id)

    if not media:
        raise NotFoundError(f"Media {media_id} not found")

    # Resolve file path with path traversal protection
    settings = get_settings()
    storage = StorageService(settings.data_dir)
    file_path = storage.absolute(media.file_path)

    if not file_path.exists():
        logger.error(f"Media file not found on disk: {file_path}")
        raise NotFoundError(f"Media file not found")

    # Determine content type based on file extension
    suffix = file_path.suffix.lower()
    content_type_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".bmp": "image/bmp",
        ".webp": "image/webp",
    }
    content_type = content_type_map.get(suffix, "application/octet-stream")

    return FileResponse(
        path=file_path,
        media_type=content_type,
        filename=file_path.name,
    )
