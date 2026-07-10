"""Tests for vision types."""

import numpy as np
import pytest

from app.vision.types import (
    EngineResult,
    FrameOutput,
    ProcessedDetection,
    RawDetection,
    VisionConfig,
)


def test_vision_config_defaults():
    """Test VisionConfig defaults."""
    config = VisionConfig()
    assert config.backend == "auto"
    assert config.yolo_weights_path == "./ml/weights/marinevision.pt"
    assert config.confidence_threshold == 0.35
    assert config.video_sample_fps == 1.0
    assert config.video_max_frames == 120


def test_vision_config_frozen():
    """Test VisionConfig is frozen."""
    config = VisionConfig()
    with pytest.raises(AttributeError):
        config.backend = "yolo"


def test_raw_detection():
    """Test RawDetection creation."""
    detection = RawDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        details={"method": "hsv"},
    )
    assert detection.defect_class == "corrosion"
    assert detection.confidence == 0.8
    assert detection.bbox == (0.1, 0.2, 0.3, 0.4)
    assert detection.details == {"method": "hsv"}


def test_raw_detection_frozen():
    """Test RawDetection is frozen."""
    detection = RawDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
    )
    with pytest.raises(AttributeError):
        detection.confidence = 0.9


def test_processed_detection():
    """Test ProcessedDetection creation."""
    detection = ProcessedDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        area_ratio=0.12,
        severity="high",
        details={"method": "hsv"},
    )
    assert detection.severity == "high"
    assert detection.area_ratio == 0.12


def test_frame_output():
    """Test FrameOutput creation."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    detection = ProcessedDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        area_ratio=0.12,
        severity="high",
        details={},
    )
    frame = FrameOutput(
        frame_index=0,
        width=640,
        height=480,
        detections=(detection,),
        annotated_bgr=image,
    )
    assert frame.frame_index == 0
    assert len(frame.detections) == 1
    assert frame.annotated_bgr.shape == (480, 640, 3)


def test_engine_result():
    """Test EngineResult creation."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    frame = FrameOutput(
        frame_index=None,
        width=640,
        height=480,
        detections=(),
        annotated_bgr=image,
    )
    result = EngineResult(source_type="image", backend="classical", frames=(frame,))
    assert result.source_type == "image"
    assert result.backend == "classical"
    assert len(result.frames) == 1
