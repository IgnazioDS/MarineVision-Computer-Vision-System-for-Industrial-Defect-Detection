"""Integration tests for reports API."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.repositories import AssetRepository, InspectionRepository
from app.schemas import AssetCreate


def test_create_report_pending_inspection(client: TestClient, db_session: Session) -> None:
    """Test that creating a report for pending inspection returns 409."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test"))
    db_session.flush()

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.commit()

    response = client.post(
        f"/api/v1/inspections/{inspection.id}/reports",
        json={"format": "html"},
    )

    assert response.status_code == 409
    assert "completed" in response.json()["error"].lower()


def test_create_report_completed_html(client: TestClient, db_session: Session) -> None:
    """Test HTML report generation for completed inspection."""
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

    response = client.post(
        f"/api/v1/inspections/{inspection.id}/reports",
        json={"format": "html"},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["format"] == "html"
    # ReportOut deliberately excludes file_path (§7); clients fetch the file via
    # GET /reports/{id}/file. Assert the contract fields instead.
    assert data["inspection_id"] == inspection.id
    assert "id" in data and "created_at" in data


def test_create_report_completed_json(client: TestClient, db_session: Session) -> None:
    """Test JSON report generation."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test"))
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

    response = client.post(
        f"/api/v1/inspections/{inspection.id}/reports",
        json={"format": "json"},
    )

    assert response.status_code == 201
    assert response.json()["data"]["format"] == "json"


def test_create_report_completed_pdf(client: TestClient, db_session: Session) -> None:
    """Test PDF report generation."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test"))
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

    response = client.post(
        f"/api/v1/inspections/{inspection.id}/reports",
        json={"format": "pdf"},
    )

    assert response.status_code == 201
    assert response.json()["data"]["format"] == "pdf"


def test_list_reports_empty(client: TestClient) -> None:
    """Test listing reports when none exist."""
    response = client.get("/api/v1/reports/")
    assert response.status_code == 200
    data = response.json()
    assert data["data"] == []
    assert data["meta"]["total"] == 0


def test_list_reports_with_pagination(client: TestClient, db_session: Session) -> None:
    """Test listing reports with pagination."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test"))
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

    # Generate reports
    response = client.post(
        f"/api/v1/inspections/{inspection.id}/reports",
        json={"format": "html"},
    )
    assert response.status_code == 201

    # List reports
    response = client.get("/api/v1/reports/?page=1&page_size=20")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 1
    assert data["meta"]["total"] == 1


def test_get_report_file(client: TestClient, db_session: Session) -> None:
    """Test downloading a report file."""
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test"))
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

    # Generate report
    response = client.post(
        f"/api/v1/inspections/{inspection.id}/reports",
        json={"format": "json"},
    )
    assert response.status_code == 201
    report_id = response.json()["data"]["id"]

    # Download file
    response = client.get(f"/api/v1/reports/{report_id}/file")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
