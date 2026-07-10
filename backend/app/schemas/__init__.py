"""Schemas module - exports all pydantic models (section 7)."""

from app.schemas.asset import AssetCreate, AssetOut, AssetUpdate
from app.schemas.detection import DetectionOut
from app.schemas.inspection import InspectionDetailOut, InspectionOut
from app.schemas.integration import IntegrationInspectionIn, IntegrationInspectionOut
from app.schemas.media import MediaOut
from app.schemas.report import ReportCreate, ReportOut
from app.schemas.stats import StatsOverviewOut

__all__ = [
    "AssetCreate",
    "AssetUpdate",
    "AssetOut",
    "InspectionOut",
    "InspectionDetailOut",
    "DetectionOut",
    "MediaOut",
    "ReportOut",
    "ReportCreate",
    "StatsOverviewOut",
    "IntegrationInspectionIn",
    "IntegrationInspectionOut",
]
