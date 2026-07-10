"""Report rendering implementations."""

from abc import ABC, abstractmethod
import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import Inspection

logger = logging.getLogger(__name__)


class ReportRenderer(ABC):
    """Abstract base class for report renderers."""

    format_name: str

    @abstractmethod
    def render(
        self, inspection: "Inspection", db: "Session", storage_dir: Path
    ) -> bytes:
        """Render inspection data to report bytes.

        Args:
            inspection: Inspection model instance.
            db: Database session.
            storage_dir: Base directory for file storage.

        Returns:
            Report bytes.

        Raises:
            Exception: On rendering errors.
        """
        pass


__all__ = ["ReportRenderer"]
