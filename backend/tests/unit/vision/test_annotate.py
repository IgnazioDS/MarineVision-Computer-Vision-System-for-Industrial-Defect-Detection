"""Tests for image annotation."""

import numpy as np
import pytest

from app.vision.annotate import SEVERITY_COLORS_BGR, annotate
from app.vision.types import ProcessedDetection


def test_severity_colors():
    """Test SEVERITY_COLORS_BGR dict."""
    assert len(SEVERITY_COLORS_BGR) == 4
    assert SEVERITY_COLORS_BGR["critical"] == (77, 72, 229)
    assert SEVERITY_COLORS_BGR["high"] == (21, 107, 247)
    assert SEVERITY_COLORS_BGR["medium"] == (61, 197, 255)
    assert SEVERITY_COLORS_BGR["low"] == (88, 167, 70)


def test_annotate_immutability():
    """Test that annotate does not mutate input image."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    image_copy = image.copy()

    detection = ProcessedDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        area_ratio=0.12,
        severity="high",
        details={},
    )

    _ = annotate(image, [detection])

    # Verify input is unchanged
    assert np.array_equal(image, image_copy)


def test_annotate_returns_new_array():
    """Test that annotate returns a new array."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    detection = ProcessedDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        area_ratio=0.12,
        severity="high",
        details={},
    )

    result = annotate(image, [detection])

    # Different array objects
    assert result is not image
    # Different content (annotation added)
    assert not np.array_equal(result, image)


def test_annotate_empty_detections():
    """Test annotate with no detections."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    image_copy = image.copy()

    result = annotate(image, [])

    # Should return a copy even with no detections
    assert np.array_equal(result, image_copy)
    assert result is not image


def test_annotate_single_detection():
    """Test annotate with single detection."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    detection = ProcessedDetection(
        defect_class="corrosion",
        confidence=0.8,
        bbox=(0.1, 0.2, 0.3, 0.4),
        area_ratio=0.12,
        severity="high",
        details={},
    )

    result = annotate(image, [detection])

    # Check that result has changes (annotation)
    assert result.shape == image.shape
    assert not np.array_equal(result, image)


def test_annotate_multiple_detections():
    """Test annotate with multiple detections."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    detections = [
        ProcessedDetection(
            defect_class="corrosion",
            confidence=0.8,
            bbox=(0.1, 0.2, 0.3, 0.4),
            area_ratio=0.12,
            severity="high",
            details={},
        ),
        ProcessedDetection(
            defect_class="crack",
            confidence=0.5,
            bbox=(0.5, 0.5, 0.2, 0.1),
            area_ratio=0.02,
            severity="medium",
            details={},
        ),
    ]

    result = annotate(image, detections)

    assert result.shape == image.shape
    assert not np.array_equal(result, image)


def test_annotate_all_severities():
    """Test annotate with all severity levels."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    severities = ["critical", "high", "medium", "low"]
    detections = [
        ProcessedDetection(
            defect_class="test",
            confidence=0.8,
            bbox=(0.1 + i * 0.2, 0.1, 0.1, 0.1),
            area_ratio=0.01,
            severity=sev,
            details={},
        )
        for i, sev in enumerate(severities)
    ]

    result = annotate(image, detections)

    # Should have annotations for all severities
    assert result.shape == image.shape
    assert not np.array_equal(result, image)
