"""Integration pydantic schemas (section 7, 11)."""

from pydantic import BaseModel, Field, model_validator


class IntegrationInspectionIn(BaseModel):
    """Integration inspection ingestion request (section 11)."""

    external_ref: str = Field(..., min_length=1, max_length=128)
    asset_external_id: str | None = None
    asset_name: str | None = None
    asset_type: str = "other"
    image_base64: str | None = None
    image_url: str | None = None
    callback_url: str | None = None

    @model_validator(mode="after")
    def exactly_one_image_source(self) -> "IntegrationInspectionIn":
        """Exactly one of image_base64 or image_url must be provided."""
        has_base64 = self.image_base64 is not None
        has_url = self.image_url is not None
        if not (has_base64 ^ has_url):  # XOR: exactly one must be true
            raise ValueError("exactly one of image_base64 or image_url must be provided")
        return self


class IntegrationInspectionOut(BaseModel):
    """Integration inspection response."""

    inspection_id: str
    external_ref: str
    status: str
    summary: dict | None = None
