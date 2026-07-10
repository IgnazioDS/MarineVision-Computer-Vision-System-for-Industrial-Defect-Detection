#!/usr/bin/env python3
"""
Generate a tiny synthetic YOLO dataset for testing MarineVision training pipeline.

Creates 24 small images (320x320) with synthetic defects and writes YOLO-format
labels. Covers at least 3 defect classes: corrosion (0), crack (1), leak (2).

Usage:
    python make_sample.py
"""

import random
from pathlib import Path
from typing import Any

import cv2
import numpy as np


# Canonical defect class mapping (must match ARCHITECTURE.md §5)
DEFECT_CLASSES = {
    0: "corrosion",
    1: "crack",
    2: "leak",
    3: "missing_bolt",
    4: "damaged_component",
    5: "cable_disorder",
    6: "safety_hazard",
    7: "surface_wear",
}

IMG_SIZE = 320
NUM_TRAIN = 12
NUM_VAL = 12


def create_base_image() -> np.ndarray:
    """Create a base industrial metal surface image."""
    img: np.ndarray = np.random.randint(80, 150, (IMG_SIZE, IMG_SIZE, 3), dtype=np.uint8)

    # Add some texture with noise
    noise: np.ndarray = np.random.randint(-20, 20, (IMG_SIZE, IMG_SIZE, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    return img


def draw_corrosion(img: np.ndarray) -> tuple[tuple[float, float, float, float], int]:
    """
    Draw a corrosion defect (rust/oxidation patch).

    Returns:
        (cx, cy, w, h) normalized coordinates and class_id
    """
    # Random position for the corrosion spot
    cx_norm: float = random.uniform(0.2, 0.8)
    cy_norm: float = random.uniform(0.2, 0.8)
    w_norm: float = random.uniform(0.15, 0.35)
    h_norm: float = random.uniform(0.15, 0.35)

    x: int = int(cx_norm * IMG_SIZE)
    y: int = int(cy_norm * IMG_SIZE)
    w: int = int(w_norm * IMG_SIZE)
    h: int = int(h_norm * IMG_SIZE)

    # Brown/orange rust colors
    center: tuple[int, int] = (x, y)
    axes: tuple[int, int] = (w // 2, h // 2)
    color: tuple[int, int, int] = (50, 100, 180)  # BGR: rust brown
    cv2.ellipse(img, center, axes, 0, 0, 360, color, -1)

    # Add darker spots for texture
    for _ in range(3):
        offset_x: int = random.randint(-w // 4, w // 4)
        offset_y: int = random.randint(-h // 4, h // 4)
        spot_center: tuple[int, int] = (x + offset_x, y + offset_y)
        spot_axes: tuple[int, int] = (w // 6, h // 6)
        spot_color: tuple[int, int, int] = (30, 60, 120)
        cv2.ellipse(img, spot_center, spot_axes, 0, 0, 360, spot_color, -1)

    return (cx_norm, cy_norm, w_norm, h_norm), 0


def draw_crack(img: np.ndarray) -> tuple[tuple[float, float, float, float], int]:
    """
    Draw a crack defect (fracture line).

    Returns:
        (cx, cy, w, h) normalized coordinates and class_id
    """
    # Random start and end points
    x1: int = random.randint(50, IMG_SIZE - 50)
    y1: int = random.randint(50, IMG_SIZE - 50)
    x2: int = random.randint(50, IMG_SIZE - 50)
    y2: int = random.randint(50, IMG_SIZE - 50)

    # Draw the crack line
    cv2.line(img, (x1, y1), (x2, y2), (40, 40, 40), 2)

    # Add some zigzag branches
    for _ in range(2):
        mx: int = (x1 + x2) // 2 + random.randint(-20, 20)
        my: int = (y1 + y2) // 2 + random.randint(-20, 20)
        cv2.line(img, (x1, y1), (mx, my), (50, 50, 50), 1)
        cv2.line(img, (x2, y2), (mx, my), (50, 50, 50), 1)

    # Bounding box of the crack
    min_x: int = min(x1, x2)
    max_x: int = max(x1, x2)
    min_y: int = min(y1, y2)
    max_y: int = max(y1, y2)

    cx_norm: float = (min_x + max_x) / 2.0 / IMG_SIZE
    cy_norm: float = (min_y + max_y) / 2.0 / IMG_SIZE
    w_norm: float = (max_x - min_x) / IMG_SIZE
    h_norm: float = (max_y - min_y) / IMG_SIZE

    # Clamp to valid range
    cx_norm = max(0.0, min(1.0, cx_norm))
    cy_norm = max(0.0, min(1.0, cy_norm))
    w_norm = max(0.05, min(1.0, w_norm))
    h_norm = max(0.05, min(1.0, h_norm))

    return (cx_norm, cy_norm, w_norm, h_norm), 1


def draw_leak(img: np.ndarray) -> tuple[tuple[float, float, float, float], int]:
    """
    Draw a leak defect (wet spot or drip pattern).

    Returns:
        (cx, cy, w, h) normalized coordinates and class_id
    """
    # Random position for the leak
    cx_norm: float = random.uniform(0.2, 0.8)
    cy_norm: float = random.uniform(0.2, 0.8)
    w_norm: float = random.uniform(0.1, 0.25)
    h_norm: float = random.uniform(0.15, 0.35)

    x: int = int(cx_norm * IMG_SIZE)
    y: int = int(cy_norm * IMG_SIZE)
    w: int = int(w_norm * IMG_SIZE)
    h: int = int(h_norm * IMG_SIZE)

    # Wet spot in blue-gray
    center: tuple[int, int] = (x, y)
    axes: tuple[int, int] = (w // 2, h // 2)
    color: tuple[int, int, int] = (120, 110, 90)  # BGR: wet gray
    cv2.ellipse(img, center, axes, 0, 0, 360, color, -1)

    # Add drip marks (vertical streaks)
    for _ in range(2):
        drip_x: int = x + random.randint(-w // 4, w // 4)
        drip_y1: int = y + h // 2
        drip_y2: int = drip_y1 + random.randint(20, 60)
        cv2.line(img, (drip_x, drip_y1), (drip_x, drip_y2), (110, 100, 80), 1)

    return (cx_norm, cy_norm, w_norm, h_norm), 2


def generate_image_with_labels() -> tuple[np.ndarray, list[tuple[int, float, float, float, float]]]:
    """
    Generate a single image with 1-2 random defects.

    Returns:
        (image array, list of (class_id, cx, cy, w, h) labels)
    """
    img: np.ndarray = create_base_image()
    labels: list[tuple[int, float, float, float, float]] = []

    # Randomly select 1-2 defect types
    num_defects: int = random.randint(1, 2)
    defect_types: list[int] = random.sample([0, 1, 2], min(num_defects, 3))

    for defect_type in defect_types:
        if defect_type == 0:
            bbox, class_id = draw_corrosion(img)
        elif defect_type == 1:
            bbox, class_id = draw_crack(img)
        else:  # defect_type == 2
            bbox, class_id = draw_leak(img)

        cx_norm, cy_norm, w_norm, h_norm = bbox
        labels.append((class_id, cx_norm, cy_norm, w_norm, h_norm))

    return img, labels


def main() -> None:
    """Generate synthetic dataset and write to disk."""
    # Determine repo root (this script is at ml/datasets/make_sample.py)
    script_dir: Path = Path(__file__).resolve().parent
    repo_root: Path = script_dir.parent.parent
    dataset_root: Path = script_dir / "sample"

    # Create directory structure
    images_train: Path = dataset_root / "images" / "train"
    images_val: Path = dataset_root / "images" / "val"
    labels_train: Path = dataset_root / "labels" / "train"
    labels_val: Path = dataset_root / "labels" / "val"

    for d in [images_train, images_val, labels_train, labels_val]:
        d.mkdir(parents=True, exist_ok=True)

    # Generate training images
    train_count: int = 0
    for i in range(NUM_TRAIN):
        img, labels = generate_image_with_labels()

        # Save image
        img_path: Path = images_train / f"train_{i:03d}.jpg"
        cv2.imwrite(str(img_path), img)
        train_count += 1

        # Save labels
        label_path: Path = labels_train / f"train_{i:03d}.txt"
        with open(label_path, "w") as f:
            for class_id, cx, cy, w, h in labels:
                f.write(f"{class_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}\n")

    # Generate validation images
    val_count: int = 0
    for i in range(NUM_VAL):
        img, labels = generate_image_with_labels()

        # Save image
        img_path = images_val / f"val_{i:03d}.jpg"
        cv2.imwrite(str(img_path), img)
        val_count += 1

        # Save labels
        label_path = labels_val / f"val_{i:03d}.txt"
        with open(label_path, "w") as f:
            for class_id, cx, cy, w, h in labels:
                f.write(f"{class_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}\n")

    # Print summary
    print(f"Dataset generation complete!")
    print(f"  Train split: {train_count} images, {train_count} label files")
    print(f"  Val split: {val_count} images, {val_count} label files")
    print(f"  Total: {train_count + val_count} images")
    print(f"  Location: {dataset_root}")
    print(f"\nDefect classes covered:")
    print(f"  0: corrosion")
    print(f"  1: crack")
    print(f"  2: leak")


if __name__ == "__main__":
    main()
