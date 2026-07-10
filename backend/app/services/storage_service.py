"""Storage service for file management (section 11)."""

import logging
from pathlib import Path

import cv2
import numpy as np

from app.core.errors import MarineVisionError

logger = logging.getLogger(__name__)


class StorageService:
    """Service for managing file storage and retrieval."""

    def __init__(self, data_dir: str) -> None:
        """Initialize storage service with data directory.

        Args:
            data_dir: Base directory for all file storage.

        Raises:
            MarineVisionError: If data directory is invalid.
        """
        self.data_dir = Path(data_dir).resolve()
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.error(f"Failed to initialize data directory: {e}")
            raise MarineVisionError(f"Cannot initialize data directory: {e}") from e

    def save_bytes(self, rel_path: str, data: bytes) -> str:
        """Save bytes to a file relative to data_dir.

        Args:
            rel_path: Relative path under data_dir.
            data: Bytes to write.

        Returns:
            Relative path (input rel_path) for storage in DB.

        Raises:
            MarineVisionError: On traversal attempt or write failure.
        """
        abs_path = self._resolve_safe(rel_path)
        try:
            abs_path.parent.mkdir(parents=True, exist_ok=True)
            abs_path.write_bytes(data)
            logger.debug(f"Saved bytes to {rel_path}")
            return rel_path
        except Exception as e:
            logger.error(f"Failed to save bytes to {rel_path}: {e}")
            raise MarineVisionError(f"Failed to save file: {e}") from e

    def save_image_bgr(self, rel_path: str, image: np.ndarray) -> str:
        """Save numpy BGR image via cv2.imwrite.

        Args:
            rel_path: Relative path under data_dir (typically .jpg or .png).
            image: OpenCV BGR numpy array.

        Returns:
            Relative path for storage in DB.

        Raises:
            MarineVisionError: On traversal attempt or write failure.
        """
        abs_path = self._resolve_safe(rel_path)
        try:
            abs_path.parent.mkdir(parents=True, exist_ok=True)
            success = cv2.imwrite(str(abs_path), image)
            if not success:
                raise MarineVisionError(f"cv2.imwrite failed for {rel_path}")
            logger.debug(f"Saved image to {rel_path}")
            return rel_path
        except MarineVisionError:
            raise
        except Exception as e:
            logger.error(f"Failed to save image to {rel_path}: {e}")
            raise MarineVisionError(f"Failed to save image: {e}") from e

    def absolute(self, rel_path: str) -> Path:
        """Resolve a relative path to absolute, ensuring it stays under data_dir.

        Args:
            rel_path: Relative path under data_dir.

        Returns:
            Absolute Path object.

        Raises:
            MarineVisionError: On traversal attempt.
        """
        return self._resolve_safe(rel_path)

    def delete_tree(self, rel_dir: str) -> None:
        """Delete a directory and all its contents.

        Args:
            rel_dir: Relative directory path under data_dir.

        Raises:
            MarineVisionError: On traversal attempt or deletion failure.
        """
        abs_path = self._resolve_safe(rel_dir)
        try:
            if abs_path.exists():
                import shutil
                shutil.rmtree(abs_path)
                logger.debug(f"Deleted directory tree: {rel_dir}")
        except MarineVisionError:
            raise
        except Exception as e:
            logger.error(f"Failed to delete directory {rel_dir}: {e}")
            raise MarineVisionError(f"Failed to delete directory: {e}") from e

    def _resolve_safe(self, rel_path: str) -> Path:
        """Resolve a relative path, ensuring it stays under data_dir.

        Args:
            rel_path: Relative path.

        Returns:
            Absolute Path object.

        Raises:
            MarineVisionError: If path traversal attempt detected.
        """
        try:
            abs_path = (self.data_dir / rel_path).resolve()
            # is_relative_to avoids the string-prefix bypass where a sibling dir
            # like ``/data/xyz-evil`` would pass a startswith(``/data/xyz``) check.
            if not abs_path.is_relative_to(self.data_dir):
                logger.error(f"Path traversal attempt detected: {rel_path}")
                raise MarineVisionError("Path traversal not allowed")
            return abs_path
        except MarineVisionError:
            raise
        except Exception as e:
            logger.error(f"Failed to resolve path {rel_path}: {e}")
            raise MarineVisionError(f"Invalid path: {e}") from e
