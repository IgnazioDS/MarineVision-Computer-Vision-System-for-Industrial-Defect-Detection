"""Tests for InspectionService (section 11)."""

import tempfile
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import InvalidUploadError
from app.models.enums import InspectionStatus
from app.repositories import InspectionRepository, MediaRepository
from app.services import InspectionService, StorageService
from tests.helpers.images import clean_plate_image, encode_jpg, rust_patch_image


@pytest.fixture
def storage(tmp_path):
    """Create a StorageService with temporary directory."""
    return StorageService(str(tmp_path))


def test_create_inspection_with_image(db_session: Session, tmp_data_dir: Path):
    """Test creating inspection with valid image."""
    # Create asset first
    from app.repositories import AssetRepository

    asset_repo = AssetRepository(db_session)
    from app.schemas import AssetCreate

    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    # Create inspection
    image = clean_plate_image()
    file_bytes = encode_jpg(image)

    inspection = InspectionService.create_inspection(
        db=db_session,
        asset_id=asset.id,
        filename="test.jpg",
        file_bytes=file_bytes,
        title="Test Inspection",
        notes="Test notes",
    )

    assert inspection.status == "pending"
    assert inspection.title == "Test Inspection"
    assert inspection.source_type == "image"
    assert inspection.asset_id == asset.id

    # Verify original media was created
    media_repo = MediaRepository(db_session)
    media_list = media_repo.list_for_inspection(inspection.id)
    assert len(media_list) == 1
    assert media_list[0].kind == "original"
    assert media_list[0].width > 0
    assert media_list[0].height > 0


def test_create_inspection_invalid_extension(db_session: Session, tmp_data_dir: Path):
    """Test that invalid file extension is rejected."""
    from app.repositories import AssetRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    with pytest.raises(InvalidUploadError, match="not supported"):
        InspectionService.create_inspection(
            db=db_session,
            asset_id=asset.id,
            filename="file.txt",
            file_bytes=b"not an image",
        )


def test_create_inspection_file_too_large(db_session: Session, tmp_data_dir: Path):
    """Test that oversized file is rejected."""
    from app.repositories import AssetRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    # Create oversized data (larger than default max_upload_mb)
    oversized_data = b"x" * (101 * 1024 * 1024)  # 101 MB

    with pytest.raises(InvalidUploadError, match="exceeds limit"):
        InspectionService.create_inspection(
            db=db_session,
            asset_id=asset.id,
            filename="huge.jpg",
            file_bytes=oversized_data,
        )


def test_create_inspection_default_title(db_session: Session, tmp_data_dir: Path):
    """Test that inspection title defaults to filename."""
    from app.repositories import AssetRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    image = clean_plate_image()
    file_bytes = encode_jpg(image)

    inspection = InspectionService.create_inspection(
        db=db_session,
        asset_id=asset.id,
        filename="myimage.jpg",
        file_bytes=file_bytes,
        title=None,  # No title provided
    )

    assert inspection.title == "myimage.jpg"


def test_build_summary_empty(storage: StorageService):
    """Test summary building with no detections."""
    from app.vision.types import EngineResult, FrameOutput

    # Create frame with no detections
    frame = FrameOutput(
        frame_index=None,
        width=640,
        height=480,
        detections=(),
        annotated_bgr=np.zeros((480, 640, 3), dtype=np.uint8),
    )

    result = EngineResult(
        source_type="image",
        backend="classical",
        frames=(frame,),
    )

    summary = InspectionService._build_summary(result.frames, result.backend)

    assert summary["total"] == 0
    assert summary["max_severity"] is None
    assert summary["by_severity"] == {"critical": 0, "high": 0, "medium": 0, "low": 0}
    assert summary["by_class"] == {}
    assert summary["frames_processed"] == 1
    assert summary["backend"] == "classical"


def test_build_summary_with_detections(storage: StorageService):
    """Test summary building with detections."""
    from app.vision.types import (
        EngineResult,
        FrameOutput,
        ProcessedDetection,
    )

    detections = (
        ProcessedDetection(
            defect_class="corrosion",
            confidence=0.9,
            bbox=(0.1, 0.2, 0.3, 0.4),
            area_ratio=0.12,
            severity="critical",
            details={},
        ),
        ProcessedDetection(
            defect_class="crack",
            confidence=0.7,
            bbox=(0.5, 0.5, 0.2, 0.3),
            area_ratio=0.06,
            severity="high",
            details={},
        ),
        ProcessedDetection(
            defect_class="corrosion",
            confidence=0.5,
            bbox=(0.2, 0.3, 0.1, 0.1),
            area_ratio=0.01,
            severity="low",
            details={},
        ),
    )

    frame = FrameOutput(
        frame_index=None,
        width=640,
        height=480,
        detections=detections,
        annotated_bgr=np.zeros((480, 640, 3), dtype=np.uint8),
    )

    summary = InspectionService._build_summary((frame,), "classical")

    assert summary["total"] == 3
    assert summary["max_severity"] == "critical"
    assert summary["by_severity"]["critical"] == 1
    assert summary["by_severity"]["high"] == 1
    assert summary["by_severity"]["medium"] == 0
    assert summary["by_severity"]["low"] == 1
    assert summary["by_class"]["corrosion"] == 2
    assert summary["by_class"]["crack"] == 1
    assert summary["frames_processed"] == 1


def test_build_summary_multiple_frames(storage: StorageService):
    """Test summary building across multiple frames."""
    from app.vision.types import (
        EngineResult,
        FrameOutput,
        ProcessedDetection,
    )

    frame1_dets = (
        ProcessedDetection(
            defect_class="corrosion",
            confidence=0.9,
            bbox=(0.1, 0.2, 0.3, 0.4),
            area_ratio=0.12,
            severity="critical",
            details={},
        ),
    )

    frame2_dets = (
        ProcessedDetection(
            defect_class="leak",
            confidence=0.8,
            bbox=(0.5, 0.5, 0.2, 0.3),
            area_ratio=0.06,
            severity="high",
            details={},
        ),
    )

    frame1 = FrameOutput(
        frame_index=0,
        width=640,
        height=480,
        detections=frame1_dets,
        annotated_bgr=np.zeros((480, 640, 3), dtype=np.uint8),
    )

    frame2 = FrameOutput(
        frame_index=1,
        width=640,
        height=480,
        detections=frame2_dets,
        annotated_bgr=np.zeros((480, 640, 3), dtype=np.uint8),
    )

    summary = InspectionService._build_summary((frame1, frame2), "yolo")

    assert summary["total"] == 2
    assert summary["max_severity"] == "critical"
    assert summary["by_severity"]["critical"] == 1
    assert summary["by_severity"]["high"] == 1
    assert summary["frames_processed"] == 2
    assert summary["by_class"]["corrosion"] == 1
    assert summary["by_class"]["leak"] == 1
