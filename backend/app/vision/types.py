"""Vision engine type definitions."""

from dataclasses import dataclass, field
from typing import Any, Mapping

import numpy as np


@dataclass(frozen=True)
class VisionConfig:
    """Vision engine configuration."""

    backend: str = "auto"
    yolo_weights_path: str = "./ml/weights/marinevision.pt"
    confidence_threshold: float = 0.35
    video_sample_fps: float = 1.0
    video_max_frames: int = 120


@dataclass(frozen=True)
class RawDetection:
    """Raw detection output from a detector."""

    defect_class: str
    confidence: float  # 0..1
    bbox: tuple[float, float, float, float]  # normalized (x, y, w, h), top-left origin
    details: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ProcessedDetection:
    """Post-processed detection with severity."""

    defect_class: str
    confidence: float
    bbox: tuple[float, float, float, float]
    area_ratio: float  # bbox w*h (normalized)
    severity: str
    details: Mapping[str, object]


@dataclass(frozen=True)
class FrameOutput:
    """Output for a single frame."""

    frame_index: int | None  # None for single images
    width: int
    height: int
    detections: tuple[ProcessedDetection, ...]
    annotated_bgr: "np.ndarray"


@dataclass(frozen=True)
class EngineResult:
    """Result from the vision engine."""

    source_type: str  # "image" | "video"
    backend: str  # backend actually used
    frames: tuple[FrameOutput, ...]
