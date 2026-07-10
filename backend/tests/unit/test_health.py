"""Tests for health check endpoint."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def health_client():
    """Create a test client without dependency overrides for health tests."""
    return TestClient(app)


def test_healthz_returns_200(health_client):
    """Test that /healthz returns 200 status."""
    response = health_client.get("/healthz")

    assert response.status_code == 200


def test_healthz_response_structure(health_client):
    """Test that /healthz response has correct structure."""
    response = health_client.get("/healthz")

    data = response.json()
    assert "status" in data
    assert "backend" in data
    assert "version" in data


def test_healthz_status_value(health_client):
    """Test that status field is 'ok'."""
    response = health_client.get("/healthz")

    data = response.json()
    assert data["status"] == "ok"


def test_healthz_backend_is_string(health_client):
    """Test that backend field is a string."""
    response = health_client.get("/healthz")

    data = response.json()
    assert isinstance(data["backend"], str)
    assert len(data["backend"]) > 0


def test_healthz_version_format(health_client):
    """Test that version field has correct format."""
    response = health_client.get("/healthz")

    data = response.json()
    assert data["version"] == "1.0.0"


def test_healthz_no_envelope(health_client):
    """Test that /healthz does not use the standard envelope format."""
    response = health_client.get("/healthz")

    data = response.json()
    assert "success" not in data
    assert "error" not in data
    assert "meta" not in data
