"""Integration tests for integration API."""

import base64
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import patch, MagicMock


def test_create_integration_inspection_no_api_key(client: TestClient) -> None:
    """Test that missing API key returns 503 when not configured."""
    response = client.post(
        "/api/v1/integration/inspections",
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_base64": base64.b64encode(b"fake").decode(),
        },
    )

    assert response.status_code == 503


def test_create_integration_inspection_invalid_api_key(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test that invalid API key returns 401."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    response = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "wrong-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_base64": base64.b64encode(b"fake").decode(),
        },
    )

    assert response.status_code == 401


def test_create_integration_inspection_success(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test successful integration inspection creation."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    response = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Test Asset",
            "asset_type": "engine",
            "image_base64": base64.b64encode(b"fake image").decode(),
        },
    )

    assert response.status_code == 202
    data = response.json()["data"]
    assert data["inspection_id"]
    assert data["external_ref"] == "ref-001"
    assert data["status"] == "pending"


def test_create_integration_inspection_duplicate_external_ref(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test that duplicate external_ref returns 409."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    # First call
    response1 = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_base64": base64.b64encode(b"fake").decode(),
        },
    )
    assert response1.status_code == 202

    # Duplicate call
    response2 = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_base64": base64.b64encode(b"more fake").decode(),
        },
    )

    assert response2.status_code == 409


def test_create_integration_inspection_invalid_image_source(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test that neither image_base64 nor image_url returns 422."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    response = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
        },
    )

    assert response.status_code == 422


def test_create_integration_inspection_url_not_allowed(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test that image_url returns 400 when allow_external_fetch is False."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    monkeypatch.setenv("MARINEVISION_ALLOW_EXTERNAL_FETCH", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()

    response = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_url": "http://example.com/image.jpg",
        },
    )

    assert response.status_code == 400


def test_create_integration_inspection_ssrf_rejection_loopback(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test that loopback URL is rejected with SSRF guard."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    monkeypatch.setenv("MARINEVISION_ALLOW_EXTERNAL_FETCH", "true")
    from app.core.config import get_settings
    get_settings.cache_clear()

    response = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_url": "http://127.0.0.1/image.jpg",
        },
    )

    assert response.status_code == 400
    assert "restricted" in response.json()["error"].lower() or "loopback" in response.json()["error"].lower()


def test_get_integration_inspection_not_found(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test that getting non-existent inspection returns 404."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    response = client.get(
        "/api/v1/integration/inspections/nonexistent",
        headers={"X-API-Key": "secret-key"},
    )

    assert response.status_code == 404


def test_get_integration_inspection_success(
    client: TestClient,
    monkeypatch,
) -> None:
    """Test successful inspection retrieval."""
    monkeypatch.setenv("MARINEVISION_API_KEY", "secret-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    # Create inspection
    response = client.post(
        "/api/v1/integration/inspections",
        headers={"X-API-Key": "secret-key"},
        json={
            "external_ref": "ref-001",
            "asset_name": "Asset",
            "image_base64": base64.b64encode(b"fake").decode(),
        },
    )
    assert response.status_code == 202

    # Get inspection
    response = client.get(
        "/api/v1/integration/inspections/ref-001",
        headers={"X-API-Key": "secret-key"},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["external_ref"] == "ref-001"
    assert data["status"] == "pending"
