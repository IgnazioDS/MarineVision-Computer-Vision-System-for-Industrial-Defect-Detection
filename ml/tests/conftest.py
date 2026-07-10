"""
ML Tests Configuration and Fixtures
"""

import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def tmp_ml_dir() -> Path:
    """Temporary directory for ML test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def dummy_dataset_yaml(tmp_ml_dir: Path) -> Path:
    """Create a dummy dataset.yaml for testing."""
    dataset_content = """
path: /tmp/dataset
train: images/train
val: images/val
test: images/test
nc: 8
names:
  0: corrosion
  1: crack
  2: leak
  3: missing_bolt
  4: damaged_component
  5: cable_disorder
  6: safety_hazard
  7: surface_wear
"""
    yaml_path = tmp_ml_dir / "dataset.yaml"
    yaml_path.write_text(dataset_content)
    return yaml_path


@pytest.fixture
def dummy_weights_file(tmp_ml_dir: Path) -> Path:
    """Create a dummy weights file for testing."""
    weights_path = tmp_ml_dir / "model.pt"
    weights_path.write_bytes(b"dummy weights")
    return weights_path
