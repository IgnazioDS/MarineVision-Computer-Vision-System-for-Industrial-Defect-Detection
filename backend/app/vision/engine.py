"""Vision engine orchestration."""

import logging

from .annotate import annotate
from .detectors.base import DetectorBackend
from .detectors.registry import resolve_backend
from .errors import VisionError
from .preprocess import load_image_bgr, resize_max
from .severity import severity_for, severity_score
from .types import EngineResult, FrameOutput, ProcessedDetection, VisionConfig
from .video import sample_frames

logger = logging.getLogger(__name__)


class VisionEngine:
    """Vision engine for defect detection."""

    def __init__(
        self, config: VisionConfig, backend: DetectorBackend | None = None
    ) -> None:
        """
        Initialize vision engine.

        Args:
            config: Vision configuration.
            backend: Optional injected backend (for testing); if None, resolved from config.
        """
        self.config = config
        self.backend = backend or resolve_backend(config)

    def process_image(self, path: str) -> EngineResult:
        """
        Process a single image.

        Args:
            path: Path to image file.

        Returns:
            EngineResult with single frame.

        Raises:
            VisionError: If processing fails.
        """
        try:
            image = load_image_bgr(path)
            image = resize_max(image)

            frame_output = self._process_frame(image, frame_index=None)
            return EngineResult(
                source_type="image",
                backend=self.backend.name,
                frames=(frame_output,),
            )
        except VisionError:
            raise
        except Exception as e:
            logger.error(f"Error processing image {path}: {e}")
            raise VisionError(f"Failed to process image: {str(e)}")

    def process_video(self, path: str) -> EngineResult:
        """
        Process a video file.

        Args:
            path: Path to video file.

        Returns:
            EngineResult with multiple frames.

        Raises:
            VisionError: If processing fails.
        """
        try:
            frames: list[FrameOutput] = []

            for frame_index, frame_bgr in sample_frames(
                path, self.config.video_sample_fps, self.config.video_max_frames
            ):
                frame_bgr = resize_max(frame_bgr)
                frame_output = self._process_frame(frame_bgr, frame_index=frame_index)
                frames.append(frame_output)

            return EngineResult(
                source_type="video",
                backend=self.backend.name,
                frames=tuple(frames),
            )
        except VisionError:
            raise
        except Exception as e:
            logger.error(f"Error processing video {path}: {e}")
            raise VisionError(f"Failed to process video: {str(e)}")

    def _process_frame(self, frame_bgr, frame_index: int | None) -> FrameOutput:
        """
        Process a single frame through the detection pipeline.

        Args:
            frame_bgr: BGR image array.
            frame_index: Frame index or None for single images.

        Returns:
            FrameOutput with detections and annotations.
        """
        height, width = frame_bgr.shape[:2]

        # Detect
        raw_detections = self.backend.detect(frame_bgr)

        # Process detections
        processed_detections: list[ProcessedDetection] = []
        for raw in raw_detections:
            if raw.confidence < self.config.confidence_threshold:
                continue

            _, _, w, h = raw.bbox
            area_ratio = w * h

            score = severity_score(raw.defect_class, raw.confidence, area_ratio)
            severity = severity_for(score)

            processed = ProcessedDetection(
                defect_class=raw.defect_class,
                confidence=raw.confidence,
                bbox=raw.bbox,
                area_ratio=area_ratio,
                severity=severity,
                details=raw.details,
            )
            processed_detections.append(processed)

        # Annotate
        annotated = annotate(frame_bgr, processed_detections)

        return FrameOutput(
            frame_index=frame_index,
            width=width,
            height=height,
            detections=tuple(processed_detections),
            annotated_bgr=annotated,
        )
