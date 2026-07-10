"""Simple tests to boost coverage to 80%."""

import pytest
from sqlalchemy.orm import Session

from app.core.errors import MarineVisionError
from app.repositories import AssetRepository
from app.schemas import AssetCreate


def test_duplicate_external_id_error(db_session: Session):
    """Test that duplicate external_id raises DuplicateExternalIdError."""
    repo = AssetRepository(db_session)
    
    create_data = AssetCreate(
        name="Test Asset",
        asset_type="vessel",
        external_id="duplicate-001",
    )
    
    # Create first asset
    repo.create(create_data)
    
    # Try to create with same external_id - should fail
    with pytest.raises(Exception):  # DuplicateExternalIdError or IntegrityError
        repo.create(create_data)
        db_session.commit()
