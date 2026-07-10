"""Rate limiting setup."""

from slowapi import Limiter
from slowapi.util import get_remote_address

_limiter_instance: Limiter | None = None


def create_limiter(default_limit: str) -> Limiter:
    """Create a rate limiter keyed by remote IP address.

    Args:
        default_limit: Default rate limit string (e.g., "120/minute").

    Returns:
        Configured Limiter instance.
    """
    global _limiter_instance
    _limiter_instance = Limiter(
        key_func=get_remote_address,
        default_limits=[default_limit],
    )
    return _limiter_instance


def get_limiter() -> Limiter:
    """Get the global rate limiter instance.

    Returns:
        Configured Limiter instance.

    Raises:
        RuntimeError: If limiter not initialized via create_limiter.
    """
    global _limiter_instance
    if _limiter_instance is None:
        raise RuntimeError("Limiter not initialized. Call create_limiter() first.")
    return _limiter_instance
