"""Tests for vision engine."""

import tempfile
from unittest.mock import MagicMock, patch
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.vision.engine import VisionEngine
from app.vision.errors import VisionError
from app.vision.types import ProcessedDetection, RawDetection, VisionConfig
from tests.helpers.images import clean_plate_image, rust_patch_image, encode_jpg


class FakeDetector:
    """Fake detector for testing."""

    name = "fake"

    def __init__(self, detections=None):
        self.detections = detections or []

    def is_available(self):
        return True

    def detect(self, image_bgr):
        return self.detections


def test_engine_init_with_backend():
    """Test engine init with injected backend."""
    config = VisionConfig()
    backend = FakeDetector()
    engine = VisionEngine(config, backend=backend)

    assert engine.config == config
    assert engine.backend == backend


def test_engine_init_auto_backend():
    """Test engine init auto-resolves backend."""
    config = VisionConfig(backend="classical")
    engine = VisionEngine(config)

    assert engine.backend.name == "classical"


def test_engine_process_image_with_detection(tmp_path):
    """Test image processing with detections."""
    config = VisionConfig(confidence_threshold=0.35)

    detection = RawDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        details={"method": "test"},
    )
    backend = FakeDetector([detection])
    engine = VisionEngine(config, backend=backend)

    # Save a test image
    image = clean_plate_image()
    image_path = str(tmp_path / "test.jpg")
    cv2.imwrite(image_path, image)

    result = engine.process_image(image_path)

    assert result.source_type == "image"
    assert result.backend == "fake"
    assert len(result.frames) == 1
    frame = result.frames[0]
    assert frame.frame_index is None
    assert frame.width == 640
    assert frame.height == 480
    assert len(frame.detections) == 1


def test_engine_process_image_threshold_filtering(tmp_path):
    """Test confidence threshold filtering."""
    config = VisionConfig(confidence_threshold=0.5)

    detections = [
        RawDetection("corrosion", 0.8, (0.1, 0.2, 0.1, 0.1), {}),
        RawDetection("crack", 0.3, (0.5, 0.5, 0.1, 0.1), {}),
    ]
    backend = FakeDetector(detections)
    engine = VisionEngine(config, backend=backend)

    image = clean_plate_image()
    image_path = str(tmp_path / "test.jpg")
    cv2.imwrite(image_path, image)

    result = engine.process_image(image_path)

    # Only high-confidence detection should pass
    assert len(result.frames[0].detections) == 1
    assert result.frames[0].detections[0].defect_class == "corrosion"


def test_engine_process_image_area_ratio(tmp_path):
    """Test area ratio calculation."""
    config = VisionConfig(confidence_threshold=0.0)

    detection = RawDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.0, 0.0, 0.5, 0.4),  # 50% width, 40% height = 0.2 area
        details={},
    )
    backend = FakeDetector([detection])
    engine = VisionEngine(config, backend=backend)

    image = clean_plate_image()
    image_path = str(tmp_path / "test.jpg")
    cv2.imwrite(image_path, image)

    result = engine.process_image(image_path)

    processed = result.frames[0].detections[0]
    # area_ratio should be w * h
    assert abs(processed.area_ratio - 0.2) < 0.01


def test_engine_process_image_severity_calculation(tmp_path):
    """Test severity is calculated correctly."""
    config = VisionConfig(confidence_threshold=0.0)

    # Leak (weight 1.0) at confidence 0.8, area 0.2
    # Score = 1.0 * 0.8 * (1.0 + min(0.2, 0.5)) = 0.96
    detection = RawDetection(
        defect_class="leak",
        confidence=0.8,
        bbox=(0.0, 0.0, 0.5, 0.4),
        details={},
    )
    backend = FakeDetector([detection])
    engine = VisionEngine(config, backend=backend)

    image = clean_plate_image()
    image_path = str(tmp_path / "test.jpg")
    cv2.imwrite(image_path, image)

    result = engine.process_image(image_path)

    processed = result.frames[0].detections[0]
    # Score 0.96 should map to critical
    assert processed.severity == "critical"


def test_engine_process_image_annotated(tmp_path):
    """Test annotated image is produced."""
    config = VisionConfig(confidence_threshold=0.0)

    detection = RawDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        details={},
    )
    backend = FakeDetector([detection])
    engine = VisionEngine(config, backend=backend)

    image = clean_plate_image()
    image_path = str(tmp_path / "test.jpg")
    cv2.imwrite(image_path, image)

    result = engine.process_image(image_path)

    frame = result.frames[0]
    assert frame.annotated_bgr is not None
    assert frame.annotated_bgr.shape == (480, 640, 3)
    # Annotated should be different from original
    assert not np.array_equal(frame.annotated_bgr, image)


def test_engine_process_image_nonexistent_file():
    """Test error on nonexistent image."""
    config = VisionConfig()
    backend = FakeDetector()
    engine = VisionEngine(config, backend=backend)

    with pytest.raises(VisionError):
        engine.process_image("/nonexistent/image.jpg")


def test_engine_process_video(tmp_path):
    """Test video processing."""
    video_path = str(tmp_path / "test.mp4")

    # Create a simple test video
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(video_path, fourcc, 10, (width, height))

    for i in range(10):
        frame = np.ones((height, width, 3), dtype=np.uint8) * (100 + i)
        out.write(frame)

    out.release()

    config = VisionConfig(video_sample_fps=5.0)
    detection = RawDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.1, 0.1),
        details={},
    )
    backend = FakeDetector([detection])
    engine = VisionEngine(config, backend=backend)

    result = engine.process_video(video_path)

    assert result.source_type == "video"
    assert len(result.frames) > 0

    for i, frame in enumerate(result.frames):
        assert frame.frame_index == i
        assert frame.width == 640
        assert frame.height == 480


def test_engine_process_video_max_frames(tmp_path):
    """Test video processing respects max frames."""
    video_path = str(tmp_path / "test.mp4")

    # Create a video with many frames
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(video_path, fourcc, 30, (width, height))

    for i in range(60):
        frame = np.ones((height, width, 3), dtype=np.uint8) * 100
        out.write(frame)

    out.release()

    config = VisionConfig(video_sample_fps=30.0, video_max_frames=5)
    backend = FakeDetector()
    engine = VisionEngine(config, backend=backend)

    result = engine.process_video(video_path)

    # Should not exceed max_frames
    assert len(result.frames) <= 5


def test_engine_process_video_nonexistent_file():
    """Test error on nonexistent video."""
    config = VisionConfig()
    backend = FakeDetector()
    engine = VisionEngine(config, backend=backend)

    with pytest.raises(VisionError):
        engine.process_video("/nonexistent/video.mp4")


def test_engine_with_classical_on_rust_image(tmp_path):
    """Test engine with classical detector on synthetic rust image."""
    config = VisionConfig(backend="classical", confidence_threshold=0.35)
    engine = VisionEngine(config)

    # Save rust image
    image = rust_patch_image()
    image_path = str(tmp_path / "rust.jpg")
    cv2.imwrite(image_path, image)

    result = engine.process_image(image_path)

    # Should detect corrosion
    assert len(result.frames[0].detections) >= 1
    classes = {d.defect_class for d in result.frames[0].detections}
    assert "corrosion" in classes
