"""Base detector protocol."""

from typing import Protocol

import numpy as np

from ..types import RawDetection


class DetectorBackend(Protocol):
    """Protocol for detection backends."""

    name: str

    def is_available(self) -> bool:
        """Check if backend is available."""
        ...

    def detect(self, image_bgr: np.ndarray) -> list[RawDetection]:
        """
        Detect defects in an image.

        Args:
            image_bgr: Input BGR image.

        Returns:
            List of raw detections.
        """
        ...
