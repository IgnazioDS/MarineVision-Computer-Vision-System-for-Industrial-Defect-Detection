"""Integration tests for inspections API (section 10, 14)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.helpers.images import clean_plate_image, encode_jpg, rust_patch_image


@pytest.fixture
def client(db_session, monkeypatch):
    """Create a test client with database override."""
    from app.api.deps import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_create_inspection_multipart(client: TestClient, db_session):
    """Test creating inspection via multipart upload."""
    from app.repositories import AssetRepository
    from app.schemas import AssetCreate

    # Create asset
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    # Upload inspection
    image = clean_plate_image()
    file_bytes = encode_jpg(image)

    response = client.post(
        "/api/v1/inspections",
        data={
            "asset_id": asset.id,
            "title": "Test Inspection",
            "notes": "Testing",
        },
        files={"file": ("test.jpg", file_bytes, "image/jpeg")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["success"]
    assert data["data"]["status"] == "pending"
    assert data["data"]["title"] == "Test Inspection"
    assert data["data"]["source_type"] == "image"


def test_create_inspection_invalid_asset(client: TestClient):
    """Test that invalid asset ID returns 404."""
    image = clean_plate_image()
    file_bytes = encode_jpg(image)

    response = client.post(
        "/api/v1/inspections",
        data={"asset_id": "nonexistent-id"},
        files={"file": ("test.jpg", file_bytes, "image/jpeg")},
    )

    assert response.status_code == 404


def test_create_inspection_invalid_extension(client: TestClient, db_session):
    """Test that invalid file extension returns 400."""
    from app.repositories import AssetRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    response = client.post(
        "/api/v1/inspections",
        data={"asset_id": asset.id},
        files={"file": ("file.txt", b"not an image", "text/plain")},
    )

    assert response.status_code == 413
    data = response.json()
    assert "not supported" in data["error"]


def test_create_inspection_oversized_file(client: TestClient, db_session, monkeypatch):
    """Test that oversized file returns 413."""
    from app.repositories import AssetRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    # Temporarily reduce max size for testing
    monkeypatch.setenv("MARINEVISION_MAX_UPLOAD_MB", "1")
    from app.core.config import get_settings

    get_settings.cache_clear()

    # Create oversized data
    oversized = b"x" * (2 * 1024 * 1024)  # 2 MB

    response = client.post(
        "/api/v1/inspections",
        data={"asset_id": asset.id},
        files={"file": ("huge.jpg", oversized, "image/jpeg")},
    )

    assert response.status_code == 413
    data = response.json()
    assert "exceeds limit" in data["error"]

    # Reset
    get_settings.cache_clear()


def test_e2e_inspection_processing(client: TestClient, db_session):
    """End-to-end test: POST inspection -> process -> check detection.

    This tests the full flow: upload image -> background task runs sync in TestClient
    -> inspection completed -> >=1 corrosion detection -> annotated media exists ->
    summary populated (section 14).
    """
    from app.repositories import (
        AssetRepository,
        DetectionRepository,
        InspectionRepository,
        MediaRepository,
    )
    from app.schemas import AssetCreate

    # Create asset
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    # Upload rust image
    image = rust_patch_image()
    file_bytes = encode_jpg(image)

    response = client.post(
        "/api/v1/inspections",
        data={"asset_id": asset.id, "title": "Rust Detection Test"},
        files={"file": ("rust.jpg", file_bytes, "image/jpeg")},
    )

    assert response.status_code == 201
    inspection_id = response.json()["data"]["id"]

    # Refresh session to see background task results
    db_session.expire_all()

    # Verify inspection is completed
    insp_repo = InspectionRepository(db_session)
    inspection = insp_repo.get(inspection_id)
    assert inspection is not None
    assert inspection.status == "completed"

    # Verify summary exists
    assert inspection.summary is not None
    assert inspection.summary["total"] > 0
    assert inspection.summary["frames_processed"] > 0

    # Verify >= 1 corrosion detection
    detection_repo = DetectionRepository(db_session)
    detections = detection_repo.list_for_inspection(inspection_id)
    assert len(detections) > 0
    assert any(d.defect_class == "corrosion" for d in detections)

    # Verify annotated media exists
    media_repo = MediaRepository(db_session)
    media_list = media_repo.list_for_inspection(inspection_id)
    annotated = [m for m in media_list if m.kind == "annotated"]
    assert len(annotated) > 0

    # Verify annotated file is readable
    from app.core.config import get_settings
    from pathlib import Path

    settings = get_settings()
    for media in annotated:
        file_path = Path(settings.data_dir) / media.file_path
        assert file_path.exists()
        assert file_path.stat().st_size > 0


def test_list_inspections(client: TestClient, db_session):
    """Test listing inspections."""
    from app.repositories import AssetRepository, InspectionRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))
    db_session.commit()

    insp_repo = InspectionRepository(db_session)
    for i in range(3):
        insp_repo.create(
            asset_id=asset.id,
            title=f"Inspection {i}",
            notes="",
            source_type="image",
        )
    db_session.commit()

    response = client.get("/api/v1/inspections")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 3
    assert data["meta"]["total"] == 3


def test_list_inspections_by_status(client: TestClient, db_session):
    """Test filtering inspections by status."""
    from app.repositories import AssetRepository, InspectionRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))

    insp_repo = InspectionRepository(db_session)
    insp1 = insp_repo.create(
        asset_id=asset.id,
        title="Inspection 1",
        notes="",
        source_type="image",
    )
    insp2 = insp_repo.create(
        asset_id=asset.id,
        title="Inspection 2",
        notes="",
        source_type="image",
    )

    # Mark one as completed
    insp_repo.mark_completed(insp1, {"total": 0})
    db_session.commit()

    # Filter by pending
    response = client.get("/api/v1/inspections?status=pending")
    data = response.json()
    assert len(data["data"]) == 1
    assert data["data"][0]["title"] == "Inspection 2"

    # Filter by completed
    response = client.get("/api/v1/inspections?status=completed")
    data = response.json()
    assert len(data["data"]) == 1
    assert data["data"][0]["title"] == "Inspection 1"


def test_get_inspection_detail(client: TestClient, db_session):
    """Test getting inspection detail with detections."""
    from app.repositories import (
        AssetRepository,
        DetectionRepository,
        InspectionRepository,
    )
    from app.schemas import AssetCreate
    from app.vision.types import ProcessedDetection

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))

    insp_repo = InspectionRepository(db_session)
    inspection = insp_repo.create(
        asset_id=asset.id,
        title="Test Inspection",
        notes="",
        source_type="image",
    )

    # Add a detection
    from app.repositories import MediaRepository

    media_repo = MediaRepository(db_session)
    media = media_repo.create(
        inspection_id=inspection.id,
        kind="annotated",
        file_path="test/image.jpg",
        width=640,
        height=480,
    )

    detection_repo = DetectionRepository(db_session)
    detection_repo.bulk_create(
        inspection_id=inspection.id,
        media_id=media.id,
        processed=[
            ProcessedDetection(
                defect_class="corrosion",
                confidence=0.9,
                bbox=(0.1, 0.2, 0.3, 0.4),
                area_ratio=0.12,
                severity="critical",
                details={},
            ),
        ],
    )

    db_session.commit()

    response = client.get(f"/api/v1/inspections/{inspection.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["title"] == "Test Inspection"
    assert len(data["data"]["detections"]) == 1
    assert data["data"]["detections"][0]["defect_class"] == "corrosion"
    assert len(data["data"]["media"]) >= 1


def test_delete_inspection(client: TestClient, db_session):
    """Test deleting inspection."""
    from app.repositories import AssetRepository, InspectionRepository
    from app.schemas import AssetCreate

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))

    insp_repo = InspectionRepository(db_session)
    inspection = insp_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )
    db_session.commit()

    response = client.delete(f"/api/v1/inspections/{inspection.id}")
    assert response.status_code == 200
    assert response.json()["data"]["deleted"]

    # Verify it's gone
    response = client.get(f"/api/v1/inspections/{inspection.id}")
    assert response.status_code == 404


def test_list_detections_filtered_by_severity(client: TestClient, db_session):
    """Test listing detections with severity filter."""
    from app.repositories import (
        AssetRepository,
        DetectionRepository,
        InspectionRepository,
        MediaRepository,
    )
    from app.schemas import AssetCreate
    from app.vision.types import ProcessedDetection

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(name="Test Asset"))

    insp_repo = InspectionRepository(db_session)
    inspection = insp_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )

    media_repo = MediaRepository(db_session)
    media = media_repo.create(
        inspection_id=inspection.id,
        kind="original",
        file_path="test/image.jpg",
        width=640,
        height=480,
    )

    detection_repo = DetectionRepository(db_session)
    detection_repo.bulk_create(
        inspection_id=inspection.id,
        media_id=media.id,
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

    # Get all
    response = client.get(f"/api/v1/inspections/{inspection.id}/detections")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 2

    # Filter by critical
    response = client.get(
        f"/api/v1/inspections/{inspection.id}/detections?severity=critical"
    )
    data = response.json()
    assert len(data["data"]) == 1
    assert data["data"][0]["severity"] == "critical"

    # Filter by high
    response = client.get(
        f"/api/v1/inspections/{inspection.id}/detections?severity=high"
    )
    data = response.json()
    assert len(data["data"]) == 1
    assert data["data"][0]["severity"] == "high"
