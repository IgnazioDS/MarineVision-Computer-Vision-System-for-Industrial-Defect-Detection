"""Report pydantic schemas (section 7)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReportCreate(BaseModel):
    """Create report request."""

    format: str = Field(..., description="html | pdf | json")


class ReportOut(BaseModel):
    """Report response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    inspection_id: str
    format: str
    created_at: datetime
