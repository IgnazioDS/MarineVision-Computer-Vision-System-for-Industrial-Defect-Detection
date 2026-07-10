"""Statistics API endpoints (section 10)."""

import logging

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.envelope import ok
from app.core.ratelimit import get_limiter
from app.repositories import StatsRepository
from app.schemas import StatsOverviewOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/stats", tags=["stats"])
limiter = get_limiter()


@router.get("/overview")
@limiter.limit("60/minute")
def get_stats_overview(request: Request, db: Session = Depends(get_db), x_ratelimit_limit: str | None = Header(None)):
    """Get statistics overview.

    Args:
        db: Database session.

    Returns:
        Envelope with StatsOverviewOut.
    """
    repo = StatsRepository(db)
    stats_dict = repo.overview()

    # Convert to schema for validation
    stats = StatsOverviewOut(**stats_dict)

    return ok(data=stats)
