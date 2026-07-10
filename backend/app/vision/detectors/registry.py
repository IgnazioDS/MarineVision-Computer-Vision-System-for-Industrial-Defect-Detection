"""Backend registry and resolution."""

import logging

from ..errors import VisionError
from ..types import VisionConfig
from .base import DetectorBackend
from .classical import ClassicalDetector
from .yolo import YoloDetector

logger = logging.getLogger(__name__)


def resolve_backend(config: VisionConfig) -> DetectorBackend:
    """
    Resolve the appropriate detector backend.

    Args:
        config: Vision configuration.

    Returns:
        DetectorBackend instance.

    Raises:
        VisionError: If backend cannot be resolved.
    """
    if config.backend == "auto":
        yolo = YoloDetector(config.yolo_weights_path)
        if yolo.is_available():
            logger.debug("Auto-selected YOLO backend")
            return yolo
        logger.debug("YOLO not available, falling back to classical")
        return ClassicalDetector()

    elif config.backend == "yolo":
        yolo = YoloDetector(config.yolo_weights_path)
        if yolo.is_available():
            return yolo
        raise VisionError("YOLO backend requested but not available")

    elif config.backend == "classical":
        classical = ClassicalDetector()
        if classical.is_available():
            return classical
        raise VisionError("Classical backend requested but not available")

    raise VisionError(f"Unknown backend: {config.backend}")
