"""Unit tests for report service."""

import pytest
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models.enums import InspectionStatus
from app.repositories import InspectionRepository, AssetRepository
from app.schemas import AssetCreate
from app.services.report_service import ReportService


def test_generate_report_not_found(db_session: Session) -> None:
    """Test that generating a report for non-existent inspection raises NotFoundError."""
    service = ReportService(db_session)
    with pytest.raises(NotFoundError):
        service.generate_report("nonexistent-id", "html")


def test_generate_report_not_completed(db_session: Session) -> None:
    """Test that generating a report for pending inspection raises ConflictError."""
    # Create asset and inspection
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.flush()

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test Inspection",
        notes="",
        source_type="image",
    )
    db_session.flush()

    # Try to generate report while pending
    service = ReportService(db_session)
    with pytest.raises(ConflictError):
        service.generate_report(inspection.id, "html")


def test_generate_report_invalid_format(db_session: Session) -> None:
    """Test that invalid format raises ValueError."""
    # Create and complete an inspection
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.flush()

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.flush()

    summary = {
        "total": 0,
        "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        "by_class": {},
        "max_severity": None,
        "frames_processed": 1,
        "backend": "classical",
    }
    inspection_repo.mark_completed(inspection, summary)
    db_session.commit()

    # Try invalid format
    service = ReportService(db_session)
    with pytest.raises(ValueError):
        service.generate_report(inspection.id, "invalid_format")


def test_generate_report_html_minimal(db_session: Session) -> None:
    """Test HTML report generation with minimal data."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.flush()

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.flush()

    summary = {
        "total": 0,
        "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        "by_class": {},
        "max_severity": None,
        "frames_processed": 1,
        "backend": "classical",
    }
    inspection_repo.mark_completed(inspection, summary)
    db_session.commit()

    service = ReportService(db_session)
    report = service.generate_report(inspection.id, "html")

    assert report.id
    assert report.inspection_id == inspection.id
    assert report.format == "html"
    assert report.file_path.startswith("reports/")
    assert report.file_path.endswith(".html")


def test_generate_report_json(db_session: Session) -> None:
    """Test JSON report generation."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.flush()

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.flush()

    summary = {
        "total": 0,
        "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        "by_class": {},
        "max_severity": None,
        "frames_processed": 1,
        "backend": "classical",
    }
    inspection_repo.mark_completed(inspection, summary)
    db_session.commit()

    service = ReportService(db_session)
    report = service.generate_report(inspection.id, "json")

    assert report.format == "json"
    assert report.file_path.endswith(".json")


def test_generate_report_pdf(db_session: Session) -> None:
    """Test PDF report generation."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.flush()

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.flush()

    summary = {
        "total": 0,
        "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        "by_class": {},
        "max_severity": None,
        "frames_processed": 1,
        "backend": "classical",
    }
    inspection_repo.mark_completed(inspection, summary)
    db_session.commit()

    service = ReportService(db_session)
    report = service.generate_report(inspection.id, "pdf")

    assert report.format == "pdf"
    assert report.file_path.endswith(".pdf")
