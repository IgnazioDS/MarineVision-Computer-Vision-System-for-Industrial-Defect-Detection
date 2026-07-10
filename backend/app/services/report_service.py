"""Report generation service (section 11)."""

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError
from app.models.enums import InspectionStatus, ReportFormat
from app.repositories import ReportRepository, InspectionRepository
from app.services.report_renderers.html_renderer import HtmlRenderer
from app.services.report_renderers.json_renderer import JsonRenderer
from app.services.report_renderers.pdf_renderer import PdfRenderer
from app.services.storage_service import StorageService

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import Report

logger = logging.getLogger(__name__)


class ReportService:
    """Service for generating inspection reports in multiple formats."""

    RENDERERS = {
        ReportFormat.HTML.value: HtmlRenderer(),
        ReportFormat.PDF.value: PdfRenderer(),
        ReportFormat.JSON.value: JsonRenderer(),
    }

    def __init__(self, db: "Session") -> None:
        """Initialize report service.

        Args:
            db: Database session.
        """
        self.db = db
        self.settings = get_settings()
        self.storage = StorageService(self.settings.data_dir)

    def generate_report(self, inspection_id: str, format: str) -> "Report":
        """Generate a report for a completed inspection.

        Args:
            inspection_id: Inspection ID.
            format: Report format (html, pdf, json).

        Returns:
            Generated Report model instance.

        Raises:
            NotFoundError: If inspection not found.
            ConflictError: If inspection is not completed.
            ValueError: If format is invalid.
        """
        # Validate inspection exists and is completed
        inspection_repo = InspectionRepository(self.db)
        inspection = inspection_repo.get(inspection_id)
        if not inspection:
            raise NotFoundError(f"Inspection {inspection_id} not found")

        if inspection.status != InspectionStatus.COMPLETED.value:
            raise ConflictError(
                f"Cannot generate report for inspection in status '{inspection.status}' (must be 'completed')"
            )

        # Validate format
        if format not in self.RENDERERS:
            raise ValueError(f"Invalid report format: {format}")

        # Render report
        renderer = self.RENDERERS[format]
        try:
            report_bytes = renderer.render(inspection, self.db, self.storage.data_dir)
        except Exception as e:
            logger.error(f"Failed to render {format} report for inspection {inspection_id}: {e}")
            raise RuntimeError(f"Failed to generate {format} report: {e}") from e

        # Determine file extension
        ext = "html" if format == "html" else "pdf" if format == "pdf" else "json"

        # Save report to storage
        report_repo = ReportRepository(self.db)
        from uuid import uuid4
        report_id = str(uuid4())
        rel_path = f"reports/{report_id}.{ext}"

        try:
            self.storage.save_bytes(rel_path, report_bytes)
            report = report_repo.create(inspection_id, format, rel_path)
            self.db.commit()
            logger.info(f"Generated {format} report {report_id} for inspection {inspection_id}")
            return report
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to save report for inspection {inspection_id}: {e}")
            raise RuntimeError(f"Failed to save report: {e}") from e
