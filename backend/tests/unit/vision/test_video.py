"""Tests for video frame sampling."""

import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.vision.errors import VisionError
from app.vision.video import sample_frames


def create_test_video(path: str, num_frames: int = 30, fps: int = 30) -> None:
    """Create a test video file."""
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(path, fourcc, fps, (width, height))

    for i in range(num_frames):
        frame = np.ones((height, width, 3), dtype=np.uint8) * (100 + i)
        out.write(frame)

    out.release()


def test_sample_frames_basic(tmp_path):
    """Test basic frame sampling."""
    video_path = str(tmp_path / "test.mp4")
    create_test_video(video_path, num_frames=30, fps=30)

    frames = list(sample_frames(video_path, sample_fps=10.0, max_frames=100))

    # At 30 fps, sampling at 10 fps should give us 10 frames over 30 total
    assert len(frames) > 0
    assert len(frames) <= 10

    # Check frame structure
    for frame_index, frame_bgr in frames:
        assert isinstance(frame_index, int)
        assert isinstance(frame_bgr, np.ndarray)
        assert frame_bgr.shape == (480, 640, 3)


def test_sample_frames_max_frames(tmp_path):
    """Test max_frames limit."""
    video_path = str(tmp_path / "test.mp4")
    create_test_video(video_path, num_frames=60, fps=30)

    frames = list(sample_frames(video_path, sample_fps=30.0, max_frames=3))

    # Should not exceed max_frames
    assert len(frames) <= 3


def test_sample_frames_nonexistent_file():
    """Test error on nonexistent file."""
    with pytest.raises(VisionError):
        list(sample_frames("/nonexistent/video.mp4", 1.0, 10))


def test_sample_frames_frame_indices(tmp_path):
    """Test frame indices are sequential."""
    video_path = str(tmp_path / "test.mp4")
    create_test_video(video_path, num_frames=30, fps=30)

    frames = list(sample_frames(video_path, sample_fps=15.0, max_frames=100))

    indices = [idx for idx, _ in frames]
    # Indices should be sequential starting from 0
    assert indices == list(range(len(indices)))


def test_sample_frames_avi_fallback(tmp_path):
    """Test sampling from AVI file (codec fallback)."""
    video_path = str(tmp_path / "test.avi")
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")
    out = cv2.VideoWriter(video_path, fourcc, 30, (width, height))

    for i in range(15):
        frame = np.ones((height, width, 3), dtype=np.uint8) * (100 + i)
        out.write(frame)

    out.release()

    frames = list(sample_frames(video_path, sample_fps=10.0, max_frames=100))

    assert len(frames) > 0
    for _, frame_bgr in frames:
        assert frame_bgr.shape == (480, 640, 3)
