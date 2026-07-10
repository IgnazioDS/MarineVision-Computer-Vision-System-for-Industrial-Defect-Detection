"""Tests for backend registry."""

from unittest.mock import patch

import pytest

from app.vision.detectors.classical import ClassicalDetector
from app.vision.detectors.registry import resolve_backend
from app.vision.detectors.yolo import YoloDetector
from app.vision.errors import VisionError
from app.vision.types import VisionConfig


def test_resolve_backend_auto_classical():
    """Test auto resolution falls back to classical when YOLO unavailable."""
    config = VisionConfig(backend="auto")

    with patch.object(YoloDetector, "is_available", return_value=False):
        backend = resolve_backend(config)

    assert isinstance(backend, ClassicalDetector)
    assert backend.name == "classical"


def test_resolve_backend_auto_yolo():
    """Test auto resolution selects YOLO when available."""
    config = VisionConfig(backend="auto")

    with patch.object(YoloDetector, "is_available", return_value=True):
        backend = resolve_backend(config)

    assert isinstance(backend, YoloDetector)
    assert backend.name == "yolo"


def test_resolve_backend_explicit_classical():
    """Test explicit classical backend."""
    config = VisionConfig(backend="classical")
    backend = resolve_backend(config)

    assert isinstance(backend, ClassicalDetector)


def test_resolve_backend_explicit_yolo_available():
    """Test explicit YOLO backend when available."""
    config = VisionConfig(backend="yolo")

    with patch.object(YoloDetector, "is_available", return_value=True):
        backend = resolve_backend(config)

    assert isinstance(backend, YoloDetector)


def test_resolve_backend_explicit_yolo_unavailable():
    """Test explicit YOLO backend raises error when unavailable."""
    config = VisionConfig(backend="yolo")

    with patch.object(YoloDetector, "is_available", return_value=False):
        with pytest.raises(VisionError, match="YOLO backend requested but not available"):
            resolve_backend(config)


def test_resolve_backend_unknown():
    """Test unknown backend raises error."""
    config = VisionConfig(backend="unknown_backend")

    with pytest.raises(VisionError, match="Unknown backend"):
        resolve_backend(config)
