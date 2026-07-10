"""Vision engine errors."""

import logging

logger = logging.getLogger(__name__)


class MarineVisionError(Exception):
    """Base exception for MarineVision."""

    pass


class VisionError(MarineVisionError):
    """Vision engine error."""

    pass
