"""Integration tests for assets API (section 10)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import AssetCreate


@pytest.fixture
def client(db_session, monkeypatch):
    """Create a test client with database override."""
    from app.api.deps import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_create_asset(client: TestClient):
    """Test creating an asset."""
    response = client.post(
        "/api/v1/assets",
        json={
            "name": "Engine #1",
            "asset_type": "engine",
            "location": "Port side",
            "description": "Main engine",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["success"]
    assert data["data"]["name"] == "Engine #1"
    assert data["data"]["asset_type"] == "engine"


def test_create_asset_duplicate_external_id(client: TestClient):
    """Test that duplicate external_id returns 409."""
    # Create first asset
    client.post(
        "/api/v1/assets",
        json={
            "name": "Asset 1",
            "external_id": "engine-01",
        },
    )

    # Try to create second with same external_id
    response = client.post(
        "/api/v1/assets",
        json={
            "name": "Asset 2",
            "external_id": "engine-01",
        },
    )

    assert response.status_code == 409
    data = response.json()
    assert not data["success"]
    assert "already exists" in data["error"]


def test_list_assets(client: TestClient):
    """Test listing assets."""
    # Create some assets
    for i in range(3):
        client.post(
            "/api/v1/assets",
            json={"name": f"Asset {i}"},
        )

    response = client.get("/api/v1/assets")

    assert response.status_code == 200
    data = response.json()
    assert data["success"]
    assert len(data["data"]) == 3
    assert data["meta"]["total"] == 3


def test_list_assets_pagination(client: TestClient):
    """Test asset listing with pagination."""
    # Create 5 assets
    for i in range(5):
        client.post(
            "/api/v1/assets",
            json={"name": f"Asset {i}"},
        )

    # Get first page (2 per page)
    response = client.get("/api/v1/assets?page=1&page_size=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 2
    assert data["meta"]["page"] == 1
    assert data["meta"]["total"] == 5

    # Get second page
    response = client.get("/api/v1/assets?page=2&page_size=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 2

    # Get third page
    response = client.get("/api/v1/assets?page=3&page_size=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 1


def test_list_assets_search(client: TestClient):
    """Test asset search filter."""
    # Create assets
    client.post("/api/v1/assets", json={"name": "Engine Alpha"})
    client.post("/api/v1/assets", json={"name": "Engine Beta"})
    client.post("/api/v1/assets", json={"name": "Pump Gamma"})

    # Search for "Engine"
    response = client.get("/api/v1/assets?search=Engine")
    data = response.json()
    assert len(data["data"]) == 2


def test_list_assets_type_filter(client: TestClient):
    """Test asset type filter."""
    client.post("/api/v1/assets", json={"name": "Engine", "asset_type": "engine"})
    client.post("/api/v1/assets", json={"name": "Pump", "asset_type": "pump"})
    client.post("/api/v1/assets", json={"name": "Engine 2", "asset_type": "engine"})

    response = client.get("/api/v1/assets?asset_type=engine")
    data = response.json()
    assert len(data["data"]) == 2


def test_get_asset(client: TestClient):
    """Test getting a single asset."""
    # Create asset
    create_response = client.post(
        "/api/v1/assets",
        json={"name": "Test Asset"},
    )
    asset_id = create_response.json()["data"]["id"]

    # Get it
    response = client.get(f"/api/v1/assets/{asset_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["name"] == "Test Asset"


def test_get_asset_not_found(client: TestClient):
    """Test getting non-existent asset returns 404."""
    response = client.get("/api/v1/assets/nonexistent-id")

    assert response.status_code == 404
    data = response.json()
    assert not data["success"]


def test_update_asset(client: TestClient):
    """Test updating an asset."""
    # Create asset
    create_response = client.post(
        "/api/v1/assets",
        json={"name": "Original Name"},
    )
    asset_id = create_response.json()["data"]["id"]

    # Update it
    response = client.patch(
        f"/api/v1/assets/{asset_id}",
        json={"name": "Updated Name", "location": "New location"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["data"]["name"] == "Updated Name"
    assert data["data"]["location"] == "New location"


def test_update_asset_not_found(client: TestClient):
    """Test updating non-existent asset returns 404."""
    response = client.patch(
        "/api/v1/assets/nonexistent-id",
        json={"name": "New Name"},
    )

    assert response.status_code == 404


def test_delete_asset(client: TestClient):
    """Test deleting an asset."""
    # Create asset
    create_response = client.post(
        "/api/v1/assets",
        json={"name": "Asset to Delete"},
    )
    asset_id = create_response.json()["data"]["id"]

    # Delete it
    response = client.delete(f"/api/v1/assets/{asset_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["data"]["deleted"]

    # Verify it's gone
    response = client.get(f"/api/v1/assets/{asset_id}")
    assert response.status_code == 404


def test_delete_asset_cascades_inspections(client: TestClient, db_session):
    """Test that deleting asset cascades to inspections and files."""
    from app.repositories import AssetRepository, InspectionRepository

    # Create asset via API
    create_response = client.post(
        "/api/v1/assets",
        json={"name": "Asset with Inspections"},
    )
    asset_id = create_response.json()["data"]["id"]

    # Create inspection via DB
    asset_repo = AssetRepository(db_session)
    asset = asset_repo.get(asset_id)
    insp_repo = InspectionRepository(db_session)
    insp = insp_repo.create(
        asset_id=asset.id,
        title="Test Inspection",
        notes="",
        source_type="image",
    )
    db_session.commit()
    # Capture the id as a plain string: after the cascade delete below the ORM
    # instance is gone, and touching insp.id would raise ObjectDeletedError.
    insp_id = insp.id

    # Verify inspection exists
    assert insp_repo.get(insp_id) is not None

    # Delete asset
    response = client.delete(f"/api/v1/assets/{asset_id}")
    assert response.status_code == 200

    # Verify inspection is gone (cascade)
    db_session.expire_all()
    assert insp_repo.get(insp_id) is None
