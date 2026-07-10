"""Tests for configuration management."""

import pytest

from app.core.config import Settings, get_settings


def test_settings_defaults():
    """Test that Settings has correct default values."""
    settings = Settings()

    assert settings.database_url == "sqlite:///./data/marinevision.db"
    assert settings.data_dir == "./data"
    assert settings.detector_backend == "auto"
    assert settings.confidence_threshold == 0.35
    assert settings.video_sample_fps == 1.0
    assert settings.video_max_frames == 120
    assert settings.max_upload_mb == 100
    assert settings.api_key == ""
    assert settings.allow_external_fetch is False
    assert settings.dockyardos_api_url == ""
    assert settings.dockyardos_timeout_seconds == 10.0
    assert settings.cors_origins == "http://localhost:5173,http://localhost:3001"
    assert settings.rate_limit == "120/minute"
    assert settings.auto_create_tables is True


def test_settings_env_override(monkeypatch):
    """Test that environment variables override defaults."""
    monkeypatch.setenv("MARINEVISION_DATABASE_URL", "postgresql://localhost/test")
    monkeypatch.setenv("MARINEVISION_MAX_UPLOAD_MB", "200")
    monkeypatch.setenv("MARINEVISION_API_KEY", "test-key-123")
    monkeypatch.setenv("MARINEVISION_ALLOW_EXTERNAL_FETCH", "true")

    settings = Settings()

    assert settings.database_url == "postgresql://localhost/test"
    assert settings.max_upload_mb == 200
    assert settings.api_key == "test-key-123"
    assert settings.allow_external_fetch is True


def test_get_cors_origins_list():
    """Test CORS origins parsing."""
    settings = Settings(cors_origins="http://localhost:5173,http://localhost:3001")

    origins = settings.get_cors_origins_list()

    assert len(origins) == 2
    assert origins[0] == "http://localhost:5173"
    assert origins[1] == "http://localhost:3001"


def test_get_cors_origins_list_with_whitespace():
    """Test CORS origins parsing with whitespace."""
    settings = Settings(cors_origins="http://localhost:5173 , http://localhost:3001")

    origins = settings.get_cors_origins_list()

    assert len(origins) == 2
    assert origins[0] == "http://localhost:5173"
    assert origins[1] == "http://localhost:3001"


def test_get_cors_origins_list_empty_string():
    """Test CORS origins parsing with empty values."""
    settings = Settings(cors_origins="http://localhost:5173,,http://localhost:3001")

    origins = settings.get_cors_origins_list()

    assert len(origins) == 2
    assert origins[0] == "http://localhost:5173"
    assert origins[1] == "http://localhost:3001"


def test_get_settings_cached():
    """Test that get_settings returns cached instance."""
    get_settings.cache_clear()

    settings1 = get_settings()
    settings2 = get_settings()

    assert settings1 is settings2


def test_get_settings_cache_clear(monkeypatch):
    """Test that cache_clear updates settings."""
    get_settings.cache_clear()
    monkeypatch.setenv("MARINEVISION_API_KEY", "key1")

    settings1 = get_settings()
    assert settings1.api_key == "key1"

    get_settings.cache_clear()
    monkeypatch.setenv("MARINEVISION_API_KEY", "key2")

    settings2 = get_settings()
    assert settings2.api_key == "key2"
    assert settings1 is not settings2
