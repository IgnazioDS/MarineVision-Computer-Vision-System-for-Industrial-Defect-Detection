"""Tests for idempotent asset seeding module."""

from sqlalchemy.orm import Session

from app.seed import CANONICAL_ASSETS, seed_assets
from app.repositories.asset_repo import AssetRepository


def test_seed_into_empty_db(db_session: Session) -> None:
    """Test seeding into an empty database creates all canonical assets."""
    # Verify database is empty
    repo = AssetRepository(db_session)
    assets, total = repo.list(page=1, page_size=100)
    assert len(assets) == 0
    assert total == 0

    # Seed the database
    created_count = seed_assets(db_session)

    # Verify all canonical assets were created
    assert created_count == len(CANONICAL_ASSETS)
    assets, total = repo.list(page=1, page_size=100)
    assert len(assets) == len(CANONICAL_ASSETS)
    assert total == len(CANONICAL_ASSETS)


def test_seed_is_idempotent(db_session: Session) -> None:
    """Test seeding twice is idempotent: second call creates 0 assets."""
    # Seed once
    first_count = seed_assets(db_session)
    assert first_count == len(CANONICAL_ASSETS)

    # Seed again
    second_count = seed_assets(db_session)
    assert second_count == 0

    # Verify total count remains the same
    repo = AssetRepository(db_session)
    assets, total = repo.list(page=1, page_size=100)
    assert total == len(CANONICAL_ASSETS)


def test_external_ids_are_set(db_session: Session) -> None:
    """Test that external_id values are set correctly."""
    seed_assets(db_session)

    repo = AssetRepository(db_session)
    assets, _ = repo.list(page=1, page_size=100)

    # Collect all external_ids
    external_ids = {asset.external_id for asset in assets if asset.external_id}

    # Verify all canonical external_ids are present
    canonical_external_ids = {asset.external_id for asset in CANONICAL_ASSETS}
    assert external_ids == canonical_external_ids

    # Verify each asset has its expected external_id
    for canonical in CANONICAL_ASSETS:
        asset = repo.get_by_external_id(canonical.external_id)
        assert asset is not None
        assert asset.name == canonical.name
        assert asset.asset_type == canonical.asset_type
        assert asset.location == canonical.location
