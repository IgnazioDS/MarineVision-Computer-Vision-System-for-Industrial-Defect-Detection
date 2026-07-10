"""Video frame sampling."""

import logging
from typing import Iterator

import cv2
import numpy as np

from .errors import VisionError

logger = logging.getLogger(__name__)


def sample_frames(
    path: str, sample_fps: float, max_frames: int
) -> Iterator[tuple[int, np.ndarray]]:
    """
    Sample frames from a video file.

    Args:
        path: Path to video file.
        sample_fps: Frames per second to sample at.
        max_frames: Maximum number of frames to sample.

    Yields:
        (frame_index, frame_bgr) tuples.

    Raises:
        VisionError: If video cannot be read.
    """
    try:
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            raise VisionError(f"Failed to open video: {path}")

        video_fps = cap.get(cv2.CAP_PROP_FPS)
        if video_fps <= 0:
            video_fps = 30.0

        frame_interval = max(1, int(video_fps / sample_fps))
        frame_index = 0
        sampled_count = 0

        while sampled_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_index % frame_interval == 0:
                yield (sampled_count, frame)
                sampled_count += 1

            frame_index += 1

        cap.release()
    except VisionError:
        raise
    except Exception as e:
        logger.error(f"Error sampling frames from {path}: {e}")
        raise VisionError(f"Failed to sample video frames: {str(e)}")
