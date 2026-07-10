"""Tests for SQLAlchemy models."""

from datetime import datetime, timezone

import pytest
from sqlalchemy.orm import Session

from app.models import Asset, Detection, Inspection, Media, Report


class TestAssetModel:
    """Tests for Asset model."""

    def test_asset_creation(self, db_session: Session):
        """Test creating an asset."""
        asset = Asset(
            name="Test Asset",
            asset_type="vessel",
            location="Dock 1",
            description="Test asset",
            external_id="test-001",
        )
        db_session.add(asset)
        db_session.commit()

        retrieved = db_session.query(Asset).filter_by(id=asset.id).first()
        assert retrieved is not None
        assert retrieved.name == "Test Asset"
        assert retrieved.asset_type == "vessel"

    def test_asset_defaults(self, db_session: Session):
        """Test asset default values."""
        asset = Asset(name="Test", asset_type="engine")
        db_session.add(asset)
        db_session.commit()

        retrieved = db_session.query(Asset).filter_by(id=asset.id).first()
        assert retrieved.location == ""
        assert retrieved.description == ""
        assert retrieved.external_id is None
        assert isinstance(retrieved.created_at, datetime)
        assert retrieved.created_at.tzinfo is not None

    def test_asset_external_id_unique(self, db_session: Session, sample_asset: Asset):
        """Test that external_id is unique."""
        asset = Asset(name="Another", asset_type="pump", external_id="test-asset-001")
        db_session.add(asset)
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()


class TestInspectionModel:
    """Tests for Inspection model."""

    def test_inspection_creation(self, db_session: Session, sample_asset: Asset):
        """Test creating an inspection."""
        inspection = Inspection(
            asset_id=sample_asset.id,
            title="Test Inspection",
            notes="Test notes",
            status="pending",
            source_type="image",
        )
        db_session.add(inspection)
        db_session.commit()

        retrieved = db_session.query(Inspection).filter_by(id=inspection.id).first()
        assert retrieved is not None
        assert retrieved.status == "pending"
        assert retrieved.source_type == "image"

    def test_inspection_defaults(self, db_session: Session, sample_asset: Asset):
        """Test inspection default values."""
        inspection = Inspection(
            asset_id=sample_asset.id,
            title="Test",
            status="pending",
            source_type="image",
        )
        db_session.add(inspection)
        db_session.commit()

        retrieved = db_session.query(Inspection).filter_by(id=inspection.id).first()
        assert retrieved.notes == ""
        assert retrieved.detector_backend == ""
        assert retrieved.error_message == ""
        assert retrieved.summary is None
        assert retrieved.started_at is None
        assert retrieved.completed_at is None

    def test_cascade_delete_inspection_deletes_media(
        self, db_session: Session, sample_inspection: Inspection, sample_media: Media
    ):
        """Test that deleting an inspection cascades to media."""
        media_id = sample_media.id
        inspection_id = sample_inspection.id

        db_session.delete(sample_inspection)
        db_session.commit()

        # Inspection should be deleted
        assert db_session.query(Inspection).filter_by(id=inspection_id).first() is None
        # Media should also be deleted (cascade)
        assert db_session.query(Media).filter_by(id=media_id).first() is None

    def test_cascade_delete_inspection_deletes_detections(
        self, db_session: Session, sample_inspection: Inspection, sample_detection: Detection
    ):
        """Test that deleting an inspection cascades to detections."""
        detection_id = sample_detection.id

        db_session.delete(sample_inspection)
        db_session.commit()

        # Detection should be deleted (cascade)
        assert db_session.query(Detection).filter_by(id=detection_id).first() is None


class TestMediaModel:
    """Tests for Media model."""

    def test_media_creation(self, db_session: Session, sample_inspection: Inspection):
        """Test creating media."""
        media = Media(
            inspection_id=sample_inspection.id,
            kind="original",
            file_path="uploads/test/image.jpg",
            width=1920,
            height=1080,
        )
        db_session.add(media)
        db_session.commit()

        retrieved = db_session.query(Media).filter_by(id=media.id).first()
        assert retrieved is not None
        assert retrieved.kind == "original"
        assert retrieved.width == 1920

    def test_media_frame_index(self, db_session: Session, sample_inspection: Inspection):
        """Test media with frame_index (for video)."""
        media = Media(
            inspection_id=sample_inspection.id,
            kind="frame",
            file_path="derived/test/frame_0000.jpg",
            width=1920,
            height=1080,
            frame_index=0,
        )
        db_session.add(media)
        db_session.commit()

        retrieved = db_session.query(Media).filter_by(id=media.id).first()
        assert retrieved.frame_index == 0


class TestDetectionModel:
    """Tests for Detection model."""

    def test_detection_creation(
        self, db_session: Session, sample_inspection: Inspection, sample_media: Media
    ):
        """Test creating a detection."""
        detection = Detection(
            inspection_id=sample_inspection.id,
            media_id=sample_media.id,
            defect_class="corrosion",
            confidence=0.85,
            severity="high",
            bbox_x=0.1,
            bbox_y=0.2,
            bbox_w=0.3,
            bbox_h=0.4,
            area_ratio=0.12,
        )
        db_session.add(detection)
        db_session.commit()

        retrieved = db_session.query(Detection).filter_by(id=detection.id).first()
        assert retrieved is not None
        assert retrieved.defect_class == "corrosion"
        assert retrieved.severity == "high"

    def test_detection_details_json(
        self, db_session: Session, sample_inspection: Inspection, sample_media: Media
    ):
        """Test detection details as JSON."""
        details = {"method": "classical", "confidence_original": 0.82}
        detection = Detection(
            inspection_id=sample_inspection.id,
            media_id=sample_media.id,
            defect_class="crack",
            confidence=0.75,
            severity="medium",
            bbox_x=0.2,
            bbox_y=0.3,
            bbox_w=0.25,
            bbox_h=0.35,
            area_ratio=0.0875,
            details=details,
        )
        db_session.add(detection)
        db_session.commit()

        retrieved = db_session.query(Detection).filter_by(id=detection.id).first()
        assert retrieved.details == details


class TestReportModel:
    """Tests for Report model."""

    def test_report_creation(self, db_session: Session, sample_inspection: Inspection):
        """Test creating a report."""
        report = Report(
            inspection_id=sample_inspection.id,
            format="html",
            file_path="reports/test/report.html",
        )
        db_session.add(report)
        db_session.commit()

        retrieved = db_session.query(Report).filter_by(id=report.id).first()
        assert retrieved is not None
        assert retrieved.format == "html"
        assert "report.html" in retrieved.file_path
