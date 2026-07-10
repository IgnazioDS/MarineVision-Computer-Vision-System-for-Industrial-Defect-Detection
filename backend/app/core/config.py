"""Application configuration from environment."""

import functools
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment override support."""

    database_url: str = "sqlite:///./data/marinevision.db"
    data_dir: str = "./data"
    detector_backend: str = "auto"
    yolo_weights_path: str = "./ml/weights/marinevision.pt"
    confidence_threshold: float = 0.35
    video_sample_fps: float = 1.0
    video_max_frames: int = 120
    max_upload_mb: int = 100
    api_key: str = ""
    allow_external_fetch: bool = False
    dockyardos_api_url: str = ""
    dockyardos_timeout_seconds: float = 10.0
    cors_origins: str = "http://localhost:5173,http://localhost:3001"
    rate_limit: str = "120/minute"
    auto_create_tables: bool = True
    seed_on_startup: bool = False

    class Config:
        """Pydantic config."""

        env_prefix = "MARINEVISION_"
        env_file = ".env"
        case_sensitive = False

    def get_cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def get_data_dir_path(self) -> Path:
        """Return data directory as a Path object."""
        return Path(self.data_dir).resolve()


@functools.lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
