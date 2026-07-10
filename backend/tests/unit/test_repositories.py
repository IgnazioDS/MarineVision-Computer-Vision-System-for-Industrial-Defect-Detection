"""Tests for repository classes."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.core.errors import DuplicateExternalIdError
from app.models import Asset, Detection, Inspection, Media
from app.repositories import (
    AssetRepository,
    DetectionRepository,
    InspectionRepository,
    MediaRepository,
    StatsRepository,
)
from app.schemas import AssetCreate, AssetUpdate


class TestAssetRepository:
    """Tests for AssetRepository."""

    def test_create_asset(self, db_session: Session):
        """Test creating an asset."""
        repo = AssetRepository(db_session)
        data = AssetCreate(name="Test Asset", asset_type="vessel")
        asset = repo.create(data)

        assert asset.id is not None
        assert asset.name == "Test Asset"
        assert asset.asset_type == "vessel"

    def test_create_duplicate_external_id(
        self, db_session: Session, sample_asset: Asset
    ):
        """Test that duplicate external_id raises error."""
        repo = AssetRepository(db_session)
        data = AssetCreate(
            name="Another", asset_type="pump", external_id=sample_asset.external_id
        )
        with pytest.raises(DuplicateExternalIdError):
            repo.create(data)

    def test_get_asset(self, db_session: Session, sample_asset: Asset):
        """Test getting an asset."""
        repo = AssetRepository(db_session)
        asset = repo.get(sample_asset.id)
        assert asset is not None
        assert asset.name == sample_asset.name

    def test_get_nonexistent_asset(self, db_session: Session):
        """Test getting a non-existent asset."""
        repo = AssetRepository(db_session)
        asset = repo.get("nonexistent")
        assert asset is None

    def test_get_by_external_id(self, db_session: Session, sample_asset: Asset):
        """Test getting asset by external_id."""
        repo = AssetRepository(db_session)
        asset = repo.get_by_external_id(sample_asset.external_id)
        assert asset is not None
        assert asset.id == sample_asset.id

    def test_list_assets(self, db_session: Session, sample_asset: Asset):
        """Test listing assets."""
        # Create another asset
        repo = AssetRepository(db_session)
        data2 = AssetCreate(name="Another Asset", asset_type="engine")
        repo.create(data2)

        items, total = repo.list(page=1, page_size=10)
        assert total >= 2
        assert len(items) >= 2

    def test_list_with_search(self, db_session: Session, sample_asset: Asset):
        """Test list with search filter."""
        repo = AssetRepository(db_session)
        items, total = repo.list(page=1, page_size=10, search="Test")
        assert len(items) >= 1
        assert any(item.name == sample_asset.name for item in items)

    def test_list_with_asset_type_filter(self, db_session: Session, sample_asset: Asset):
        """Test list with asset_type filter."""
        repo = AssetRepository(db_session)
        items, total = repo.list(page=1, page_size=10, asset_type="vessel")
        assert any(item.asset_type == "vessel" for item in items)

    def test_update_asset(self, db_session: Session, sample_asset: Asset):
        """Test updating an asset."""
        repo = AssetRepository(db_session)
        update_data = AssetUpdate(name="Updated Name")
        updated = repo.update(sample_asset, update_data)
        assert updated.name == "Updated Name"

    def test_delete_asset(self, db_session: Session, sample_asset: Asset):
        """Test deleting an asset."""
        asset_id = sample_asset.id
        repo = AssetRepository(db_session)
        repo.delete(sample_asset)
        db_session.commit()

        retrieved = db_session.query(Asset).filter_by(id=asset_id).first()
        assert retrieved is None


class TestInspectionRepository:
    """Tests for InspectionRepository."""

    def test_create_inspection(self, db_session: Session, sample_asset: Asset):
        """Test creating an inspection."""
        repo = InspectionRepository(db_session)
        inspection = repo.create(
            asset_id=sample_asset.id,
            title="Test Inspection",
            notes="Test notes",
            source_type="image",
        )
        assert inspection.status == "pending"
        assert inspection.source_type == "image"

    def test_get_inspection(self, db_session: Session, sample_inspection: Inspection):
        """Test getting an inspection."""
        repo = InspectionRepository(db_session)
        inspection = repo.get(sample_inspection.id)
        assert inspection is not None
        assert inspection.title == sample_inspection.title

    def test_get_by_external_ref(self, db_session: Session, sample_asset: Asset):
        """Test getting inspection by external_ref."""
        repo = InspectionRepository(db_session)
        inspection = repo.create(
            asset_id=sample_asset.id,
            title="Test",
            notes="",
            source_type="image",
            external_ref="ext-ref-123",
        )
        retrieved = repo.get_by_external_ref("ext-ref-123")
        assert retrieved is not None
        assert retrieved.id == inspection.id

    def test_list_inspections(self, db_session: Session, sample_inspection: Inspection):
        """Test listing inspections."""
        repo = InspectionRepository(db_session)
        items, total = repo.list(page=1, page_size=10)
        assert total >= 1

    def test_list_with_status_filter(self, db_session: Session, sample_inspection: Inspection):
        """Test list with status filter."""
        repo = InspectionRepository(db_session)
        items, total = repo.list(page=1, page_size=10, status="pending")
        assert any(item.status == "pending" for item in items)

    def test_mark_processing(self, db_session: Session, sample_inspection: Inspection):
        """Test marking inspection as processing."""
        repo = InspectionRepository(db_session)
        repo.mark_processing(sample_inspection, "classical")
        db_session.refresh(sample_inspection)
        assert sample_inspection.status == "processing"
        assert sample_inspection.detector_backend == "classical"

    def test_mark_completed(self, db_session: Session, sample_inspection: Inspection):
        """Test marking inspection as completed."""
        repo = InspectionRepository(db_session)
        summary = {"total": 1, "by_severity": {"critical": 1, "high": 0, "medium": 0, "low": 0}}
        repo.mark_completed(sample_inspection, summary)
        db_session.refresh(sample_inspection)
        assert sample_inspection.status == "completed"
        assert sample_inspection.summary == summary

    def test_mark_failed(self, db_session: Session, sample_inspection: Inspection):
        """Test marking inspection as failed."""
        repo = InspectionRepository(db_session)
        repo.mark_failed(sample_inspection, "Test error")
        db_session.refresh(sample_inspection)
        assert sample_inspection.status == "failed"
        assert sample_inspection.error_message == "Test error"


class TestMediaRepository:
    """Tests for MediaRepository."""

    def test_create_media(self, db_session: Session, sample_inspection: Inspection):
        """Test creating media."""
        repo = MediaRepository(db_session)
        media = repo.create(
            inspection_id=sample_inspection.id,
            kind="original",
            file_path="uploads/test/image.jpg",
            width=1920,
            height=1080,
        )
        assert media.kind == "original"
        assert media.width == 1920

    def test_get_media(self, db_session: Session, sample_media: Media):
        """Test getting media."""
        repo = MediaRepository(db_session)
        media = repo.get(sample_media.id)
        assert media is not None
        assert media.kind == sample_media.kind

    def test_list_for_inspection(
        self, db_session: Session, sample_inspection: Inspection, sample_media: Media
    ):
        """Test listing media for an inspection."""
        repo = MediaRepository(db_session)
        items = repo.list_for_inspection(sample_inspection.id)
        assert len(items) >= 1
        assert sample_media.id in [m.id for m in items]


class TestDetectionRepository:
    """Tests for DetectionRepository."""

    def test_list_for_inspection(
        self, db_session: Session, sample_inspection: Inspection, sample_detection: Detection
    ):
        """Test listing detections for an inspection."""
        repo = DetectionRepository(db_session)
        items = repo.list_for_inspection(sample_inspection.id)
        assert len(items) >= 1
        assert sample_detection.id in [d.id for d in items]

    def test_list_with_severity_filter(
        self, db_session: Session, sample_inspection: Inspection, sample_detection: Detection
    ):
        """Test list with severity filter."""
        repo = DetectionRepository(db_session)
        items = repo.list_for_inspection(sample_inspection.id, severity="high")
        assert len(items) >= 1
        assert all(d.severity == "high" for d in items)


class TestStatsRepository:
    """Tests for StatsRepository."""

    def test_overview_structure(self, db_session: Session):
        """Test that overview returns correct structure."""
        repo = StatsRepository(db_session)
        stats = repo.overview()

        assert "assets_total" in stats
        assert "inspections_total" in stats
        assert "detections_total" in stats
        assert "inspections_by_status" in stats
        assert "detections_by_severity" in stats
        assert "detections_by_class" in stats
        assert "inspections_per_day" in stats
        assert "top_assets" in stats

    def test_overview_with_data(
        self,
        db_session: Session,
        sample_asset: Asset,
        sample_inspection: Inspection,
        sample_detection: Detection,
    ):
        """Test overview with sample data."""
        repo = StatsRepository(db_session)
        stats = repo.overview()

        assert stats["assets_total"] >= 1
        assert stats["inspections_total"] >= 1
        assert stats["detections_total"] >= 1
        assert stats["inspections_by_status"]["pending"] >= 1

    def test_inspections_per_day_fourteen_days(self, db_session: Session):
        """Test that inspections_per_day includes last 14 days."""
        repo = StatsRepository(db_session)
        stats = repo.overview()

        assert len(stats["inspections_per_day"]) == 14
