"""Stats pydantic schemas (section 7, 10)."""

from pydantic import BaseModel


class InspectionPerDay(BaseModel):
    """Daily inspection count."""

    date: str
    count: int


class TopAsset(BaseModel):
    """Top asset by detection count."""

    asset_id: str
    asset_name: str
    detections: int
    critical: int


class StatsOverviewOut(BaseModel):
    """Stats overview response (section 10 shape)."""

    assets_total: int
    inspections_total: int
    detections_total: int
    inspections_by_status: dict[str, int]
    detections_by_severity: dict[str, int]
    detections_by_class: dict[str, int]
    inspections_per_day: list[InspectionPerDay]
    top_assets: list[TopAsset]
