"""Classical computer vision detector."""

import logging

import cv2
import numpy as np

from ..types import RawDetection

logger = logging.getLogger(__name__)


class ClassicalDetector:
    """Classical OpenCV-based detector."""

    name = "classical"

    def is_available(self) -> bool:
        """Always available."""
        return True

    def detect(self, image_bgr: np.ndarray) -> list[RawDetection]:
        """
        Detect defects using classical heuristics.

        Args:
            image_bgr: Input BGR image.

        Returns:
            List of raw detections (corrosion, crack, leak).
        """
        detections: list[RawDetection] = []

        detections.extend(self._detect_corrosion(image_bgr))
        detections.extend(self._detect_crack(image_bgr))
        detections.extend(self._detect_leak(image_bgr))

        return detections

    def _detect_corrosion(self, image_bgr: np.ndarray) -> list[RawDetection]:
        """Detect corrosion using HSV analysis."""
        detections: list[RawDetection] = []
        height, width = image_bgr.shape[:2]
        image_area = height * width

        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)

        # Hue 5-25 (rust/orange range), saturation > 80, value 40-220
        lower = np.array([5, 80, 40])
        upper = np.array([25, 255, 220])
        mask = cv2.inRange(hsv, lower, upper)

        if mask.max() > 0:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            min_area = image_area * 0.005

            for contour in contours:
                area = cv2.contourArea(contour)
                if area >= min_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    local_mask = mask[y : y + h, x : x + w]
                    density = np.sum(local_mask > 0) / (w * h + 1e-6)
                    confidence = min(0.85, 0.5 + density * 0.35)

                    norm_x = x / width
                    norm_y = y / height
                    norm_w = w / width
                    norm_h = h / height

                    detections.append(
                        RawDetection(
                            defect_class="corrosion",
                            confidence=confidence,
                            bbox=(norm_x, norm_y, norm_w, norm_h),
                            details={"method": "hsv_heuristic"},
                        )
                    )

        return detections

    def _detect_crack(self, image_bgr: np.ndarray) -> list[RawDetection]:
        """Detect cracks using CLAHE and adaptive threshold."""
        detections: list[RawDetection] = []
        height, width = image_bgr.shape[:2]

        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        adaptive = cv2.adaptiveThreshold(
            enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        processed = cv2.morphologyEx(adaptive, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 10:
                continue

            rect = cv2.minAreaRect(contour)
            (cx, cy), (rw, rh), angle = rect

            aspect = max(rw, rh) / (min(rw, rh) + 1e-6)

            if aspect > 4:
                x, y, w, h = cv2.boundingRect(contour)
                norm_x = x / width
                norm_y = y / height
                norm_w = w / width
                norm_h = h / height

                # Confidence based on aspect ratio (more elongated = higher confidence)
                # aspect 4 = 0.5, aspect 10 = 0.75, aspect 20+ = 0.85
                base_confidence = 0.5 + (min(aspect, 20) - 4) * 0.35 / 16
                confidence = min(0.85, base_confidence)

                detections.append(
                    RawDetection(
                        defect_class="crack",
                        confidence=confidence,
                        bbox=(norm_x, norm_y, norm_w, norm_h),
                        details={"method": "clahe_adaptive_threshold", "aspect_ratio": aspect},
                    )
                )

        return detections

    def _detect_leak(self, image_bgr: np.ndarray) -> list[RawDetection]:
        """Detect leaks as dark saturated blobs in bottom 60% of frame."""
        detections: list[RawDetection] = []
        height, width = image_bgr.shape[:2]
        image_area = height * width
        min_area = image_area * 0.01

        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)

        # Dark (low V) and saturated (high S)
        mask = cv2.inRange(hsv, np.array([0, 100, 0]), np.array([180, 255, 80]))

        # Only bottom 60% of frame
        bottom_start = int(height * 0.4)
        mask[:bottom_start, :] = 0

        if mask.max() > 0:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            for contour in contours:
                area = cv2.contourArea(contour)
                if area >= min_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    norm_x = x / width
                    norm_y = y / height
                    norm_w = w / width
                    norm_h = h / height

                    confidence = 0.4

                    detections.append(
                        RawDetection(
                            defect_class="leak",
                            confidence=confidence,
                            bbox=(norm_x, norm_y, norm_w, norm_h),
                            details={"method": "dark_saturated_blob"},
                        )
                    )

        return detections
