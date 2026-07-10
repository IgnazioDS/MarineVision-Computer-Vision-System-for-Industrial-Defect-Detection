"""Image preprocessing utilities."""

import logging
import cv2
import numpy as np

from .errors import VisionError

logger = logging.getLogger(__name__)


def load_image_bgr(path: str) -> np.ndarray:
    """
    Load an image from disk in BGR format.

    Args:
        path: Path to image file.

    Returns:
        BGR numpy array.

    Raises:
        VisionError: If image cannot be read.
    """
    try:
        image = cv2.imread(path)
        if image is None:
            raise VisionError(f"Failed to read image from {path}")
        return image
    except Exception as e:
        logger.error(f"Error loading image from {path}: {e}")
        raise VisionError(f"Failed to load image: {str(e)}")


def resize_max(image: np.ndarray, max_side: int = 1920) -> np.ndarray:
    """
    Resize image to fit within max_side while preserving aspect ratio.

    Args:
        image: Input BGR image.
        max_side: Maximum dimension (width or height).

    Returns:
        Resized BGR image (new array).
    """
    height, width = image.shape[:2]
    if max(width, height) <= max_side:
        return image.copy()

    if width > height:
        new_width = max_side
        new_height = int(height * max_side / width)
    else:
        new_height = max_side
        new_width = int(width * max_side / height)

    resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
    return resized
