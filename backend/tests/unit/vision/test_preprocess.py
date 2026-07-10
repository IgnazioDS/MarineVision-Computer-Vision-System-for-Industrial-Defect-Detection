"""Tests for image preprocessing."""

import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.vision.errors import VisionError
from app.vision.preprocess import load_image_bgr, resize_max


def test_load_image_bgr_success(tmp_path):
    """Test successful image loading."""
    image = np.ones((480, 640, 3), dtype=np.uint8) * 128
    image_path = str(tmp_path / "test.jpg")
    cv2.imwrite(image_path, image)

    loaded = load_image_bgr(image_path)

    assert loaded.shape == (480, 640, 3)
    assert loaded.dtype == np.uint8


def test_load_image_bgr_nonexistent():
    """Test error on nonexistent file."""
    with pytest.raises(VisionError):
        load_image_bgr("/nonexistent/image.jpg")


def test_resize_max_no_resize_needed():
    """Test resize_max returns copy when no resize needed."""
    image = np.ones((480, 640, 3), dtype=np.uint8)
    resized = resize_max(image, max_side=1920)

    # Should return a copy even if no resize needed
    assert resized.shape == image.shape
    assert resized is not image


def test_resize_max_width_exceeds():
    """Test resize_max when width exceeds max_side."""
    image = np.ones((480, 2000, 3), dtype=np.uint8)
    resized = resize_max(image, max_side=1024)

    height, width = resized.shape[:2]
    assert width <= 1024
    assert height <= 1024
    # Aspect ratio should be preserved (accounting for integer rounding)
    assert abs(width / height - 2000 / 480) < 0.02


def test_resize_max_height_exceeds():
    """Test resize_max when height exceeds max_side."""
    image = np.ones((2000, 480, 3), dtype=np.uint8)
    resized = resize_max(image, max_side=1024)

    height, width = resized.shape[:2]
    assert width <= 1024
    assert height <= 1024
    # Aspect ratio should be preserved (accounting for integer rounding)
    assert abs(height / width - 2000 / 480) < 0.02


def test_resize_max_aspect_ratio():
    """Test resize_max preserves aspect ratio."""
    image = np.ones((300, 900, 3), dtype=np.uint8)
    original_aspect = 900 / 300

    resized = resize_max(image, max_side=600)

    height, width = resized.shape[:2]
    resized_aspect = width / height

    assert abs(resized_aspect - original_aspect) < 0.01


def test_resize_max_already_small():
    """Test resize_max on small image."""
    image = np.ones((100, 100, 3), dtype=np.uint8)
    resized = resize_max(image, max_side=500)

    assert resized.shape == image.shape
