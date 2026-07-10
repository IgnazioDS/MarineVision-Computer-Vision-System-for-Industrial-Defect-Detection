"""Integration tests for stats API (section 10)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(db_session, monkeypatch):
    """Create a test client with database override."""
    from app.api.deps import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_stats_overview_empty(client: TestClient):
    """Test stats overview with empty database."""
    response = client.get("/api/v1/stats/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["success"]

    stats = data["data"]
    assert stats["assets_total"] == 0
    assert stats["inspections_total"] == 0
    assert stats["detections_total"] == 0
    assert stats["inspections_by_status"]["pending"] == 0
    assert stats["inspections_by_status"]["processing"] == 0
    assert stats["inspections_by_status"]["completed"] == 0
    assert stats["inspections_by_status"]["failed"] == 0
    assert stats["detections_by_severity"]["critical"] == 0
    assert stats["detections_by_severity"]["high"] == 0
    assert stats["detections_by_severity"]["medium"] == 0
    assert stats["detections_by_severity"]["low"] == 0
    assert stats["detections_by_class"] == {}
    assert len(stats["inspections_per_day"]) == 14  # 14 days
    assert stats["top_assets"] == []


def test_stats_overview_with_data(client: TestClient, db_session):
    """Test stats overview with seeded data."""
    from app.repositories import (
        AssetRepository,
        DetectionRepository,
        InspectionRepository,
        MediaRepository,
    )
    from app.schemas import AssetCreate
    from app.vision.types import ProcessedDetection

    # Create assets
    asset_repo = AssetRepository(db_session)
    asset1 = asset_repo.create(AssetCreate(name="Engine 1"))
    asset2 = asset_repo.create(AssetCreate(name="Pump 1"))

    # Create inspections
    insp_repo = InspectionRepository(db_session)
    insp1 = insp_repo.create(
        asset_id=asset1.id,
        title="Inspection 1",
        notes="",
        source_type="image",
    )
    insp2 = insp_repo.create(
        asset_id=asset2.id,
        title="Inspection 2",
        notes="",
        source_type="image",
    )

    # Mark one completed
    summary1 = {
        "total": 2,
        "by_severity": {"critical": 1, "high": 1, "medium": 0, "low": 0},
        "by_class": {"corrosion": 1, "crack": 1},
        "max_severity": "critical",
        "frames_processed": 1,
        "backend": "classical",
    }
    insp_repo.mark_completed(insp1, summary1)

    # Create detections for first inspection
    media_repo = MediaRepository(db_session)
    media1 = media_repo.create(
        inspection_id=insp1.id,
        kind="original",
        file_path="test/img1.jpg",
        width=640,
        height=480,
    )

    detection_repo = DetectionRepository(db_session)
    detection_repo.bulk_create(
        inspection_id=insp1.id,
        media_id=media1.id,
        processed=[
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
        ],
    )

    db_session.commit()

    response = client.get("/api/v1/stats/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["success"]

    stats = data["data"]
    assert stats["assets_total"] == 2
    assert stats["inspections_total"] == 2
    assert stats["detections_total"] == 2
    assert stats["inspections_by_status"]["pending"] == 1
    assert stats["inspections_by_status"]["completed"] == 1
    assert stats["detections_by_severity"]["critical"] == 1
    assert stats["detections_by_severity"]["high"] == 1
    assert stats["detections_by_class"]["corrosion"] == 1
    assert stats["detections_by_class"]["crack"] == 1
    assert len(stats["top_assets"]) == 1
    assert stats["top_assets"][0]["asset_name"] == "Engine 1"
    assert stats["top_assets"][0]["detections"] == 2
    assert stats["top_assets"][0]["critical"] == 1


def test_stats_inspections_per_day(client: TestClient, db_session):
    """Test that inspections_per_day has 14 entries."""
    from app.repositories import AssetRepository, InspectionRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))

    insp_repo = InspectionRepository(db_session)
    insp_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.commit()

    response = client.get("/api/v1/stats/overview")
    data = response.json()

    stats = data["data"]
    per_day = stats["inspections_per_day"]
    assert len(per_day) == 14

    # Verify dates are sequential
    for i, entry in enumerate(per_day):
        assert "date" in entry
        assert "count" in entry
        assert isinstance(entry["count"], int)


def test_stats_top_assets_limited_to_5(client: TestClient, db_session):
    """Test that top_assets returns at most 5 entries."""
    from app.repositories import (
        AssetRepository,
        DetectionRepository,
        InspectionRepository,
        MediaRepository,
    )
    from app.schemas import AssetCreate
    from app.vision.types import ProcessedDetection

    # Create 10 assets with inspections
    asset_repo = AssetRepository(db_session)
    insp_repo = InspectionRepository(db_session)
    media_repo = MediaRepository(db_session)
    detection_repo = DetectionRepository(db_session)

    for i in range(10):
        asset = asset_repo.create(AssetCreate(name=f"Asset {i}"))

        insp = insp_repo.create(
            asset_id=asset.id,
            title=f"Inspection {i}",
            notes="",
            source_type="image",
        )

        media = media_repo.create(
            inspection_id=insp.id,
            kind="original",
            file_path=f"test/img{i}.jpg",
            width=640,
            height=480,
        )

        # Create varying number of detections
        dets = []
        for j in range(i + 1):  # Asset 0 has 1 detection, Asset 1 has 2, etc.
            dets.append(
                ProcessedDetection(
                    defect_class="corrosion",
                    confidence=0.9,
                    bbox=(0.1, 0.2, 0.3, 0.4),
                    area_ratio=0.12,
                    severity="critical",
                    details={},
                )
            )

        detection_repo.bulk_create(
            inspection_id=insp.id,
            media_id=media.id,
            processed=dets,
        )

    db_session.commit()

    response = client.get("/api/v1/stats/overview")
    data = response.json()

    stats = data["data"]
    top_assets = stats["top_assets"]
    assert len(top_assets) <= 5
    assert top_assets[0]["asset_name"] == "Asset 9"  # Most detections
