#!/usr/bin/env python3
"""
MarineVision YOLO Edge Export Script

Exports a trained YOLO model to ONNX format for edge device deployment.
Supports half-precision (float16) for reduced model size and faster inference.
Includes platform-specific deployment notes for TensorRT (Jetson) and NCNN (Raspberry Pi).

Ultralytics is imported lazily (inside main) to allow syntax checking without ML deps.

Usage:
    python export/export_edge.py --weights weights/marinevision.pt
    python export/export_edge.py --weights weights/marinevision.pt --half
"""

import argparse
import logging
import sys
from pathlib import Path


logger = logging.getLogger(__name__)


# Platform-specific deployment notes
TENSORRT_NOTES = """
================================================================================
DEPLOYMENT NOTES: NVIDIA Jetson (TensorRT)
================================================================================

1. Install TensorRT on Jetson device (usually pre-installed):
   sudo apt-get install tensorrt

2. Convert ONNX to TensorRT engine:
   trtexec --onnx=marinevision.onnx --saveEngine=marinevision.trt --int8

3. Update MarineVision backend configuration:
   export MARINEVISION_DETECTOR_BACKEND=yolo
   export MARINEVISION_YOLO_WEIGHTS_PATH=/path/to/marinevision.trt

4. Verify deployment:
   curl http://localhost:8001/healthz
   # Response should include: "backend": "yolo"

5. Performance tips:
   - Use --int8 flag for 4x model size reduction
   - Use --half flag in export for float16 ONNX
   - Monitor inference time in backend logs
   - Jetson Nano: ~200-300ms/frame (depends on model size)
   - Jetson AGX Orin: ~50-100ms/frame

Reference: https://docs.nvidia.com/deeplearning/tensorrt/developer-guide/

================================================================================
"""

NCNN_NOTES = """
================================================================================
DEPLOYMENT NOTES: Raspberry Pi (NCNN)
================================================================================

1. Install NCNN on Raspberry Pi:
   git clone https://github.com/Tencent/ncnn.git
   cd ncnn && mkdir build && cd build
   cmake .. -DCMAKE_TOOLCHAIN_FILE=../toolchains/armv7.toolchain.cmake
   make -j4 && sudo make install

2. Convert ONNX to NCNN model:
   onnx2ncnn marinevision.onnx marinevision.param marinevision.bin

3. Ensure files are present:
   - marinevision.param (model structure)
   - marinevision.bin (model weights)

4. Update MarineVision backend configuration:
   export MARINEVISION_DETECTOR_BACKEND=yolo
   export MARINEVISION_YOLO_WEIGHTS_PATH=/path/to/marinevision.param

5. Verify deployment:
   curl http://localhost:8001/healthz
   # Response should include: "backend": "yolo"

6. Performance tips:
   - Use --half flag in export for reduced model size
   - Pi Zero 2: ~2-3s/frame (lightweight model recommended)
   - Pi 4: ~500-1000ms/frame
   - Enable GPU acceleration if available (e.g., Coral TPU)

Reference: https://github.com/Tencent/ncnn

================================================================================
"""

CORML_NOTES = """
================================================================================
DEPLOYMENT NOTES: iOS/macOS (CoreML)
================================================================================

1. Convert ONNX to CoreML (requires macOS):
   pip install onnx-coreml
   convert_onnx_to_coreml.py --input-model-file marinevision.onnx \\
                             --output-model-file marinevision.mlmodel

2. Integrate into iOS app using CoreML framework:
   import CoreML

   let model = try! marinevision(configuration: MLModelConfiguration())
   let input = marinevisionInput(image: cgImage)
   let output = try! model.prediction(input: input)

3. Performance on iOS:
   - iPhone 15 Pro: ~100-200ms/frame
   - iPhone 14: ~200-400ms/frame
   - iPhone 13 Mini: ~400-600ms/frame

Reference: https://developer.apple.com/coreml/

================================================================================
"""


def setup_logging() -> None:
    """Configure logging for export."""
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


def export_onnx(
    weights_path: str,
    output_path: str,
    half_precision: bool = False,
) -> Path:
    """
    Export YOLO model to ONNX format.

    Args:
        weights_path: Path to model weights (.pt file)
        output_path: Destination path for ONNX model
        half_precision: If True, export as float16 (--half)

    Returns:
        Path to exported ONNX file

    Raises:
        RuntimeError: If export fails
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

        precision_str = "float16" if half_precision else "float32"
        logger.info(f"Exporting to ONNX ({precision_str})...")

        # Export to ONNX
        export_result = model.export(
            format="onnx",
            imgsz=640,
            half=half_precision,
            device=0,
        )

        # Export returns path to exported model
        onnx_path = Path(export_result)
        if not onnx_path.exists():
            raise RuntimeError(f"ONNX export failed: file not created")

        # Rename to desired output location if different
        if str(onnx_path) != output_path:
            output_path_obj = Path(output_path)
            output_path_obj.parent.mkdir(parents=True, exist_ok=True)
            onnx_path.rename(output_path_obj)
            onnx_path = output_path_obj

        logger.info(f"ONNX export successful: {onnx_path}")
        return onnx_path

    except Exception as e:
        logger.exception("ONNX export failed")
        raise RuntimeError(f"Export error: {e}") from e


def print_deployment_notes(half_precision: bool) -> None:
    """
    Print platform-specific deployment notes.

    Args:
        half_precision: If True, include notes about float16 benefits
    """
    print(TENSORRT_NOTES)
    print(NCNN_NOTES)
    print(CORML_NOTES)

    if half_precision:
        print("\n" + "=" * 80)
        print("HALF-PRECISION EXPORT SELECTED")
        print("=" * 80)
        print("Benefits of float16 (--half):")
        print("  • 50% smaller model size (~3MB → ~1.5MB for YOLOv8n)")
        print("  • 2x faster inference on compatible hardware (TensorRT, NCNN)")
        print("  • Reduced memory bandwidth requirements")
        print("  • Minimal accuracy loss (< 1% mAP)")
        print("\nCompatibility:")
        print("  ✓ NVIDIA Jetson: Full support with TensorRT")
        print("  ✓ Raspberry Pi: Supported via NCNN")
        print("  ✓ iOS/macOS: Supported via CoreML")
        print("=" * 80 + "\n")


def main() -> int:
    """
    Main export entrypoint.

    Returns:
        Exit code (0 on success, 1 on failure)
    """
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Export YOLOv8 model to ONNX for edge device deployment"
    )
    parser.add_argument(
        "--weights",
        type=str,
        required=True,
        help="Path to model weights (.pt file)",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="weights/marinevision.onnx",
        help="Output path for ONNX model (default: weights/marinevision.onnx)",
    )
    parser.add_argument(
        "--half",
        action="store_true",
        help="Export as float16 (half-precision) for smaller model size",
    )

    args = parser.parse_args()

    try:
        validate_arguments(args)
        onnx_path = export_onnx(
            weights_path=args.weights,
            output_path=args.out,
            half_precision=args.half,
        )
        logger.info(f"Export completed: {onnx_path}")
        print_deployment_notes(args.half)
        return 0

    except (ValueError, RuntimeError) as e:
        logger.error(f"Export failed: {e}")
        return 1
    except KeyboardInterrupt:
        logger.info("Export interrupted by user")
        return 1
    except Exception as e:
        logger.exception("Unexpected error during export")
        return 1


if __name__ == "__main__":
    sys.exit(main())
