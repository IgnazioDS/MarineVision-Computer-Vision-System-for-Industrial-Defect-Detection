"""Unit tests for integration service."""

import base64
import pytest
from unittest.mock import patch, MagicMock

from sqlalchemy.orm import Session

from pydantic import ValidationError

from app.core.errors import ConflictError, InvalidUploadError
from app.repositories import InspectionRepository
from app.schemas import IntegrationInspectionIn
from app.services.integration_service import IntegrationService


def test_create_inspection_duplicate_external_ref(db_session: Session) -> None:
    """Test that duplicate external_ref raises ConflictError."""
    service = IntegrationService(db_session)

    # Create first inspection
    payload1 = IntegrationInspectionIn(
        external_ref="ref-001",
        asset_name="Asset 1",
        image_base64=base64.b64encode(b"fake image data").decode(),
    )
    service.create_inspection_from_integration(payload1)

    # Try to create duplicate
    payload2 = IntegrationInspectionIn(
        external_ref="ref-001",
        asset_name="Asset 2",
        image_base64=base64.b64encode(b"more fake data").decode(),
    )

    with pytest.raises(ConflictError):
        service.create_inspection_from_integration(payload2)


def test_create_inspection_invalid_image_source(db_session: Session) -> None:
    """Both image_base64 and image_url None must fail schema validation (§11)."""
    with pytest.raises(ValidationError):
        IntegrationInspectionIn(
            external_ref="ref-001",
            asset_name="Asset",
            image_base64=None,
            image_url=None,
        )


def test_create_inspection_no_asset_identifier(db_session: Session) -> None:
    """Test that missing asset_external_id and asset_name raises InvalidUploadError."""
    service = IntegrationService(db_session)

    payload = IntegrationInspectionIn(
        external_ref="ref-001",
        asset_external_id=None,
        asset_name=None,
        image_base64=base64.b64encode(b"fake").decode(),
    )

    with pytest.raises(InvalidUploadError):
        service.create_inspection_from_integration(payload)


def test_create_inspection_base64_success(db_session: Session) -> None:
    """Test successful inspection creation with base64 image."""
    service = IntegrationService(db_session)

    image_data = b"fake image data"
    payload = IntegrationInspectionIn(
        external_ref="ref-001",
        asset_name="Test Asset",
        asset_type="engine",
        image_base64=base64.b64encode(image_data).decode(),
    )

    result = service.create_inspection_from_integration(payload)

    assert result.inspection_id
    assert result.external_ref == "ref-001"
    assert result.status == "pending"
    assert result.summary is None


def test_create_inspection_url_not_allowed(db_session: Session, monkeypatch) -> None:
    """Test that image_url raises error when allow_external_fetch is False."""
    monkeypatch.setenv("MARINEVISION_ALLOW_EXTERNAL_FETCH", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()

    service = IntegrationService(db_session)

    payload = IntegrationInspectionIn(
        external_ref="ref-001",
        asset_name="Asset",
        image_url="http://example.com/image.jpg",
    )

    with pytest.raises(InvalidUploadError):
        service.create_inspection_from_integration(payload)


def test_get_inspection_by_external_ref_not_found(db_session: Session) -> None:
    """Test that getting non-existent inspection raises error."""
    service = IntegrationService(db_session)

    with pytest.raises(Exception):  # MarineVisionError
        service.get_inspection_by_external_ref("nonexistent")


def test_get_inspection_by_external_ref_found(db_session: Session) -> None:
    """Test successful inspection retrieval by external_ref."""
    service = IntegrationService(db_session)

    # Create inspection
    payload = IntegrationInspectionIn(
        external_ref="ref-001",
        asset_name="Asset",
        image_base64=base64.b64encode(b"fake").decode(),
    )
    created = service.create_inspection_from_integration(payload)

    # Retrieve by external_ref
    retrieved = service.get_inspection_by_external_ref("ref-001")

    assert retrieved.external_ref == "ref-001"
    assert retrieved.inspection_id == created.inspection_id
    assert retrieved.status == "pending"


def test_callback_url_ssrf_rejection_loopback(db_session: Session) -> None:
    """Test that callback URL with loopback IP is rejected."""
    service = IntegrationService(db_session)

    result = service.trigger_callback(
        "http://127.0.0.1:8000/callback",
        {"external_ref": "test"},
    )

    # SSRF guard should reject, best-effort returns False
    assert result is False


def test_callback_url_ssrf_rejection_private(db_session: Session) -> None:
    """Test that callback URL with private IP is rejected."""
    service = IntegrationService(db_session)

    result = service.trigger_callback(
        "http://192.168.1.1:8000/callback",
        {"external_ref": "test"},
    )

    assert result is False


def test_callback_url_ssrf_rejection_invalid_scheme(db_session: Session) -> None:
    """Test that callback URL with file:// scheme is rejected."""
    service = IntegrationService(db_session)

    result = service.trigger_callback(
        "file:///etc/passwd",
        {"external_ref": "test"},
    )

    assert result is False


@patch("app.services.integration_service.httpx.Client.post")
def test_callback_url_success(mock_post, db_session: Session) -> None:
    """Test successful callback trigger."""
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_post.return_value = mock_response

    service = IntegrationService(db_session)

    # Mock DNS resolution to return public IP
    with patch("socket.getaddrinfo") as mock_getaddr:
        mock_getaddr.return_value = [
            (2, 1, 6, "", ("8.8.8.8", 80))
        ]

        result = service.trigger_callback(
            "http://example.com/callback",
            {"external_ref": "test"},
        )

    assert result is True


def test_callback_no_url(db_session: Session) -> None:
    """Test that callback with empty URL succeeds (best-effort)."""
    service = IntegrationService(db_session)

    result = service.trigger_callback("", {"external_ref": "test"})

    assert result is True


def test_integration_persists_callback_url(db_session: Session) -> None:
    """The callback_url from the request is stored on the inspection (§11)."""
    service = IntegrationService(db_session)
    payload = IntegrationInspectionIn(
        external_ref="cb-ref-1",
        asset_name="Asset",
        image_base64=base64.b64encode(b"fake").decode(),
        callback_url="http://example.com/cb",
    )
    created = service.create_inspection_from_integration(payload)

    inspection = InspectionRepository(db_session).get(created.inspection_id)
    assert inspection is not None
    assert inspection.callback_url == "http://example.com/cb"


def test_call_inspection_callback_posts(monkeypatch) -> None:
    """call_inspection_callback POSTs the SSRF-checked payload on completion."""
    from app.services import integration_service as isvc

    captured: dict = {}

    class _Resp:
        def raise_for_status(self) -> None:
            pass

    class _Client:
        def __init__(self, **kwargs) -> None:
            captured["client_kwargs"] = kwargs

        def __enter__(self):
            return self

        def __exit__(self, *args) -> bool:
            return False

        def post(self, url, json):
            captured["url"] = url
            captured["json"] = json
            return _Resp()

    monkeypatch.setattr(isvc, "validate_url_ssrf", lambda url: None)
    monkeypatch.setattr(isvc.httpx, "Client", _Client)

    class _Insp:
        id = "insp-1"
        external_ref = "ref-9"
        callback_url = "http://example.com/cb"
        status = "completed"

    isvc.call_inspection_callback(_Insp(), {"total": 3, "max_severity": "high"})

    assert captured["url"] == "http://example.com/cb"
    assert captured["json"]["external_ref"] == "ref-9"
    assert captured["json"]["inspection_id"] == "insp-1"
    assert captured["json"]["status"] == "completed"
    assert captured["json"]["summary"] == {"total": 3, "max_severity": "high"}
    assert captured["client_kwargs"].get("follow_redirects") is False


def test_call_inspection_callback_skips_without_url(monkeypatch) -> None:
    """No callback (and no SSRF check) when the inspection has no callback_url."""
    from app.services import integration_service as isvc

    def _boom(url):  # pragma: no cover - must never be called
        raise AssertionError("validate_url_ssrf should not run without a callback_url")

    monkeypatch.setattr(isvc, "validate_url_ssrf", _boom)

    class _Insp:
        id = "insp-2"
        external_ref = "ref-10"
        callback_url = None
        status = "completed"

    # Should return early without raising.
    isvc.call_inspection_callback(_Insp(), {"total": 0})
