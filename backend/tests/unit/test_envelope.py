"""Tests for response envelope functions."""

import json

import pytest

from app.core.envelope import fail, ok


def test_ok_default():
    """Test ok() with default parameters."""
    response = ok()

    assert response.status_code == 200
    body = json.loads(response.body)
    assert body["success"] is True
    assert body["data"] is None
    assert body["error"] is None
    assert body["meta"] is None


def test_ok_with_data():
    """Test ok() with data payload."""
    data = {"id": "123", "name": "test"}
    response = ok(data=data)

    assert response.status_code == 200
    body = json.loads(response.body)
    assert body["success"] is True
    assert body["data"] == data
    assert body["error"] is None


def test_ok_with_meta():
    """Test ok() with metadata."""
    data = [1, 2, 3]
    meta = {"total": 3, "page": 1}
    response = ok(data=data, meta=meta)

    assert response.status_code == 200
    body = json.loads(response.body)
    assert body["success"] is True
    assert body["data"] == data
    assert body["meta"] == meta


def test_ok_with_custom_status():
    """Test ok() with custom status code."""
    response = ok(data={"id": "1"}, status_code=201)

    assert response.status_code == 201
    body = json.loads(response.body)
    assert body["success"] is True


def test_fail_default():
    """Test fail() with default parameters."""
    response = fail("Something went wrong")

    assert response.status_code == 400
    body = json.loads(response.body)
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"] == "Something went wrong"
    assert body["meta"] is None


def test_fail_with_status_code():
    """Test fail() with custom status code."""
    response = fail("Not found", status_code=404)

    assert response.status_code == 404
    body = json.loads(response.body)
    assert body["success"] is False
    assert body["error"] == "Not found"


def test_fail_404():
    """Test fail() for 404 error."""
    response = fail("Resource not found", status_code=404)

    assert response.status_code == 404
    body = json.loads(response.body)
    assert body["error"] == "Resource not found"


def test_fail_409():
    """Test fail() for 409 conflict error."""
    response = fail("Duplicate entry", status_code=409)

    assert response.status_code == 409
    body = json.loads(response.body)
    assert body["error"] == "Duplicate entry"


def test_fail_422():
    """Test fail() for 422 validation error."""
    response = fail("Validation error", status_code=422)

    assert response.status_code == 422
    body = json.loads(response.body)
    assert body["error"] == "Validation error"


def test_fail_429():
    """Test fail() for 429 rate limit error."""
    response = fail("Rate limit exceeded", status_code=429)

    assert response.status_code == 429
    body = json.loads(response.body)
    assert body["error"] == "Rate limit exceeded"


def test_ok_response_structure():
    """Test that ok() response has correct structure."""
    response = ok(data={"test": "value"}, meta={"page": 1})

    body = json.loads(response.body)
    assert set(body.keys()) == {"success", "data", "error", "meta"}


def test_fail_response_structure():
    """Test that fail() response has correct structure."""
    response = fail("Error message")

    body = json.loads(response.body)
    assert set(body.keys()) == {"success", "data", "error", "meta"}
