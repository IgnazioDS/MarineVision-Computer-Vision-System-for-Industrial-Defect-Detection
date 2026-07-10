#!/usr/bin/env python3
"""
MarineVision YOLO Validation Script

Evaluates a trained model on the validation set and prints per-class mAP metrics.
Ultralytics is imported lazily (inside main) to allow syntax checking without ML deps.

Usage:
    python training/validate.py --weights weights/marinevision.pt --data dataset.yaml
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Configure logging for validation."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def validate_arguments(args: argparse.Namespace) -> None:
    """
    Validate command-line arguments.

    Args:
        args: Parsed arguments

    Raises:
        ValueError: On invalid arguments
    """
    weights_path = Path(args.weights)
    if not weights_path.exists():
        raise ValueError(f"Weights file not found: {args.weights}")

    data_path = Path(args.data)
    if not data_path.exists():
        raise ValueError(f"Dataset file not found: {args.data}")


def run_validation(weights_path: str, data_path: str, imgsz: int = 640) -> dict[str, Any]:
    """
    Run YOLO validation and return metrics.

    Args:
        weights_path: Path to model weights
        data_path: Path to dataset.yaml
        imgsz: Image size for validation (default: 640)

    Returns:
        Dictionary of validation metrics

    Raises:
        RuntimeError: If validation fails
    """
    try:
        from ultralytics import YOLO
    except ImportError as e:
        raise RuntimeError(
            "ultralytics not installed. Install with: pip install -r requirements-ml.txt"
        ) from e

    try:
        logger.info(f"Loading model: {weights_path}")
        model = YOLO(weights_path)

        logger.info(f"Running validation on {data_path}")
        metrics = model.val(data=data_path, imgsz=imgsz)

        return metrics

    except Exception as e:
        logger.exception("Validation failed")
        raise RuntimeError(f"Validation error: {e}") from e


def print_metrics_table(metrics: Any) -> None:
    """
    Print per-class mAP metrics in table format.

    Args:
        metrics: Validation metrics object from ultralytics
    """
    # Extract per-class mAP if available
    if not hasattr(metrics, "box"):
        logger.warning("No box metrics found in validation results")
        return

    box = metrics.box
    if not hasattr(box, "map_per_class"):
        logger.warning("No per-class mAP found")
        return

    # Class names from model
    class_names = (
        [
            "corrosion",
            "crack",
            "leak",
            "missing_bolt",
            "damaged_component",
            "cable_disorder",
            "safety_hazard",
            "surface_wear",
        ]
        if not hasattr(metrics, "names")
        else [metrics.names[i] for i in range(len(metrics.names))]
    )

    map_per_class = box.map_per_class
    print("\n" + "=" * 60)
    print("Per-Class mAP (mean Average Precision)")
    print("=" * 60)
    print(f"{'Class':<25} {'mAP@0.5':<15} {'mAP@0.5:0.95':<15}")
    print("-" * 60)

    for class_idx, class_name in enumerate(class_names):
        if class_idx < len(map_per_class):
            map_50 = map_per_class[class_idx]
            # mAP@0.5:0.95 typically accessed via different attribute
            mAP_label = f"{map_50:.4f}"
            print(f"{class_name:<25} {mAP_label:<15}")

    print("=" * 60)

    # Overall metrics
    if hasattr(box, "map50"):
        print(f"\nOverall mAP@0.5: {box.map50:.4f}")
    if hasattr(box, "map"):
        print(f"Overall mAP@0.5:0.95: {box.map:.4f}")

    print()


def main() -> int:
    """
    Main validation entrypoint.

    Returns:
        Exit code (0 on success, 1 on failure)
    """
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Validate YOLOv8 defect detector for MarineVision"
    )
    parser.add_argument(
        "--weights",
        type=str,
        required=True,
        help="Path to model weights (.pt file)",
    )
    parser.add_argument(
        "--data",
        type=str,
        required=True,
        help="Path to YOLO dataset.yaml file",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Image size for validation (default: 640)",
    )

    args = parser.parse_args()

    try:
        validate_arguments(args)
        metrics = run_validation(
            weights_path=args.weights,
            data_path=args.data,
            imgsz=args.imgsz,
        )
        print_metrics_table(metrics)
        logger.info("Validation completed successfully")
        return 0

    except (ValueError, RuntimeError) as e:
        logger.error(f"Validation failed: {e}")
        return 1
    except KeyboardInterrupt:
        logger.info("Validation interrupted by user")
        return 1
    except Exception as e:
        logger.exception("Unexpected error during validation")
        return 1


if __name__ == "__main__":
    sys.exit(main())
