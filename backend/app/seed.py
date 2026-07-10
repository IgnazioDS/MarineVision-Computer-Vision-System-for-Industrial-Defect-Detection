"""Idempotent seed module for canonical asset fleet (cross-linked with DockyardOS)."""

from dataclasses import dataclass
from typing import Final

from sqlalchemy.orm import Session

from app.models.enums import AssetType
from app.repositories.asset_repo import AssetRepository
from app.schemas.asset import AssetCreate


@dataclass(frozen=True)
class CanonicalAsset:
    """Immutable canonical asset specification."""

    external_id: str
    name: str
    asset_type: str
    location: str


# Canonical fleet matching DockyardOS sibling project (§11)
CANONICAL_ASSETS: Final[list[CanonicalAsset]] = [
    CanonicalAsset(
        external_id="engine-01",
        name="Main Diesel Engine #1",
        asset_type=AssetType.ENGINE,
        location="Engine Room A",
    ),
    CanonicalAsset(
        external_id="engine-02",
        name="Main Diesel Engine #2",
        asset_type=AssetType.ENGINE,
        location="Engine Room A",
    ),
    CanonicalAsset(
        external_id="pump-01",
        name="Seawater Cooling Pump",
        asset_type=AssetType.PUMP,
        location="Pump Bay 1",
    ),
    CanonicalAsset(
        external_id="gen-01",
        name="Auxiliary Generator",
        asset_type=AssetType.GENERATOR,
        location="Power Deck",
    ),
    CanonicalAsset(
        external_id="comp-01",
        name="Air Compressor Unit",
        asset_type=AssetType.OTHER,
        location="Workshop",
    ),
    CanonicalAsset(
        external_id="motor-01",
        name="Crane Hoist Motor",
        asset_type=AssetType.OTHER,
        location="Dock Crane 2",
    ),
    CanonicalAsset(
        external_id="hyd-01",
        name="Hydraulic Power Unit",
        asset_type=AssetType.OTHER,
        location="Dry Dock Gate",
    ),
    CanonicalAsset(
        external_id="hull-01",
        name="Bow Hull Section",
        asset_type=AssetType.HULL,
        location="Dry Dock 1",
    ),
    CanonicalAsset(
        external_id="crane-01",
        name="Quayside Gantry Crane",
        asset_type=AssetType.CRANE,
        location="Berth 4",
    ),
]


def seed_assets(db: Session) -> int:
    """Idempotent seeding of canonical asset fleet.

    For each canonical asset, skip if an asset with that external_id already exists;
    create otherwise.

    Args:
        db: Database session.

    Returns:
        Count of assets created (0 if all already exist).
    """
    repo = AssetRepository(db)
    created_count = 0

    for canonical in CANONICAL_ASSETS:
        # Check if already exists via external_id
        existing = repo.get_by_external_id(canonical.external_id)
        if existing:
            continue

        # Create new asset
        asset_create = AssetCreate(
            name=canonical.name,
            asset_type=canonical.asset_type,
            location=canonical.location,
            description="",
            external_id=canonical.external_id,
        )
        repo.create(asset_create)
        created_count += 1

    db.commit()
    return created_count
