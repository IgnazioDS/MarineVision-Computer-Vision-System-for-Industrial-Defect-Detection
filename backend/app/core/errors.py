"""Domain-level error definitions."""


class MarineVisionError(Exception):
    """Base exception for all MarineVision errors."""

    pass


class NotFoundError(MarineVisionError):
    """Resource not found."""

    pass


class DuplicateExternalIdError(MarineVisionError):
    """Duplicate external_id value."""

    pass


class InvalidUploadError(MarineVisionError):
    """Upload validation failed (format, size, etc.)."""

    pass


class ConflictError(MarineVisionError):
    """Conflict in state or uniqueness constraint."""

    pass
