"""HTML report renderer."""

import base64
import logging
from pathlib import Path
from typing import TYPE_CHECKING

import cv2
from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from . import ReportRenderer

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import Inspection

logger = logging.getLogger(__name__)


class HtmlRenderer(ReportRenderer):
    """HTML report renderer with embedded base64 images and severity coloring."""

    format_name = "html"

    def render(
        self, inspection: "Inspection", db: "Session", storage_dir: Path
    ) -> bytes:
        """Render inspection data to self-contained HTML bytes.

        Args:
            inspection: Inspection model instance.
            db: Database session.
            storage_dir: Base directory for file storage.

        Returns:
            HTML bytes (self-contained with inline CSS and base64 images).
        """
        from app.repositories import DetectionRepository, MediaRepository, AssetRepository

        media_repo = MediaRepository(db)
        detection_repo = DetectionRepository(db)
        asset_repo = AssetRepository(db)

        media_list = media_repo.list_for_inspection(inspection.id)
        detections_list = detection_repo.list_for_inspection(inspection.id)
        asset = asset_repo.get(inspection.asset_id) if inspection.asset_id else None

        # Collect annotated images (base64-encoded)
        annotated_images = []
        for media in media_list:
            if media.kind in ("annotated", "frame_annotated"):
                try:
                    abs_path = storage_dir / media.file_path
                    if abs_path.exists():
                        image_data = abs_path.read_bytes()
                        b64_data = base64.b64encode(image_data).decode("utf-8")
                        annotated_images.append({
                            "frame_index": media.frame_index,
                            "data": b64_data,
                            "width": media.width,
                            "height": media.height,
                        })
                except Exception as e:
                    logger.warning(f"Failed to load annotated image {media.file_path}: {e}")

        # Build detection table rows
        detection_rows = []
        for det in detections_list:
            detection_rows.append({
                "class": det.defect_class,
                "severity": det.severity,
                "confidence": f"{det.confidence:.1%}",
                "area": f"{det.area_ratio:.1%}",
            })

        # Prepare template context
        context = {
            "asset": asset,
            "inspection": inspection,
            "summary": inspection.summary or {},
            "detections": detection_rows,
            "annotated_images": annotated_images[:4],  # Limit to 4 images
            "severity_colors": {
                "critical": "#E5484D",
                "high": "#F76B15",
                "medium": "#FFC53D",
                "low": "#46A758",
            },
        }

        # Render template
        try:
            template_dir = Path(__file__).parent.parent.parent / "templates"
            env = Environment(loader=FileSystemLoader(str(template_dir)))
            template = env.get_template("report.html.j2")
            html_content = template.render(context)
            return html_content.encode("utf-8")
        except TemplateNotFound as e:
            logger.error(f"Template not found: {e}")
            raise RuntimeError(f"Report template not found: {e}") from e
        except Exception as e:
            logger.error(f"Failed to render HTML template: {e}")
            raise RuntimeError(f"Failed to render HTML report: {e}") from e
