"""Tests for pydantic schemas."""

import pytest
from pydantic import ValidationError

from app.schemas import (
    AssetCreate,
    AssetUpdate,
    DetectionOut,
    InspectionOut,
    IntegrationInspectionIn,
    MediaOut,
    ReportCreate,
)


class TestAssetCreate:
    """Tests for AssetCreate schema."""

    def test_valid_asset_create(self):
        """Test creating a valid asset."""
        data = AssetCreate(
            name="Test Asset",
            asset_type="vessel",
            external_id="ext-001",
        )
        assert data.name == "Test Asset"
        assert data.asset_type == "vessel"

    def test_asset_create_name_required(self):
        """Test that name is required."""
        with pytest.raises(ValidationError):
            AssetCreate(asset_type="vessel")

    def test_asset_create_name_length(self):
        """Test name length constraints."""
        with pytest.raises(ValidationError):
            AssetCreate(name="", asset_type="vessel")  # min_length=1

        with pytest.raises(ValidationError):
            AssetCreate(name="x" * 256, asset_type="vessel")  # max_length=255

    def test_asset_create_defaults(self):
        """Test default values."""
        data = AssetCreate(name="Test")
        assert data.asset_type == "other"
        assert data.location == ""
        assert data.external_id is None


class TestAssetUpdate:
    """Tests for AssetUpdate schema."""

    def test_asset_update_partial(self):
        """Test updating with partial data."""
        data = AssetUpdate(name="Updated")
        assert data.name == "Updated"
        assert data.asset_type is None

    def test_asset_update_all_none(self):
        """Test that all fields can be None."""
        data = AssetUpdate()
        assert data.name is None
        assert data.asset_type is None


class TestIntegrationInspectionIn:
    """Tests for IntegrationInspectionIn schema."""

    def test_valid_with_base64(self):
        """Test valid integration request with base64 image."""
        data = IntegrationInspectionIn(
            external_ref="ext-ref-001",
            image_base64="iVBORw0KGgo...",
        )
        assert data.external_ref == "ext-ref-001"
        assert data.image_base64 is not None
        assert data.image_url is None

    def test_valid_with_url(self):
        """Test valid integration request with image_url."""
        data = IntegrationInspectionIn(
            external_ref="ext-ref-002",
            image_url="http://example.com/image.jpg",
        )
        assert data.image_url is not None
        assert data.image_base64 is None

    def test_invalid_both_images(self):
        """Test that both image_base64 and image_url cannot be provided."""
        with pytest.raises(ValidationError) as exc_info:
            IntegrationInspectionIn(
                external_ref="ext-ref-003",
                image_base64="iVBORw0KGgo...",
                image_url="http://example.com/image.jpg",
            )
        assert "exactly one" in str(exc_info.value).lower()

    def test_invalid_no_images(self):
        """Test that at least one image source is required."""
        with pytest.raises(ValidationError) as exc_info:
            IntegrationInspectionIn(external_ref="ext-ref-004")
        assert "exactly one" in str(exc_info.value).lower()

    def test_integration_defaults(self):
        """Test default values."""
        data = IntegrationInspectionIn(
            external_ref="ext-ref-005",
            image_base64="iVBORw0KGgo...",
        )
        assert data.asset_type == "other"
        assert data.asset_external_id is None
        assert data.asset_name is None
        assert data.callback_url is None


class TestDetectionOut:
    """Tests for DetectionOut schema."""

    def test_valid_detection_out(self):
        """Test creating a detection output."""
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        data = DetectionOut(
            id="det-001",
            inspection_id="insp-001",
            media_id="media-001",
            defect_class="corrosion",
            confidence=0.85,
            severity="high",
            bbox_x=0.1,
            bbox_y=0.2,
            bbox_w=0.3,
            bbox_h=0.4,
            area_ratio=0.12,
            details={},
            created_at=now,
        )
        assert data.defect_class == "corrosion"
        assert data.confidence == 0.85


class TestMediaOut:
    """Tests for MediaOut schema."""

    def test_media_excludes_file_path(self):
        """Test that MediaOut does not include file_path."""
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        data = MediaOut(
            id="media-001",
            inspection_id="insp-001",
            kind="original",
            frame_index=None,
            width=1920,
            height=1080,
            created_at=now,
        )
        assert not hasattr(data, "file_path")
        assert data.width == 1920


class TestReportCreate:
    """Tests for ReportCreate schema."""

    def test_valid_report_create(self):
        """Test creating a report."""
        data = ReportCreate(format="html")
        assert data.format == "html"

    def test_report_format_required(self):
        """Test that format is required."""
        with pytest.raises(ValidationError):
            ReportCreate()
