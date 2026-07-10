"""Asset repository (section 8)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import DuplicateExternalIdError
from app.models import Asset
from app.schemas import AssetCreate, AssetUpdate


class AssetRepository:
    """Asset data access repository."""

    def __init__(self, db: Session) -> None:
        """Initialize with database session."""
        self.db = db

    def create(self, data: AssetCreate) -> Asset:
        """Create a new asset. Raises DuplicateExternalIdError if external_id exists."""
        if data.external_id:
            existing = self.db.scalar(
                select(Asset).where(Asset.external_id == data.external_id)
            )
            if existing:
                raise DuplicateExternalIdError(
                    f"Asset with external_id '{data.external_id}' already exists"
                )

        asset = Asset(
            name=data.name,
            asset_type=data.asset_type,
            location=data.location,
            description=data.description,
            external_id=data.external_id,
        )
        self.db.add(asset)
        self.db.flush()
        return asset

    def get(self, asset_id: str) -> Asset | None:
        """Get asset by ID."""
        return self.db.scalar(select(Asset).where(Asset.id == asset_id))

    def get_by_external_id(self, external_id: str) -> Asset | None:
        """Get asset by external_id."""
        return self.db.scalar(select(Asset).where(Asset.external_id == external_id))

    def list(
        self,
        page: int,
        page_size: int,
        asset_type: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Asset], int]:
        """List assets with pagination and optional filters."""
        query = select(Asset)

        if asset_type:
            query = query.where(Asset.asset_type == asset_type)

        if search:
            query = query.where(Asset.name.ilike(f"%{search}%"))

        # Get all matching items for total count
        all_items = self.db.scalars(query).all()
        total = len(all_items)

        # Apply pagination
        items = self.db.scalars(
            query.offset((page - 1) * page_size).limit(page_size)
        ).all()

        return list(items), total

    def update(self, asset: Asset, data: AssetUpdate) -> Asset:
        """Update asset with new data."""
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(asset, key, value)
        self.db.flush()
        return asset

    def delete(self, asset: Asset) -> None:
        """Delete asset (cascades to inspections, media, detections, reports)."""
        self.db.delete(asset)
        self.db.flush()
