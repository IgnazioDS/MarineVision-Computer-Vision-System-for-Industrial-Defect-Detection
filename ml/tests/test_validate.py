"""
Tests for ml/training/validate.py
"""

import argparse
from pathlib import Path

import pytest

# Import the module under test
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from training.validate import validate_arguments, setup_logging


class TestValidateArguments:
    """Tests for argument validation in validation script."""

    def test_valid_arguments(
        self, dummy_dataset_yaml: Path, dummy_weights_file: Path
    ) -> None:
        """Test that valid arguments pass validation."""
        args = argparse.Namespace(
            weights=str(dummy_weights_file),
            data=str(dummy_dataset_yaml),
        )
        # Should not raise
        validate_arguments(args)

    def test_missing_weights_file(self, dummy_dataset_yaml: Path) -> None:
        """Test error when weights file does not exist."""
        args = argparse.Namespace(
            weights="/nonexistent/weights.pt",
            data=str(dummy_dataset_yaml),
        )
        with pytest.raises(ValueError, match="Weights file not found"):
            validate_arguments(args)

    def test_missing_data_file(self, dummy_weights_file: Path) -> None:
        """Test error when data file does not exist."""
        args = argparse.Namespace(
            weights=str(dummy_weights_file),
            data="/nonexistent/dataset.yaml",
        )
        with pytest.raises(ValueError, match="Dataset file not found"):
            validate_arguments(args)


class TestSetupLogging:
    """Tests for logging setup in validation script."""

    def test_setup_logging_configures_handler(self) -> None:
        """Test that logging is configured."""
        # Should not raise
        setup_logging()
