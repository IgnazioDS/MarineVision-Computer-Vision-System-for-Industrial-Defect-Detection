"""PDF report renderer using reportlab."""

import io
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
)
from reportlab.lib import colors

from . import ReportRenderer

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import Inspection

logger = logging.getLogger(__name__)


class PdfRenderer(ReportRenderer):
    """PDF report renderer with summary, detections table, and annotated images."""

    format_name = "pdf"

    def render(
        self, inspection: "Inspection", db: "Session", storage_dir: Path
    ) -> bytes:
        """Render inspection data to PDF bytes.

        Args:
            inspection: Inspection model instance.
            db: Database session.
            storage_dir: Base directory for file storage.

        Returns:
            PDF bytes.
        """
        from app.repositories import DetectionRepository, MediaRepository, AssetRepository

        media_repo = MediaRepository(db)
        detection_repo = DetectionRepository(db)
        asset_repo = AssetRepository(db)

        media_list = media_repo.list_for_inspection(inspection.id)
        detections_list = detection_repo.list_for_inspection(inspection.id)
        asset = asset_repo.get(inspection.asset_id) if inspection.asset_id else None

        # Create PDF in memory
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            pdf_buffer,
            pagesize=letter,
            rightMargin=0.5 * inch,
            leftMargin=0.5 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch,
        )

        # Build story (content)
        story = []
        styles = getSampleStyleSheet()

        # Title
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#0B1116"),
            spaceAfter=12,
        )
        story.append(Paragraph(f"Inspection Report: {inspection.title}", title_style))
        story.append(Spacer(1, 0.2 * inch))

        # Summary section
        summary = inspection.summary or {}
        summary_data = [
            ["Metric", "Value"],
            ["Asset", asset.name if asset else "Unknown"],
            ["Status", inspection.status],
            ["Source Type", inspection.source_type],
            ["Backend", inspection.detector_backend],
            ["Total Detections", str(summary.get("total", 0))],
            ["Max Severity", summary.get("max_severity", "N/A")],
            ["Created", inspection.created_at.strftime("%Y-%m-%d %H:%M:%S")],
        ]

        summary_table = Table(summary_data, colWidths=[2 * inch, 3 * inch])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#22B8CF")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("GRID", (0, 0), (-1, -1), 1, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.2 * inch))

        # Detections table
        if detections_list:
            detection_data = [
                ["Class", "Severity", "Confidence", "Area"],
            ]
            for det in detections_list:
                detection_data.append([
                    det.defect_class,
                    det.severity.upper(),
                    f"{det.confidence:.0%}",
                    f"{det.area_ratio:.1%}",
                ])

            detection_table = Table(detection_data, colWidths=[1.5 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch])
            severity_colors = {
                "critical": colors.HexColor("#E5484D"),
                "high": colors.HexColor("#F76B15"),
                "medium": colors.HexColor("#FFC53D"),
                "low": colors.HexColor("#46A758"),
            }

            style_commands = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#22B8CF")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("GRID", (0, 0), (-1, -1), 1, colors.grey),
            ]

            # Color severity column by value
            for idx, row in enumerate(detection_data[1:], 1):
                severity = row[1].lower()
                bg_color = severity_colors.get(severity, colors.white)
                style_commands.append(("BACKGROUND", (1, idx), (1, idx), bg_color))

            detection_table.setStyle(TableStyle(style_commands))
            story.append(Paragraph("Detections", styles["Heading2"]))
            story.append(detection_table)
            story.append(Spacer(1, 0.2 * inch))

        # Add annotated images (up to 4)
        annotated_count = 0
        for media in media_list:
            if annotated_count >= 4:
                break
            if media.kind in ("annotated", "frame_annotated"):
                try:
                    abs_path = storage_dir / media.file_path
                    if abs_path.exists():
                        story.append(PageBreak())
                        frame_label = f"Frame {media.frame_index}" if media.frame_index is not None else "Original (Annotated)"
                        story.append(Paragraph(frame_label, styles["Heading2"]))
                        # Scale image to fit page
                        img = Image(str(abs_path), width=7 * inch, height=5.25 * inch)
                        story.append(img)
                        annotated_count += 1
                except Exception as e:
                    logger.warning(f"Failed to add image {media.file_path} to PDF: {e}")

        # Build PDF
        try:
            doc.build(story)
            return pdf_buffer.getvalue()
        except Exception as e:
            logger.error(f"Failed to build PDF: {e}")
            raise RuntimeError(f"Failed to generate PDF: {e}") from e
