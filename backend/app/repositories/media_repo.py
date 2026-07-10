"""Media repository (section 8)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Media


class MediaRepository:
    """Media data access repository."""

    def __init__(self, db: Session) -> None:
        """Initialize with database session."""
        self.db = db

    def create(
        self,
        inspection_id: str,
        kind: str,
        file_path: str,
        width: int,
        height: int,
        frame_index: int | None = None,
    ) -> Media:
        """Create a new media record."""
        media = Media(
            inspection_id=inspection_id,
            kind=kind,
            file_path=file_path,
            width=width,
            height=height,
            frame_index=frame_index,
        )
        self.db.add(media)
        self.db.flush()
        return media

    def get(self, media_id: str) -> Media | None:
        """Get media by ID."""
        return self.db.scalar(select(Media).where(Media.id == media_id))

    def list_for_inspection(self, inspection_id: str) -> list[Media]:
        """List all media for an inspection."""
        return self.db.scalars(
            select(Media).where(Media.inspection_id == inspection_id)
        ).all()
