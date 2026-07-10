"""Enums for MarineVision (section 5 - binding contract)."""

from enum import Enum


class Severity(str, Enum):
    """Defect severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# Ordering helper for severity filtering
SEVERITY_ORDER = {"critical": 3, "high": 2, "medium": 1, "low": 0}


class InspectionStatus(str, Enum):
    """Inspection processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SourceType(str, Enum):
    """Source media type."""

    IMAGE = "image"
    VIDEO = "video"


class MediaKind(str, Enum):
    """Media file classification."""

    ORIGINAL = "original"
    ANNOTATED = "annotated"
    FRAME = "frame"
    FRAME_ANNOTATED = "frame_annotated"


class ReportFormat(str, Enum):
    """Report output format."""

    HTML = "html"
    PDF = "pdf"
    JSON = "json"


class DefectClass(str, Enum):
    """Canonical defect classification (index order per dataset.yaml)."""

    CORROSION = "corrosion"  # 0
    CRACK = "crack"  # 1
    LEAK = "leak"  # 2
    MISSING_BOLT = "missing_bolt"  # 3
    DAMAGED_COMPONENT = "damaged_component"  # 4
    CABLE_DISORDER = "cable_disorder"  # 5
    SAFETY_HAZARD = "safety_hazard"  # 6
    SURFACE_WEAR = "surface_wear"  # 7


class AssetType(str, Enum):
    """Asset equipment classification."""

    VESSEL = "vessel"
    CRANE = "crane"
    PIPELINE = "pipeline"
    ENGINE = "engine"
    PUMP = "pump"
    GENERATOR = "generator"
    ELECTRICAL_PANEL = "electrical_panel"
    HULL = "hull"
    DECK_EQUIPMENT = "deck_equipment"
    OTHER = "other"
