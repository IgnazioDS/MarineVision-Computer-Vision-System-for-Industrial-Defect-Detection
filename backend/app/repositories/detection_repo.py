"""Detection repository (section 8)."""

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Detection

if TYPE_CHECKING:
    from app.vision.types import ProcessedDetection


class DetectionRepository:
    """Detection data access repository."""

    def __init__(self, db: Session) -> None:
        """Initialize with database session."""
        self.db = db

    def bulk_create(
        self,
        inspection_id: str,
        media_id: str,
        processed: Sequence["ProcessedDetection"],
    ) -> list[Detection]:
        """Bulk create detections from ProcessedDetection objects."""
        detections: list[Detection] = []
        for proc in processed:
            detection = Detection(
                inspection_id=inspection_id,
                media_id=media_id,
                defect_class=proc.defect_class,
                confidence=proc.confidence,
                severity=proc.severity,
                bbox_x=proc.bbox[0],
                bbox_y=proc.bbox[1],
                bbox_w=proc.bbox[2],
                bbox_h=proc.bbox[3],
                area_ratio=proc.area_ratio,
                details=dict(proc.details),
            )
            self.db.add(detection)
            detections.append(detection)
        self.db.flush()
        return detections

    def list_for_inspection(
        self, inspection_id: str, severity: str | None = None
    ) -> list[Detection]:
        """List detections for an inspection, optionally filtered by severity."""
        query = select(Detection).where(Detection.inspection_id == inspection_id)
        if severity:
            query = query.where(Detection.severity == severity)
        return self.db.scalars(query).all()
