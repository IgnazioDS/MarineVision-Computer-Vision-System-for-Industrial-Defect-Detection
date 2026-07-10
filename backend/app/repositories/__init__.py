"""Repositories module - data access objects (section 8)."""

from app.repositories.asset_repo import AssetRepository
from app.repositories.detection_repo import DetectionRepository
from app.repositories.inspection_repo import InspectionRepository
from app.repositories.media_repo import MediaRepository
from app.repositories.report_repo import ReportRepository
from app.repositories.stats_repo import StatsRepository

__all__ = [
    "AssetRepository",
    "InspectionRepository",
    "MediaRepository",
    "DetectionRepository",
    "ReportRepository",
    "StatsRepository",
]
