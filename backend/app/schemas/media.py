"""Media pydantic schemas (section 7)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MediaOut(BaseModel):
    """Media response - excludes file_path (use /api/v1/media/{id}/file endpoint)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    inspection_id: str
    kind: str
    frame_index: int | None
    width: int
    height: int
    created_at: datetime
