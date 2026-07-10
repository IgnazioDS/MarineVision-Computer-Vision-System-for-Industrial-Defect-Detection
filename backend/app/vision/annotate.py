"""Detection annotation."""

from typing import Sequence

import cv2
import numpy as np

from .types import ProcessedDetection

SEVERITY_COLORS_BGR = {
    "critical": (77, 72, 229),  # #E5484D in BGR
    "high": (21, 107, 247),  # #F76B15 in BGR
    "medium": (61, 197, 255),  # #FFC53D in BGR
    "low": (88, 167, 70),  # #46A758 in BGR
}


def annotate(
    image_bgr: np.ndarray, detections: Sequence[ProcessedDetection]
) -> np.ndarray:
    """
    Annotate image with detection rectangles and labels.

    Never mutates the input image.

    Args:
        image_bgr: Input BGR image.
        detections: Detections to draw.

    Returns:
        New annotated BGR image.
    """
    result = image_bgr.copy()
    height, width = result.shape[:2]

    for detection in detections:
        x, y, w, h = detection.bbox
        x1 = int(x * width)
        y1 = int(y * height)
        x2 = int((x + w) * width)
        y2 = int((y + h) * height)

        color = SEVERITY_COLORS_BGR.get(detection.severity, (255, 255, 255))
        cv2.rectangle(result, (x1, y1), (x2, y2), color, 2)

        label = f"{detection.defect_class} {detection.severity} {detection.confidence:.0%}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 1
        text_size = cv2.getTextSize(label, font, font_scale, thickness)[0]

        text_x = x1
        text_y = max(y1 - 5, text_size[1] + 2)
        cv2.rectangle(
            result,
            (text_x, text_y - text_size[1] - 4),
            (text_x + text_size[0], text_y + 2),
            color,
            -1,
        )
        cv2.putText(
            result, label, (text_x, text_y), font, font_scale, (255, 255, 255), thickness
        )

    return result
