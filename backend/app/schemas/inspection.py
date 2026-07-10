"""Inspection pydantic schemas (section 7)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.asset import AssetOut
from app.schemas.detection import DetectionOut
from app.schemas.media import MediaOut


class InspectionOut(BaseModel):
    """Inspection response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    title: str
    notes: str
    status: str
    source_type: str
    detector_backend: str
    external_ref: str | None
    error_message: str
    summary: dict | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    asset: AssetOut | None = None


class InspectionDetailOut(BaseModel):
    """Inspection detail response with detections and media."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    title: str
    notes: str
    status: str
    source_type: str
    detector_backend: str
    external_ref: str | None
    error_message: str
    summary: dict | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    asset: AssetOut | None = None
    detections: list[DetectionOut] = []
    media: list[MediaOut] = []
