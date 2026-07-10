"""Inspection service for processing and management (section 11)."""

import logging
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import InvalidUploadError, MarineVisionError
from app.db.session import SessionLocal
from app.models import Inspection
from app.repositories import (
    DetectionRepository,
    InspectionRepository,
    MediaRepository,
)
from app.services.storage_service import StorageService
from app.vision.types import EngineResult, FrameOutput, VisionConfig

logger = logging.getLogger(__name__)

# Allowed file extensions per section 10
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}
ALLOWED_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS


class InspectionService:
    """Service for inspection creation and processing."""

    def __init__(self, storage_service: StorageService) -> None:
        """Initialize inspection service.

        Args:
            storage_service: StorageService instance for file management.
        """
        self.storage = storage_service

    @staticmethod
    def create_inspection(
        db: Session,
        asset_id: str,
        filename: str,
        file_bytes: bytes,
        title: str | None = None,
        notes: str = "",
        external_ref: str | None = None,
    ) -> Inspection:
        """Create inspection with file validation and storage.

        Args:
            db: Database session.
            asset_id: Asset ID for inspection.
            filename: Original filename (used for validation).
            file_bytes: File contents.
            title: Inspection title (defaults to filename).
            notes: Optional inspection notes.
            external_ref: Optional external reference ID.

        Returns:
            Created Inspection row (status=pending).

        Raises:
            InvalidUploadError: On extension/size validation failure.
            MarineVisionError: On storage failure.
        """
        settings = get_settings()
        storage = StorageService(settings.data_dir)

        # Validate extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise InvalidUploadError(
                f"File type '{file_ext}' not supported. "
                f"Allowed: {sorted(ALLOWED_EXTENSIONS)}"
            )

        # Validate size
        file_size_mb = len(file_bytes) / (1024 * 1024)
        if file_size_mb > settings.max_upload_mb:
            raise InvalidUploadError(
                f"File size {file_size_mb:.1f}MB exceeds limit {settings.max_upload_mb}MB"
            )

        # Determine source type
        source_type = (
            "video" if file_ext in ALLOWED_VIDEO_EXTENSIONS else "image"
        )

        # Create inspection in pending state
        inspection_repo = InspectionRepository(db)
        inspection = inspection_repo.create(
            asset_id=asset_id,
            title=title or filename,
            notes=notes,
            source_type=source_type,
            external_ref=external_ref,
        )

        # Store original file
        rel_path = f"uploads/{inspection.id}/original{file_ext}"
        try:
            storage.save_bytes(rel_path, file_bytes)
        except MarineVisionError as e:
            logger.error(f"Failed to store upload for inspection {inspection.id}: {e}")
            raise

        # Create media row for original
        media_repo = MediaRepository(db)
        if source_type == "image":
            # For images, load to get dimensions
            try:
                image = cv2.imdecode(np.frombuffer(file_bytes, np.uint8), cv2.IMREAD_COLOR)
                if image is None:
                    raise ValueError("Failed to decode image")
                height, width = image.shape[:2]
            except Exception as e:
                logger.error(f"Failed to load image dimensions: {e}")
                raise InvalidUploadError(f"Cannot read image: {e}")
        else:
            # For videos, width/height will be 0 initially (per section 11)
            width, height = 0, 0

        media_repo.create(
            inspection_id=inspection.id,
            kind="original",
            file_path=rel_path,
            width=width,
            height=height,
            frame_index=None,
        )

        db.commit()
        return inspection

    @staticmethod
    def process_inspection(inspection_id: str) -> None:
        """Background processing entrypoint (section 11).

        Creates its own session, runs vision engine, stores detections,
        updates summary, and attempts DockyardOS push + integration callback.
        Never raises exceptions; errors are logged and marked as failed.

        Args:
            inspection_id: ID of inspection to process.
        """
        db = SessionLocal()
        try:
            settings = get_settings()
            storage = StorageService(settings.data_dir)

            # Fetch inspection and asset
            inspection_repo = InspectionRepository(db)
            inspection = inspection_repo.get(inspection_id)
            if not inspection:
                logger.error(f"Inspection {inspection_id} not found")
                return

            # Import here to avoid top-level torch/ultralytics
            from app.repositories import AssetRepository
            asset_repo = AssetRepository(db)
            asset = asset_repo.get(inspection.asset_id)

            # Mark processing
            inspection_repo.mark_processing(inspection, settings.detector_backend)
            db.commit()

            # Create vision config and engine
            vision_config = VisionConfig(
                backend=settings.detector_backend,
                yolo_weights_path=settings.yolo_weights_path,
                confidence_threshold=settings.confidence_threshold,
                video_sample_fps=settings.video_sample_fps,
                video_max_frames=settings.video_max_frames,
            )

            # Import here to avoid top-level torch/ultralytics
            from app.vision.engine import VisionEngine

            engine = VisionEngine(vision_config)

            # Get original media
            media_repo = MediaRepository(db)
            original_media = media_repo.list_for_inspection(inspection.id)
            if not original_media:
                raise MarineVisionError("No original media found for inspection")

            original = original_media[0]
            original_path = str(storage.absolute(original.file_path))

            # Process based on source type
            if inspection.source_type == "image":
                engine_result = engine.process_image(original_path)
            elif inspection.source_type == "video":
                engine_result = engine.process_video(original_path)
            else:
                raise MarineVisionError(f"Unknown source type: {inspection.source_type}")

            # Process frames
            detection_repo = DetectionRepository(db)
            for frame_output in engine_result.frames:
                InspectionService._process_frame(
                    db=db,
                    inspection=inspection,
                    storage=storage,
                    frame_output=frame_output,
                    media_repo=media_repo,
                    detection_repo=detection_repo,
                )

            # Build summary
            summary = InspectionService._build_summary(
                engine_result.frames,
                engine_result.backend,
            )

            # Mark completed
            inspection_repo.mark_completed(inspection, summary)
            db.commit()

            # Best-effort DockyardOS push
            if settings.dockyardos_api_url and asset and asset.external_id:
                if summary.get("max_severity") in {"critical", "high"}:
                    try:
                        InspectionService._push_to_dockyardos(
                            inspection, asset, summary, settings
                        )
                    except Exception as e:
                        logger.warning(f"DockyardOS push failed: {e}")

            # Best-effort integration callback
            if inspection.external_ref:
                try:
                    InspectionService._call_integration_callback(
                        inspection, summary, settings
                    )
                except Exception as e:
                    logger.warning(f"Integration callback failed: {e}")

        except Exception as e:
            logger.exception(f"Inspection {inspection_id} processing failed: {e}")
            try:
                inspection_repo = InspectionRepository(db)
                inspection = inspection_repo.get(inspection_id)
                if inspection:
                    inspection_repo.mark_failed(inspection, str(e))
                    db.commit()
                    # Best-effort failure callback (§11: fire on completion OR failure).
                    if inspection.external_ref:
                        try:
                            InspectionService._call_integration_callback(
                                inspection, None, get_settings()
                            )
                        except Exception as cb_error:
                            logger.warning(f"Integration failure callback failed: {cb_error}")
            except Exception as mark_error:
                logger.error(f"Failed to mark inspection as failed: {mark_error}")
        finally:
            db.close()

    @staticmethod
    def _process_frame(
        db: Session,
        inspection: Inspection,
        storage: StorageService,
        frame_output: FrameOutput,
        media_repo: MediaRepository,
        detection_repo: DetectionRepository,
    ) -> None:
        """Process a single frame: save annotated and original frame media, create detections.

        Per section 11, detections must link to the original/frame media row (not annotated).
        For images: detections link to the existing 'original' media row.
        For videos: detections link to newly created 'frame' media rows (per-frame originals).

        Args:
            db: Database session.
            inspection: Inspection row.
            storage: StorageService instance.
            frame_output: Frame processing output.
            media_repo: MediaRepository instance.
            detection_repo: DetectionRepository instance.
        """
        # Determine frame media and annotated paths
        if frame_output.frame_index is None:
            # Single image: use existing 'original' media row for detections
            original_media_list = media_repo.list_for_inspection(inspection.id)
            if not original_media_list:
                logger.error(f"No original media found for inspection {inspection.id}")
                return
            frame_media = original_media_list[0]  # The 'original' media
            annotated_rel_path = f"derived/{inspection.id}/annotated.jpg"
        else:
            # Video frame: create 'frame' media row for detections
            frame_idx = frame_output.frame_index
            frame_rel_path = f"derived/{inspection.id}/frame_{frame_idx:04d}.jpg"
            annotated_rel_path = f"derived/{inspection.id}/frame_{frame_idx:04d}_annotated.jpg"

            # Create 'frame' media row (original frame) for detection linkage
            frame_media = media_repo.create(
                inspection_id=inspection.id,
                kind="frame",
                file_path=frame_rel_path,
                width=frame_output.width,
                height=frame_output.height,
                frame_index=frame_output.frame_index,
            )

        # Save annotated image
        storage.save_image_bgr(annotated_rel_path, frame_output.annotated_bgr)

        # Create media row for annotated version
        media_repo.create(
            inspection_id=inspection.id,
            kind="annotated" if frame_output.frame_index is None else "frame_annotated",
            file_path=annotated_rel_path,
            width=frame_output.width,
            height=frame_output.height,
            frame_index=frame_output.frame_index,
        )

        # Create detections linked to frame/original media (not annotated)
        if frame_output.detections:
            detection_repo.bulk_create(
                inspection_id=inspection.id,
                media_id=frame_media.id,
                processed=frame_output.detections,
            )

    @staticmethod
    def _build_summary(
        frames: tuple[FrameOutput, ...], backend: str
    ) -> dict:
        """Build inspection summary from frame outputs (pure, §6 shape).

        Args:
            frames: Tuple of FrameOutput results.
            backend: Backend name used.

        Returns:
            Summary dict matching section 6 shape.
        """
        # Collect all detections
        all_detections = []
        for frame in frames:
            all_detections.extend(frame.detections)

        if not all_detections:
            return {
                "total": 0,
                "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
                "by_class": {},
                "max_severity": None,
                "frames_processed": len(frames),
                "backend": backend,
            }

        # Count by severity
        by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for det in all_detections:
            by_severity[det.severity] = by_severity.get(det.severity, 0) + 1

        # Count by class (only non-zero)
        by_class = {}
        for det in all_detections:
            by_class[det.defect_class] = by_class.get(det.defect_class, 0) + 1

        # Determine max severity
        max_severity = None
        for severity in ["critical", "high", "medium", "low"]:
            if by_severity[severity] > 0:
                max_severity = severity
                break

        return {
            "total": len(all_detections),
            "by_severity": by_severity,
            "by_class": by_class,
            "max_severity": max_severity,
            "frames_processed": len(frames),
            "backend": backend,
        }

    @staticmethod
    def _push_to_dockyardos(
        inspection: Inspection,
        asset,  # Asset type
        summary: dict,
        settings,  # Settings type
    ) -> None:
        """Best-effort push to DockyardOS.

        Args:
            inspection: Inspection row.
            asset: Asset row.
            summary: Inspection summary.
            settings: Application settings.

        Raises:
            Exception: Any error encountered.
        """
        # Import here to avoid top-level dependency
        from app.services.dockyardos_client import push_ticket_for_inspection

        result = push_ticket_for_inspection(inspection, asset, summary)
        if not result:
            logger.warning(f"DockyardOS push returned False for inspection {inspection.id}")

    @staticmethod
    def _call_integration_callback(
        inspection: Inspection,
        summary: dict,
        settings,  # Settings type
    ) -> None:
        """Best-effort integration callback POST.

        Args:
            inspection: Inspection row.
            summary: Inspection summary.
            settings: Application settings.

        Raises:
            Exception: Any error encountered.
        """
        # Import here to avoid top-level dependency
        from app.services.integration_service import call_inspection_callback

        call_inspection_callback(inspection, summary)
