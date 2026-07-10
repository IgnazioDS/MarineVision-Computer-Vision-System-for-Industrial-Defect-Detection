"""
Tests for ml/training/train.py
"""

import argparse
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Import the module under test
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from training.train import validate_arguments, copy_weights, setup_logging


class TestValidateArguments:
    """Tests for argument validation."""

    def test_valid_arguments(self, dummy_dataset_yaml: Path) -> None:
        """Test that valid arguments pass validation."""
        args = argparse.Namespace(
            data=str(dummy_dataset_yaml),
            epochs=100,
            batch=16,
            imgsz=640,
        )
        # Should not raise
        validate_arguments(args)

    def test_missing_data_file(self) -> None:
        """Test error when data file does not exist."""
        args = argparse.Namespace(
            data="/nonexistent/path/dataset.yaml",
            epochs=100,
            batch=16,
            imgsz=640,
        )
        with pytest.raises(ValueError, match="Dataset file not found"):
            validate_arguments(args)

    def test_invalid_epochs(self, dummy_dataset_yaml: Path) -> None:
        """Test error when epochs is invalid."""
        args = argparse.Namespace(
            data=str(dummy_dataset_yaml),
            epochs=-1,
            batch=16,
            imgsz=640,
        )
        with pytest.raises(ValueError, match="Epochs must be positive"):
            validate_arguments(args)

    def test_invalid_batch(self, dummy_dataset_yaml: Path) -> None:
        """Test error when batch size is invalid."""
        args = argparse.Namespace(
            data=str(dummy_dataset_yaml),
            epochs=100,
            batch=0,
            imgsz=640,
        )
        with pytest.raises(ValueError, match="Batch size must be positive"):
            validate_arguments(args)

    def test_invalid_imgsz(self, dummy_dataset_yaml: Path) -> None:
        """Test error when image size is invalid."""
        args = argparse.Namespace(
            data=str(dummy_dataset_yaml),
            epochs=100,
            batch=16,
            imgsz=-640,
        )
        with pytest.raises(ValueError, match="Image size must be positive"):
            validate_arguments(args)


class TestCopyWeights:
    """Tests for weight file copying."""

    def test_copy_weights_creates_parent_directory(self, tmp_ml_dir: Path) -> None:
        """Test that parent directory is created if needed."""
        src = tmp_ml_dir / "source" / "weights.pt"
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_bytes(b"test weights")

        dst = tmp_ml_dir / "dest" / "subdir" / "weights.pt"
        copy_weights(src, dst)

        assert dst.exists()
        assert dst.read_bytes() == b"test weights"

    def test_copy_weights_overwrites_existing(self, tmp_ml_dir: Path) -> None:
        """Test that existing weights file is overwritten."""
        src = tmp_ml_dir / "source.pt"
        src.write_bytes(b"new weights")

        dst = tmp_ml_dir / "dest.pt"
        dst.write_bytes(b"old weights")

        copy_weights(src, dst)

        assert dst.read_bytes() == b"new weights"

    def test_copy_weights_nonexistent_source(self, tmp_ml_dir: Path) -> None:
        """Test error when source file does not exist."""
        src = tmp_ml_dir / "nonexistent.pt"
        dst = tmp_ml_dir / "dest.pt"

        with pytest.raises(RuntimeError, match="Copy error"):
            copy_weights(src, dst)


class TestSetupLogging:
    """Tests for logging setup."""

    def test_setup_logging_configures_handler(self) -> None:
        """Test that logging is configured."""
        # Should not raise
        setup_logging()
