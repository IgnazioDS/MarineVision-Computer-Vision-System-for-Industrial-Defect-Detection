"""Inspection repository (section 8)."""

from datetime import datetime

from sqlalchemy import and_, desc, select
from sqlalchemy.orm import Session

from app.models import Inspection
from app.models.enums import SEVERITY_ORDER


class InspectionRepository:
    """Inspection data access repository."""

    def __init__(self, db: Session) -> None:
        """Initialize with database session."""
        self.db = db

    def create(
        self,
        asset_id: str,
        title: str,
        notes: str,
        source_type: str,
        external_ref: str | None = None,
        callback_url: str | None = None,
    ) -> Inspection:
        """Create a new inspection with status=pending."""
        inspection = Inspection(
            asset_id=asset_id,
            title=title,
            notes=notes,
            status="pending",
            source_type=source_type,
            external_ref=external_ref,
            callback_url=callback_url,
        )
        self.db.add(inspection)
        self.db.flush()
        return inspection

    def get(self, inspection_id: str) -> Inspection | None:
        """Get inspection by ID."""
        return self.db.scalar(select(Inspection).where(Inspection.id == inspection_id))

    def get_by_external_ref(self, external_ref: str) -> Inspection | None:
        """Get inspection by external_ref."""
        return self.db.scalar(
            select(Inspection).where(Inspection.external_ref == external_ref)
        )

    def list(
        self,
        page: int,
        page_size: int,
        asset_id: str | None = None,
        status: str | None = None,
        severity: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[list[Inspection], int]:
        """List inspections with pagination and optional filters. Order by created_at desc."""
        query = select(Inspection)

        if asset_id:
            query = query.where(Inspection.asset_id == asset_id)

        if status:
            query = query.where(Inspection.status == status)

        if severity:
            # Filter by summary max_severity using JSON operators
            query = query.where(
                Inspection.summary["max_severity"].astext == severity
            )

        if date_from:
            query = query.where(Inspection.created_at >= date_from)

        if date_to:
            query = query.where(Inspection.created_at <= date_to)

        # Order by created_at desc
        query = query.order_by(desc(Inspection.created_at))

        # Count total
        items = self.db.scalars(query).all()
        total = len(items)

        # Apply pagination
        items = self.db.scalars(
            query.offset((page - 1) * page_size).limit(page_size)
        ).all()

        return list(items), total

    def mark_processing(self, inspection: Inspection, backend: str) -> Inspection:
        """Mark inspection as processing."""
        from datetime import timezone as tz
        inspection.status = "processing"
        inspection.detector_backend = backend
        inspection.started_at = datetime.now(tz.utc)
        self.db.flush()
        return inspection

    def mark_completed(self, inspection: Inspection, summary: dict) -> Inspection:
        """Mark inspection as completed with summary."""
        from datetime import timezone as tz
        inspection.status = "completed"
        inspection.summary = summary
        inspection.completed_at = datetime.now(tz.utc)
        self.db.flush()
        return inspection

    def mark_failed(self, inspection: Inspection, error_message: str) -> Inspection:
        """Mark inspection as failed with error message."""
        from datetime import timezone as tz
        inspection.status = "failed"
        inspection.error_message = error_message
        inspection.completed_at = datetime.now(tz.utc)
        self.db.flush()
        return inspection

    def delete(self, inspection: Inspection) -> None:
        """Delete inspection (cascades to media, detections, reports)."""
        self.db.delete(inspection)
        self.db.flush()
