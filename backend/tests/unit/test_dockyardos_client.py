"""Unit tests for DockyardOS client."""

import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session

from app.repositories import AssetRepository, InspectionRepository
from app.schemas import AssetCreate
from app.services.dockyardos_client import DockyardOSClient


def test_push_ticket_skipped_no_url(db_session: Session, monkeypatch) -> None:
    """Test that ticket push is skipped when api_url is empty."""
    monkeypatch.setenv("MARINEVISION_DOCKYARDOS_API_URL", "")
    from app.core.config import get_settings
    get_settings.cache_clear()

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(
        name="Test",
        external_id="test-01",
    ))

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )

    summary = {"max_severity": "critical"}

    client = DockyardOSClient()
    result = client.push_ticket_for_inspection(inspection, asset, summary)

    assert result is False


def test_push_ticket_skipped_no_external_id(db_session: Session, monkeypatch) -> None:
    """Test that ticket push is skipped when asset has no external_id."""
    monkeypatch.setenv("MARINEVISION_DOCKYARDOS_API_URL", "http://localhost:8000")
    from app.core.config import get_settings
    get_settings.cache_clear()

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(
        name="Test",
        external_id=None,
    ))

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )

    summary = {"max_severity": "critical"}

    client = DockyardOSClient()
    result = client.push_ticket_for_inspection(inspection, asset, summary)

    assert result is False


def test_push_ticket_skipped_low_severity(db_session: Session, monkeypatch) -> None:
    """Test that ticket push is skipped for low/medium severity."""
    monkeypatch.setenv("MARINEVISION_DOCKYARDOS_API_URL", "http://localhost:8000")
    from app.core.config import get_settings
    get_settings.cache_clear()

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(
        name="Test",
        external_id="test-01",
    ))

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )

    summary = {"max_severity": "low"}

    client = DockyardOSClient()
    result = client.push_ticket_for_inspection(inspection, asset, summary)

    assert result is False


@patch("app.services.dockyardos_client.httpx.Client.post")
def test_push_ticket_success(mock_post, db_session: Session, monkeypatch) -> None:
    """Test successful ticket push."""
    monkeypatch.setenv("MARINEVISION_DOCKYARDOS_API_URL", "http://localhost:8000")
    from app.core.config import get_settings
    get_settings.cache_clear()

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_post.return_value = mock_response

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(
        name="TestAsset",
        external_id="test-01",
    ))

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test Inspection",
        notes="",
        source_type="image",
    )

    summary = {
        "max_severity": "critical",
        "total": 1,
        "by_severity": {"critical": 1, "high": 0, "medium": 0, "low": 0},
        "by_class": {"corrosion": 1},
    }

    client = DockyardOSClient()
    result = client.push_ticket_for_inspection(inspection, asset, summary)

    assert result is True
    assert mock_post.called
    call_args = mock_post.call_args
    assert "http://localhost:8000/api/v1/tickets" in str(call_args)


@patch("app.services.dockyardos_client.httpx.Client.post")
def test_push_ticket_failure(mock_post, db_session: Session, monkeypatch) -> None:
    """Test failed ticket push returns False."""
    monkeypatch.setenv("MARINEVISION_DOCKYARDOS_API_URL", "http://localhost:8000")
    from app.core.config import get_settings
    get_settings.cache_clear()

    import httpx
    mock_post.side_effect = httpx.HTTPError("Connection failed")

    asset_repo = AssetRepository(db_session)
    asset = asset_repo.create(AssetCreate(
        name="TestAsset",
        external_id="test-01",
    ))

    inspection_repo = InspectionRepository(db_session)
    inspection = inspection_repo.create(
        asset_id=asset.id,
        title="Test",
        notes="",
        source_type="image",
    )

    summary = {"max_severity": "critical"}

    client = DockyardOSClient()
    result = client.push_ticket_for_inspection(inspection, asset, summary)

    assert result is False
