"""Tests for StorageService (section 11)."""

import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.core.errors import MarineVisionError
from app.services import StorageService


@pytest.fixture
def storage(tmp_path):
    """Create a StorageService with temporary directory."""
    return StorageService(str(tmp_path))


def test_save_bytes(storage: StorageService):
    """Test saving bytes to file."""
    rel_path = "uploads/test/data.bin"
    data = b"test content"

    result = storage.save_bytes(rel_path, data)

    assert result == rel_path
    abs_path = storage.absolute(rel_path)
    assert abs_path.read_bytes() == data


def test_save_image_bgr(storage: StorageService):
    """Test saving BGR image with cv2."""
    rel_path = "derived/test/image.jpg"
    image = np.ones((100, 100, 3), dtype=np.uint8) * 128

    result = storage.save_image_bgr(rel_path, image)

    assert result == rel_path
    abs_path = storage.absolute(rel_path)
    assert abs_path.exists()

    # Verify image can be read back
    loaded = cv2.imread(str(abs_path))
    assert loaded is not None
    assert loaded.shape == (100, 100, 3)


def test_absolute_path_resolves(storage: StorageService):
    """Test absolute path resolution."""
    rel_path = "uploads/test/file.txt"
    abs_path = storage.absolute(rel_path)

    assert abs_path.is_absolute()
    assert str(abs_path).startswith(str(storage.data_dir))


def test_path_traversal_rejection(storage: StorageService):
    """Test that path traversal attempts are rejected."""
    # Try to escape data_dir (POSIX-meaningful traversal only; on POSIX a
    # backslash is a literal filename character, not a separator, so a
    # Windows-style path would legitimately stay inside data_dir).
    traversal_paths = [
        "../../../etc/passwd",
        "/etc/passwd",
        "subdir/../../../../../../etc/passwd",
    ]

    for bad_path in traversal_paths:
        with pytest.raises(MarineVisionError, match="Path traversal"):
            storage.absolute(bad_path)


def test_delete_tree(storage: StorageService):
    """Test deleting directory tree."""
    # Create some files
    storage.save_bytes("uploads/test1/file.txt", b"content1")
    storage.save_bytes("uploads/test1/subdir/file.txt", b"content2")

    # Verify files exist
    assert storage.absolute("uploads/test1/file.txt").exists()
    assert storage.absolute("uploads/test1/subdir/file.txt").exists()

    # Delete tree
    storage.delete_tree("uploads/test1")

    # Verify deleted
    assert not storage.absolute("uploads/test1").exists()


def test_delete_tree_nonexistent(storage: StorageService):
    """Test deleting non-existent directory (should not raise)."""
    # Should not raise
    storage.delete_tree("nonexistent/path")


def test_empty_path_rejected(storage: StorageService):
    """Test that empty path is rejected."""
    with pytest.raises(MarineVisionError):
        storage.save_bytes("", b"data")


def test_create_parent_directories(storage: StorageService):
    """Test that parent directories are created automatically."""
    rel_path = "uploads/deep/nested/path/file.txt"
    data = b"test"

    storage.save_bytes(rel_path, data)

    abs_path = storage.absolute(rel_path)
    assert abs_path.exists()
    assert abs_path.read_bytes() == data
