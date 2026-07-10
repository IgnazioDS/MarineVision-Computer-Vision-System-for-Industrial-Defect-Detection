"""Pytest configuration and fixtures."""

import tempfile
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

import app.db.session as db_session_module
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import _enable_sqlite_foreign_keys, get_db
from app.main import app
from app.models import Asset, Inspection, Media, Detection


@pytest.fixture(autouse=True)
def _clear_dependency_overrides():
    """Guarantee no FastAPI dependency override leaks between tests.

    Some test modules define local ``client`` fixtures that set
    ``app.dependency_overrides`` without cleanup; a leaked override that closes
    over a torn-down session would corrupt later tests. Clearing after every
    test makes isolation independent of any single fixture's hygiene.
    """
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def tmp_data_dir() -> Path:
    """Create a temporary data directory for tests.

    Yields:
        Path to temporary directory.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def db_session(tmp_data_dir: Path, monkeypatch) -> Session:
    """Create a test database session with SQLite in-memory.

    Args:
        tmp_data_dir: Temporary directory fixture.
        monkeypatch: Pytest monkeypatch fixture.

    Yields:
        SQLAlchemy Session instance.
    """
    database_url = f"sqlite:///{tmp_data_dir}/test.db"
    monkeypatch.setenv("MARINEVISION_DATABASE_URL", database_url)
    monkeypatch.setenv("MARINEVISION_DATA_DIR", str(tmp_data_dir))
    get_settings.cache_clear()

    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)

    # Pin the app's engine resolver to THIS engine for the whole test, so that
    # request-path sessions AND background tasks (which open their own
    # SessionLocal via get_engine) deterministically share one database. This
    # avoids a lru_cache race where a background task from a prior test could
    # repopulate the global engine cache with the default (relative) database.
    monkeypatch.setattr(db_session_module, "get_engine", lambda: engine)

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_settings.cache_clear()


@pytest.fixture
def client(db_session: Session, monkeypatch) -> TestClient:
    """Create a FastAPI test client with database override.

    Args:
        db_session: Database session fixture.
        monkeypatch: Pytest monkeypatch fixture.

    Returns:
        TestClient instance.
    """
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    yield TestClient(app)

    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def sample_asset(db_session: Session) -> Asset:
    """Create a sample asset for testing.

    Args:
        db_session: Database session fixture.

    Returns:
        Asset instance.
    """
    asset = Asset(
        name="Test Asset",
        asset_type="vessel",
        location="Dock 1",
        description="Test asset",
        external_id="test-asset-001",
    )
    db_session.add(asset)
    db_session.commit()
    return asset


@pytest.fixture
def sample_inspection(db_session: Session, sample_asset: Asset) -> Inspection:
    """Create a sample inspection for testing.

    Args:
        db_session: Database session fixture.
        sample_asset: Asset fixture.

    Returns:
        Inspection instance.
    """
    inspection = Inspection(
        asset_id=sample_asset.id,
        title="Test Inspection",
        notes="Test notes",
        status="pending",
        source_type="image",
    )
    db_session.add(inspection)
    db_session.commit()
    return inspection


@pytest.fixture
def sample_media(db_session: Session, sample_inspection: Inspection) -> Media:
    """Create a sample media for testing.

    Args:
        db_session: Database session fixture.
        sample_inspection: Inspection fixture.

    Returns:
        Media instance.
    """
    media = Media(
        inspection_id=sample_inspection.id,
        kind="original",
        file_path="uploads/test/original.jpg",
        width=1920,
        height=1080,
        frame_index=None,
    )
    db_session.add(media)
    db_session.commit()
    return media


@pytest.fixture
def sample_detection(db_session: Session, sample_inspection: Inspection, sample_media: Media) -> Detection:
    """Create a sample detection for testing.

    Args:
        db_session: Database session fixture.
        sample_inspection: Inspection fixture.
        sample_media: Media fixture.

    Returns:
        Detection instance.
    """
    detection = Detection(
        inspection_id=sample_inspection.id,
        media_id=sample_media.id,
        defect_class="corrosion",
        confidence=0.85,
        severity="high",
        bbox_x=0.1,
        bbox_y=0.2,
        bbox_w=0.3,
        bbox_h=0.4,
        area_ratio=0.12,
        details={"method": "classical"},
    )
    db_session.add(detection)
    db_session.commit()
    return detection
