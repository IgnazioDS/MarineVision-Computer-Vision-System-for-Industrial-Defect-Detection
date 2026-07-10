"""Custom SQLAlchemy column types.

Provides a timezone-aware ``DateTime`` that behaves consistently across
PostgreSQL (native ``timestamptz``) and SQLite (which stores naive datetimes).
The contract mandates timezone-aware UTC timestamps everywhere; SQLite silently
drops ``tzinfo`` on round-trip, so this decorator normalizes to UTC on write and
re-attaches ``timezone.utc`` on read.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy.types import TypeDecorator


class UtcDateTime(TypeDecorator):
    """A timezone-aware DateTime that always returns UTC-aware values.

    - On bind (write): naive values are assumed UTC; aware values are converted
      to UTC. The underlying column uses ``DateTime(timezone=True)`` so native
      backends keep their tz semantics.
    - On result (read): naive values (e.g. from SQLite) get ``timezone.utc``
      attached; aware values are converted to UTC.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
