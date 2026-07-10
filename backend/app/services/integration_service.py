"""Integration service for external inspection submissions (section 11)."""

import base64
import ipaddress
import logging
from io import BytesIO
from typing import TYPE_CHECKING

import httpx

from app.core.config import get_settings
from app.core.errors import ConflictError, InvalidUploadError, MarineVisionError
from app.repositories import AssetRepository, InspectionRepository
from app.schemas import AssetCreate, IntegrationInspectionIn, IntegrationInspectionOut
from app.services.storage_service import StorageService

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class IntegrationService:
    """Service for handling external inspection submissions."""

    def __init__(self, db: "Session") -> None:
        """Initialize integration service.

        Args:
            db: Database session.
        """
        self.db = db
        self.settings = get_settings()
        self.storage = StorageService(self.settings.data_dir)

    def create_inspection_from_integration(
        self, payload: IntegrationInspectionIn
    ) -> IntegrationInspectionOut:
        """Create an inspection from an external integration request.

        Args:
            payload: Integration inspection request.

        Returns:
            Integration inspection response.

        Raises:
            ConflictError: If external_ref already exists.
            InvalidUploadError: If image validation fails.
            MarineVisionError: On other errors.
        """
        # Validate external_ref uniqueness
        inspection_repo = InspectionRepository(self.db)
        existing = inspection_repo.get_by_external_ref(payload.external_ref)
        if existing:
            raise ConflictError(
                f"Inspection with external_ref '{payload.external_ref}' already exists"
            )

        # Resolve or create asset
        asset_repo = AssetRepository(self.db)
        asset = None

        if payload.asset_external_id:
            asset = asset_repo.get_by_external_id(payload.asset_external_id)

        if not asset:
            if not payload.asset_external_id and not payload.asset_name:
                raise InvalidUploadError(
                    "Either asset_external_id or asset_name must be provided"
                )
            asset_name = payload.asset_name or payload.asset_external_id or "Unknown"
            asset_create = AssetCreate(
                name=asset_name,
                asset_type=payload.asset_type,
                external_id=payload.asset_external_id,
            )
            asset = asset_repo.create(asset_create)
            self.db.flush()

        # Fetch image (base64 or URL)
        image_bytes = None

        if payload.image_base64:
            try:
                image_bytes = base64.b64decode(payload.image_base64)
                size_mb = len(image_bytes) / (1024 * 1024)
                if size_mb > self.settings.max_upload_mb:
                    raise InvalidUploadError(
                        f"Image exceeds max size of {self.settings.max_upload_mb} MB"
                    )
            except Exception as e:
                raise InvalidUploadError(f"Invalid base64 image: {e}") from e

        elif payload.image_url:
            if not self.settings.allow_external_fetch:
                raise InvalidUploadError(
                    "External image URLs are not allowed (allow_external_fetch=False)"
                )
            image_bytes = self._fetch_image_from_url(payload.image_url)

        if not image_bytes:
            raise InvalidUploadError("No image data provided")

        # Save image and create inspection
        try:
            rel_path = f"uploads/{payload.external_ref}/original.jpg"
            self.storage.save_bytes(rel_path, image_bytes)

            # Create inspection (status=pending; will be processed asynchronously).
            # Persist callback_url so the completion callback can fire later (§11).
            inspection = inspection_repo.create(
                asset_id=asset.id,
                title=payload.external_ref,
                notes="",
                source_type="image",
                external_ref=payload.external_ref,
                callback_url=payload.callback_url,
            )
            self.db.commit()

            logger.info(
                f"Created inspection {inspection.id} from external reference {payload.external_ref}"
            )

            # Return 202 response
            return IntegrationInspectionOut(
                inspection_id=inspection.id,
                external_ref=payload.external_ref,
                status=inspection.status,
                summary=None,
            )

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create inspection from integration: {e}")
            raise MarineVisionError(f"Failed to create inspection: {e}") from e

    def get_inspection_by_external_ref(self, external_ref: str) -> IntegrationInspectionOut:
        """Get inspection status by external reference.

        Args:
            external_ref: External reference ID.

        Returns:
            Integration inspection response.

        Raises:
            MarineVisionError: If not found.
        """
        inspection_repo = InspectionRepository(self.db)
        inspection = inspection_repo.get_by_external_ref(external_ref)

        if not inspection:
            raise MarineVisionError(f"Inspection with external_ref '{external_ref}' not found")

        return IntegrationInspectionOut(
            inspection_id=inspection.id,
            external_ref=inspection.external_ref or "",
            status=inspection.status,
            summary=inspection.summary,
        )

    def trigger_callback(self, callback_url: str, payload: dict) -> bool:
        """Trigger a callback notification to an external system.

        Best-effort: logs failures but never raises.

        Args:
            callback_url: URL to POST callback to.
            payload: JSON payload to send.

        Returns:
            True if successful, False otherwise.
        """
        if not callback_url:
            return True  # No callback configured

        try:
            # SSRF guard: validate URL scheme and IP
            self._validate_callback_url(callback_url)

            with httpx.Client(timeout=self.settings.dockyardos_timeout_seconds, follow_redirects=False) as client:
                response = client.post(callback_url, json=payload)
                response.raise_for_status()

            logger.debug(f"Callback triggered successfully to {callback_url}")
            return True

        except httpx.HTTPError as e:
            logger.warning(f"Callback HTTP error to {callback_url}: {e}")
            return False
        except Exception as e:
            logger.warning(f"Callback error to {callback_url}: {e}")
            return False

    def _fetch_image_from_url(self, url: str) -> bytes:
        """Fetch image from external URL with SSRF guard.

        Args:
            url: Image URL.

        Returns:
            Image bytes.

        Raises:
            InvalidUploadError: On validation or fetch failure.
        """
        try:
            self._validate_callback_url(url)

            with httpx.Client(timeout=self.settings.dockyardos_timeout_seconds, follow_redirects=False) as client:
                response = client.get(url)
                response.raise_for_status()
                image_bytes = response.content

            size_mb = len(image_bytes) / (1024 * 1024)
            if size_mb > self.settings.max_upload_mb:
                raise InvalidUploadError(
                    f"Image from URL exceeds max size of {self.settings.max_upload_mb} MB"
                )

            return image_bytes

        except httpx.HTTPError as e:
            raise InvalidUploadError(f"Failed to fetch image from URL: {e}") from e
        except InvalidUploadError:
            raise
        except Exception as e:
            raise InvalidUploadError(f"Failed to fetch image from URL: {e}") from e

    def _validate_callback_url(self, url: str) -> None:
        """Validate a URL for SSRF safety (see ``validate_url_ssrf``)."""
        validate_url_ssrf(url)


def validate_url_ssrf(url: str) -> None:
    """Validate a URL for SSRF safety.

    Rejects non-http(s) schemes and any URL whose hostname resolves to a
    loopback, private, link-local, reserved, or multicast address.

    Args:
        url: URL to validate.

    Raises:
        InvalidUploadError: If validation fails.
    """
    import socket
    from urllib.parse import urlparse

    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            raise InvalidUploadError(
                f"Invalid URL scheme: {parsed.scheme} (only http/https allowed)"
            )

        hostname = parsed.hostname
        if not hostname:
            raise InvalidUploadError("Invalid URL: no hostname")

        try:
            ips = socket.getaddrinfo(hostname, None)
            if not ips:
                raise InvalidUploadError(f"Cannot resolve hostname: {hostname}")
        except socket.gaierror as e:
            raise InvalidUploadError(f"Cannot resolve hostname: {hostname}") from e

        for _, _, _, _, sockaddr in ips:
            ip_str = sockaddr[0]
            try:
                ip = ipaddress.ip_address(ip_str)
            except ValueError as e:
                raise InvalidUploadError(f"Invalid IP address: {ip_str}") from e
            if (
                ip.is_loopback
                or ip.is_private
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_multicast
            ):
                raise InvalidUploadError(f"URL resolves to restricted IP range: {ip_str}")

    except InvalidUploadError:
        raise
    except Exception as e:
        raise InvalidUploadError(f"URL validation failed: {e}") from e


def call_inspection_callback(inspection, summary: dict | None) -> None:
    """POST the completion/failure callback for an integration inspection (§11).

    Fires only when the inspection was created via the integration API with a
    ``callback_url``. SSRF-guarded and strictly best-effort: any failure is
    logged and swallowed so it never affects the processing pipeline.

    Args:
        inspection: Inspection row (must expose ``external_ref`` and ``callback_url``).
        summary: Inspection summary dict, or None on failure.
    """
    callback_url = getattr(inspection, "callback_url", None)
    if not inspection.external_ref or not callback_url:
        return

    settings = get_settings()
    payload = {
        "external_ref": inspection.external_ref,
        "inspection_id": inspection.id,
        "status": inspection.status,
        "summary": summary,
    }

    try:
        validate_url_ssrf(callback_url)
        with httpx.Client(
            timeout=settings.dockyardos_timeout_seconds, follow_redirects=False
        ) as client:
            response = client.post(callback_url, json=payload)
            response.raise_for_status()
        logger.info(
            f"Integration callback delivered for inspection {inspection.id} "
            f"(external_ref: {inspection.external_ref}) -> {callback_url}"
        )
    except Exception as e:
        logger.warning(
            f"Integration callback failed for inspection {inspection.id} "
            f"({callback_url}): {e}"
        )
