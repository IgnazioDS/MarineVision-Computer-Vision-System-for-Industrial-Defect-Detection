"""DockyardOS integration client (section 11)."""

import logging
from typing import TYPE_CHECKING

import httpx

from app.core.config import get_settings

if TYPE_CHECKING:
    from app.models import Inspection, Asset

logger = logging.getLogger(__name__)

# Severity mapping: MarineVision -> DockyardOS
SEVERITY_MAP = {
    "critical": "critical",
    "high": "high",
    "medium": "warning",
    "low": "info",
}


class DockyardOSClient:
    """Client for pushing tickets to DockyardOS."""

    def __init__(self) -> None:
        """Initialize DockyardOS client."""
        self.settings = get_settings()
        self.api_url = self.settings.dockyardos_api_url
        self.timeout = self.settings.dockyardos_timeout_seconds

    def push_ticket_for_inspection(
        self, inspection: "Inspection", asset: "Asset", summary: dict
    ) -> bool:
        """Push a ticket to DockyardOS for high/critical findings.

        Fires only when:
        - dockyardos_api_url is configured
        - asset.external_id is set
        - summary max_severity is critical or high

        Args:
            inspection: Inspection model.
            asset: Asset model.
            summary: Inspection summary dict with max_severity.

        Returns:
            True if pushed successfully, False if skipped or failed.
        """
        # Check preconditions
        if not self.api_url:
            logger.debug("DockyardOS push skipped: api_url not configured")
            return False

        if not asset.external_id:
            logger.debug(f"DockyardOS push skipped: asset {asset.id} has no external_id")
            return False

        max_severity = summary.get("max_severity")
        if max_severity not in ("critical", "high"):
            logger.debug(f"DockyardOS push skipped: max_severity is {max_severity}, need critical or high")
            return False

        # Build ticket payload
        try:
            severity_mapped = SEVERITY_MAP.get(max_severity, "info")

            # Determine top defect class from summary
            by_class = summary.get("by_class", {})
            top_defect = max(by_class.keys()) if by_class else "unknown"

            title = f"[MarineVision] {max_severity.upper()}: {top_defect} detected on {asset.name}"
            description = (
                f"Inspection: {inspection.title}\n"
                f"Asset: {asset.name}\n"
                f"Total Detections: {summary.get('total', 0)}\n"
                f"By Severity: {summary.get('by_severity', {})}\n"
                f"Inspection ID: {inspection.id}"
            )

            payload = {
                "asset_id": asset.external_id,
                "title": title,
                "description": description,
                "severity": severity_mapped,
            }

            # POST to DockyardOS
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.api_url}/api/v1/tickets",
                    json=payload,
                )
                response.raise_for_status()

            logger.info(f"Successfully pushed ticket to DockyardOS for inspection {inspection.id}")
            return True

        except httpx.HTTPError as e:
            logger.warning(
                f"Failed to push ticket to DockyardOS for inspection {inspection.id}: "
                f"HTTP error: {e}"
            )
            return False
        except Exception as e:
            logger.warning(
                f"Failed to push ticket to DockyardOS for inspection {inspection.id}: "
                f"Unexpected error: {e}"
            )
            return False
