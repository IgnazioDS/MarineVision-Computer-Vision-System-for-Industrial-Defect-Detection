"""
Tests for ml/export/export_edge.py
"""

import argparse
from pathlib import Path

import pytest

# Import the module under test
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from export.export_edge import validate_arguments, setup_logging


class TestValidateArguments:
    """Tests for argument validation in export script."""

    def test_valid_arguments(self, dummy_weights_file: Path) -> None:
        """Test that valid arguments pass validation."""
        args = argparse.Namespace(
            weights=str(dummy_weights_file),
            out="output.onnx",
            half=False,
        )
        # Should not raise
        validate_arguments(args)

    def test_missing_weights_file(self) -> None:
        """Test error when weights file does not exist."""
        args = argparse.Namespace(
            weights="/nonexistent/weights.pt",
            out="output.onnx",
            half=False,
        )
        with pytest.raises(ValueError, match="Weights file not found"):
            validate_arguments(args)

    def test_half_precision_flag(self, dummy_weights_file: Path) -> None:
        """Test that half-precision flag is handled."""
        args = argparse.Namespace(
            weights=str(dummy_weights_file),
            out="output_fp16.onnx",
            half=True,
        )
        # Should not raise
        validate_arguments(args)


class TestSetupLogging:
    """Tests for logging setup in export script."""

    def test_setup_logging_configures_handler(self) -> None:
        """Test that logging is configured."""
        # Should not raise
        setup_logging()


class TestDeploymentNotes:
    """Tests for deployment notes output."""

    def test_tensorrt_notes_content(self) -> None:
        """Test that TensorRT notes are comprehensive."""
        from export.export_edge import TENSORRT_NOTES

        assert "Jetson" in TENSORRT_NOTES
        assert "TensorRT" in TENSORRT_NOTES
        assert "trtexec" in TENSORRT_NOTES

    def test_ncnn_notes_content(self) -> None:
        """Test that NCNN notes are comprehensive."""
        from export.export_edge import NCNN_NOTES

        assert "Raspberry Pi" in NCNN_NOTES
        assert "NCNN" in NCNN_NOTES
        assert "onnx2ncnn" in NCNN_NOTES

    def test_corml_notes_content(self) -> None:
        """Test that CoreML notes are comprehensive."""
        from export.export_edge import CORML_NOTES

        assert "iOS" in CORML_NOTES or "macOS" in CORML_NOTES
        assert "CoreML" in CORML_NOTES
