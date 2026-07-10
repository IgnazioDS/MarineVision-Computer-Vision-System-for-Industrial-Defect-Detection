#!/usr/bin/env python3
"""
MarineVision YOLO Training Script

Trains a YOLOv8 model on the defect detection dataset and exports best weights.
Ultralytics is imported lazily (inside main) to allow syntax checking without ML deps.

Usage:
    python training/train.py --data dataset.yaml --model yolov8n.pt --epochs 100
"""

import argparse
import logging
import shutil
import sys
from pathlib import Path


logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Configure logging for training."""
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
        ValueError: On invalid argument combination
    """
    data_path = Path(args.data)
    if not data_path.exists():
        raise ValueError(f"Dataset file not found: {args.data}")

    if args.epochs <= 0:
        raise ValueError(f"Epochs must be positive, got {args.epochs}")

    if args.batch <= 0:
        raise ValueError(f"Batch size must be positive, got {args.batch}")

    if args.imgsz <= 0:
        raise ValueError(f"Image size must be positive, got {args.imgsz}")


def train_model(
    data_path: str,
    model_name: str,
    epochs: int,
    batch: int,
    imgsz: int,
    device: str,
) -> Path:
    """
    Train YOLOv8 model using ultralytics.

    Args:
        data_path: Path to YOLO dataset.yaml
        model_name: Pre-trained model name (yolov8n.pt, etc.)
        epochs: Number of training epochs
        batch: Batch size
        imgsz: Image size for training
        device: GPU device ID or 'cpu'

    Returns:
        Path to best weights file from training

    Raises:
        RuntimeError: If training fails
    """
    try:
        from ultralytics import YOLO
    except ImportError as e:
        raise RuntimeError(
            "ultralytics not installed. Install with: pip install -r requirements-ml.txt"
        ) from e

    try:
        logger.info(f"Loading model: {model_name}")
        model = YOLO(model_name)

        logger.info(f"Starting training: {epochs} epochs, batch={batch}, imgsz={imgsz}")
        results = model.train(
            data=data_path,
            epochs=epochs,
            batch=batch,
            imgsz=imgsz,
            device=device,
            patience=10,  # Early stopping patience
            save=True,
            exist_ok=False,
        )

        # Best weights are stored in results.save_dir / 'weights' / 'best.pt'
        best_pt = Path(results.save_dir) / "weights" / "best.pt"
        if not best_pt.exists():
            raise RuntimeError(f"Best weights not found at {best_pt}")

        logger.info(f"Training completed. Best weights: {best_pt}")
        return best_pt

    except Exception as e:
        logger.exception("Training failed")
        raise RuntimeError(f"Training error: {e}") from e


def copy_weights(src: Path, dst: Path) -> None:
    """
    Copy best weights to output location.

    Args:
        src: Source weights file
        dst: Destination path

    Raises:
        RuntimeError: If copy fails
    """
    try:
        dst_path = Path(dst)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info(f"Copying weights: {src} -> {dst}")
        shutil.copy2(src, dst)
        logger.info(f"Weights saved to {dst}")
    except Exception as e:
        logger.exception("Failed to copy weights")
        raise RuntimeError(f"Copy error: {e}") from e


def main() -> int:
    """
    Main training entrypoint.

    Returns:
        Exit code (0 on success, 1 on failure)
    """
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Train YOLOv8 defect detector for MarineVision"
    )
    parser.add_argument(
        "--data",
        type=str,
        required=True,
        help="Path to YOLO dataset.yaml file",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n.pt",
        help="Pre-trained model name or path (default: yolov8n.pt)",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=100,
        help="Number of training epochs (default: 100)",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Image size for training (default: 640)",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=16,
        help="Batch size (default: 16)",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="0",
        help="GPU device ID or 'cpu' (default: 0)",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="ml/weights/marinevision.pt",
        help="Output path for best weights (default: ml/weights/marinevision.pt)",
    )

    args = parser.parse_args()

    try:
        validate_arguments(args)
        best_pt = train_model(
            data_path=args.data,
            model_name=args.model,
            epochs=args.epochs,
            batch=args.batch,
            imgsz=args.imgsz,
            device=args.device,
        )
        copy_weights(best_pt, args.out)
        logger.info("Training completed successfully")
        return 0

    except (ValueError, RuntimeError) as e:
        logger.error(f"Training failed: {e}")
        return 1
    except KeyboardInterrupt:
        logger.info("Training interrupted by user")
        return 1
    except Exception as e:
        logger.exception("Unexpected error during training")
        return 1


if __name__ == "__main__":
    sys.exit(main())
