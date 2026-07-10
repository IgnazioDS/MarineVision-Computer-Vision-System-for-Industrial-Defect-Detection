"""Health check endpoint."""

import logging
from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/healthz")
def healthz() -> JSONResponse:
    """Health check endpoint - returns backend detector status.

    Returns:
        JSON response with status, backend name, and version.
        Always returns 200 even if vision module is unavailable.
    """
    backend_name = "unknown"

    try:
        settings = get_settings()
        from app.vision.detectors.registry import resolve_backend
        from app.vision.types import VisionConfig

        config = VisionConfig(
            backend=settings.detector_backend,
            yolo_weights_path=settings.yolo_weights_path,
            confidence_threshold=settings.confidence_threshold,
            video_sample_fps=settings.video_sample_fps,
            video_max_frames=settings.video_max_frames,
        )
        backend = resolve_backend(config)
        backend_name = backend.name
    except Exception as e:
        logger.warning(f"Vision backend resolution failed: {e}")

    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "backend": backend_name,
            "version": "1.0.0",
        },
    )
