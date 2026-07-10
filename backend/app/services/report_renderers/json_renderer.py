"""JSON report renderer."""

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from fastapi.encoders import jsonable_encoder

from . import ReportRenderer

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import Inspection

logger = logging.getLogger(__name__)


class JsonRenderer(ReportRenderer):
    """JSON report renderer - full inspection dump."""

    format_name = "json"

    def render(
        self, inspection: "Inspection", db: "Session", storage_dir: Path
    ) -> bytes:
        """Render inspection data to JSON bytes.

        Args:
            inspection: Inspection model instance.
            db: Database session.
            storage_dir: Base directory (unused for JSON).

        Returns:
            JSON bytes.
        """
        from app.repositories import DetectionRepository, MediaRepository, AssetRepository
        from app.schemas import DetectionOut, MediaOut, AssetOut

        # Load related data
        media_repo = MediaRepository(db)
        detection_repo = DetectionRepository(db)
        asset_repo = AssetRepository(db)

        media_list = media_repo.list_for_inspection(inspection.id)
        detections_list = detection_repo.list_for_inspection(inspection.id)
        asset = asset_repo.get(inspection.asset_id) if inspection.asset_id else None

        # Convert to schemas for JSON serialization
        media_out = [
            MediaOut.model_validate(m) for m in media_list
        ]
        detections_out = [
            DetectionOut.model_validate(d) for d in detections_list
        ]
        asset_out = AssetOut.model_validate(asset) if asset else None

        report_data = {
            "inspection": {
                "id": inspection.id,
                "asset_id": inspection.asset_id,
                "asset": asset_out.model_dump() if asset_out else None,
                "title": inspection.title,
                "notes": inspection.notes,
                "status": inspection.status,
                "source_type": inspection.source_type,
                "detector_backend": inspection.detector_backend,
                "external_ref": inspection.external_ref,
                "error_message": inspection.error_message,
                "summary": inspection.summary,
                "created_at": inspection.created_at.isoformat(),
                "started_at": inspection.started_at.isoformat() if inspection.started_at else None,
                "completed_at": inspection.completed_at.isoformat() if inspection.completed_at else None,
            },
            "media": [m.model_dump() for m in media_out],
            "detections": [d.model_dump() for d in detections_out],
        }

        # jsonable_encoder normalizes any residual datetime/UUID/Decimal values
        # (e.g. inside the summary JSON blob) into JSON-serializable primitives.
        return json.dumps(jsonable_encoder(report_data), indent=2).encode("utf-8")
