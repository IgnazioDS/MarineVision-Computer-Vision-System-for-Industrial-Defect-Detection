"""YOLO-based detector."""

import logging
from pathlib import Path

import numpy as np

from ..types import RawDetection

logger = logging.getLogger(__name__)

# Alias mapping for class names: model_name -> canonical_name
DEFECT_ALIASES = {
    "corrosion": "corrosion",
    "rust": "corrosion",
    "crack": "crack",
    "leak": "leak",
    "oil_leak": "leak",
    "water_leak": "leak",
    "missing_bolt": "missing_bolt",
    "bolt_missing": "missing_bolt",
    "damaged_component": "damaged_component",
    "damage": "damaged_component",
    "cable_disorder": "cable_disorder",
    "cable_tangled": "cable_disorder",
    "safety_hazard": "safety_hazard",
    "hazard": "safety_hazard",
    "surface_wear": "surface_wear",
    "wear": "surface_wear",
}


class YoloDetector:
    """YOLO-based detector (ultralytics)."""

    name = "yolo"

    def __init__(self, weights_path: str = "./ml/weights/marinevision.pt"):
        """Initialize YOLO detector."""
        self.weights_path = weights_path
        self._model = None

    def is_available(self) -> bool:
        """Check if YOLO is available (import + weights file exists)."""
        try:
            import ultralytics  # noqa: F401
        except ImportError:
            return False

        return Path(self.weights_path).exists()

    def detect(self, image_bgr: np.ndarray) -> list[RawDetection]:
        """
        Detect defects using YOLO.

        Args:
            image_bgr: Input BGR image.

        Returns:
            List of raw detections.
        """
        if not self.is_available():
            return []

        try:
            from ultralytics import YOLO

            if self._model is None:
                self._model = YOLO(self.weights_path)

            results = self._model(image_bgr, verbose=False)

            detections: list[RawDetection] = []
            height, width = image_bgr.shape[:2]

            for result in results:
                if result.boxes is None:
                    continue

                for box in result.boxes:
                    class_id = int(box.cls.item())
                    class_name = result.names.get(class_id, "unknown")
                    confidence = float(box.conf.item())

                    # Map class name via aliases
                    canonical_class = DEFECT_ALIASES.get(class_name.lower())
                    if canonical_class is None:
                        logger.debug(f"Unmapped YOLO class: {class_name}")
                        continue

                    x1, y1, x2, y2 = box.xyxy[0].tolist()

                    norm_x = x1 / width
                    norm_y = y1 / height
                    norm_w = (x2 - x1) / width
                    norm_h = (y2 - y1) / height

                    detections.append(
                        RawDetection(
                            defect_class=canonical_class,
                            confidence=confidence,
                            bbox=(norm_x, norm_y, norm_w, norm_h),
                            details={"method": "yolo", "model_class": class_name},
                        )
                    )

            return detections

        except Exception as e:
            logger.error(f"Error running YOLO detection: {e}")
            return []
