"""Detection pydantic schemas (section 7)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DetectionOut(BaseModel):
    """Detection response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    inspection_id: str
    media_id: str
    defect_class: str
    confidence: float
    severity: str
    bbox_x: float
    bbox_y: float
    bbox_w: float
    bbox_h: float
    area_ratio: float
    details: dict
    created_at: datetime
