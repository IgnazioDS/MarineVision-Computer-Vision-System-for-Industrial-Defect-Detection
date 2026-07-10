"""Helper functions for generating synthetic test images."""

import io

import cv2
import numpy as np


def clean_plate_image(width: int = 640, height: int = 480) -> np.ndarray:
    """Generate a clean gray plate image (no defects)."""
    image = np.ones((height, width, 3), dtype=np.uint8) * 128
    return image


def rust_patch_image(width: int = 640, height: int = 480) -> np.ndarray:
    """Generate an image with a rust-colored blob for corrosion detection."""
    image = np.ones((height, width, 3), dtype=np.uint8) * 128  # Gray background
    
    # Add rust patch (brownish-orange color in BGR: ~(50, 100, 150))
    center_x, center_y = width // 2, height // 2
    radius = 50
    cv2.circle(image, (center_x, center_y), radius, (50, 100, 150), -1)
    
    return image


def cracked_plate_image(width: int = 640, height: int = 480) -> np.ndarray:
    """Generate an image with a thin dark line for crack detection."""
    image = np.ones((height, width, 3), dtype=np.uint8) * 200  # Light gray background
    
    # Draw a thin dark jagged line (crack)
    points = []
    for y in range(height // 3, 2 * height // 3, 20):
        x = width // 2 + np.random.randint(-10, 11)
        points.append([x, y])
    
    points = np.array(points, dtype=np.int32)
    cv2.polylines(image, [points], False, (30, 30, 30), 2)
    
    return image


def encode_jpg(image: np.ndarray) -> bytes:
    """Encode a numpy BGR image as JPEG bytes."""
    success, encoded = cv2.imencode(".jpg", image)
    if not success:
        raise ValueError("Failed to encode image to JPEG")
    return encoded.tobytes()


def encode_png(image: np.ndarray) -> bytes:
    """Encode a numpy BGR image as PNG bytes."""
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise ValueError("Failed to encode image to PNG")
    return encoded.tobytes()
