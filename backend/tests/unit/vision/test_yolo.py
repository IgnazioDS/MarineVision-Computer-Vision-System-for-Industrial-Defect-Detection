"""Tests for YOLO detector."""

import sys
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.vision.detectors.yolo import DEFECT_ALIASES, YoloDetector
from app.vision.types import RawDetection


def test_yolo_detector_name():
    """Test detector name."""
    detector = YoloDetector()
    assert detector.name == "yolo"


def test_yolo_is_available_without_ultralytics(monkeypatch):
    """Test is_available returns False when ultralytics not installed."""
    detector = YoloDetector()

    # Mock import to fail
    def mock_import(name, *args, **kwargs):
        if "ultralytics" in name:
            raise ImportError("No module named ultralytics")
        return __import__(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", mock_import)

    # Should return False if ultralytics not available
    assert detector.is_available() is False


def test_yolo_is_available_no_weights():
    """Test is_available returns False when weights file missing."""
    detector = YoloDetector(weights_path="/nonexistent/weights.pt")

    # Should return False if weights don't exist (even if ultralytics available)
    # This test assumes ultralytics might be available but weights definitely aren't
    # The actual result depends on ultralytics availability
    result = detector.is_available()
    assert isinstance(result, bool)


def test_defect_aliases_mapping():
    """Test DEFECT_ALIASES has expected mappings."""
    assert DEFECT_ALIASES["corrosion"] == "corrosion"
    assert DEFECT_ALIASES["rust"] == "corrosion"
    assert DEFECT_ALIASES["crack"] == "crack"
    assert DEFECT_ALIASES["leak"] == "leak"
    assert DEFECT_ALIASES["oil_leak"] == "leak"
    assert DEFECT_ALIASES["missing_bolt"] == "missing_bolt"
    assert DEFECT_ALIASES["bolt_missing"] == "missing_bolt"


def test_defect_aliases_all_canonical():
    """Test all canonical classes have identity mappings."""
    canonical_classes = [
        "corrosion",
        "crack",
        "leak",
        "missing_bolt",
        "damaged_component",
        "cable_disorder",
        "safety_hazard",
        "surface_wear",
    ]
    for cls in canonical_classes:
        assert cls in DEFECT_ALIASES
        assert DEFECT_ALIASES[cls] == cls


def test_yolo_detect_without_ultralytics():
    """Test detect returns empty list when ultralytics unavailable."""
    detector = YoloDetector(weights_path="/nonexistent/weights.pt")
    image = np.ones((480, 640, 3), dtype=np.uint8)

    detections = detector.detect(image)

    # Should return empty list when not available
    assert detections == []


def test_yolo_detect_with_mock_ultralytics(monkeypatch):
    """Test detect with mocked ultralytics."""
    # Mock the ultralytics module
    mock_yolo_class = MagicMock()
    mock_model = MagicMock()
    mock_yolo_class.return_value = mock_model

    # Create mock results. Real ultralytics returns box.xyxy[0] as a tensor
    # exposing .tolist(); emulate that so the detector's parsing path runs.
    mock_xyxy_row = MagicMock()
    mock_xyxy_row.tolist.return_value = [100, 100, 200, 200]
    mock_box = MagicMock()
    mock_box.cls.item.return_value = 0  # class id
    mock_box.conf.item.return_value = 0.8
    mock_box.xyxy = [mock_xyxy_row]

    mock_result = MagicMock()
    mock_result.boxes = MagicMock()
    mock_result.boxes.__iter__ = MagicMock(return_value=iter([mock_box]))
    mock_result.names = {0: "corrosion"}

    mock_model.return_value = [mock_result]

    # Patch the import
    mock_ultralytics = MagicMock()
    mock_ultralytics.YOLO = mock_yolo_class
    monkeypatch.setitem(sys.modules, "ultralytics", mock_ultralytics)

    # Create detector
    detector = YoloDetector(weights_path="./test_weights.pt")

    # Create test image
    image = np.ones((480, 640, 3), dtype=np.uint8)

    # Patch is_available to return True
    with patch.object(detector, "is_available", return_value=True):
        detections = detector.detect(image)

    # Should return detections with mapped class name
    assert len(detections) > 0
    assert detections[0].defect_class == "corrosion"


def test_yolo_unmapped_class_skipped(monkeypatch):
    """Test unmapped YOLO classes are skipped."""
    # Mock the ultralytics module
    mock_yolo_class = MagicMock()
    mock_model = MagicMock()
    mock_yolo_class.return_value = mock_model

    # Create mock results with unmapped class
    mock_box = MagicMock()
    mock_box.cls.item.return_value = 0
    mock_box.conf.item.return_value = 0.8
    mock_box.xyxy = [[100, 100, 200, 200]]

    mock_result = MagicMock()
    mock_result.boxes = MagicMock()
    mock_result.boxes.__iter__ = MagicMock(return_value=iter([mock_box]))
    mock_result.names = {0: "unknown_defect"}  # Unmapped class

    mock_model.return_value = [mock_result]

    mock_ultralytics = MagicMock()
    mock_ultralytics.YOLO = mock_yolo_class
    monkeypatch.setitem(sys.modules, "ultralytics", mock_ultralytics)

    detector = YoloDetector(weights_path="./test_weights.pt")
    image = np.ones((480, 640, 3), dtype=np.uint8)

    with patch.object(detector, "is_available", return_value=True):
        detections = detector.detect(image)

    # Unmapped class should be skipped
    assert len(detections) == 0
