"""Asset pydantic schemas (section 7)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssetCreate(BaseModel):
    """Create asset request."""

    name: str = Field(..., min_length=1, max_length=255)
    asset_type: str = "other"
    location: str = ""
    description: str = ""
    external_id: str | None = None


class AssetUpdate(BaseModel):
    """Update asset request - at least one field required."""

    name: str | None = Field(None, min_length=1, max_length=255)
    asset_type: str | None = None
    location: str | None = None
    description: str | None = None
    external_id: str | None = None


class AssetOut(BaseModel):
    """Asset response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    asset_type: str
    location: str
    description: str
    external_id: str | None
    created_at: datetime
    updated_at: datetime
