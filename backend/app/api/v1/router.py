"""API v1 router aggregation (section 10, final)."""

from fastapi import APIRouter

from app.api.v1.assets import router as assets_router
from app.api.v1.inspections import router as inspections_router
from app.api.v1.integration import router as integration_router
from app.api.v1.media import router as media_router
from app.api.v1.reports import create_router as report_create_router
from app.api.v1.reports import router as reports_router
from app.api.v1.stats import router as stats_router

router = APIRouter()

router.include_router(assets_router)
router.include_router(inspections_router)
router.include_router(media_router)
router.include_router(stats_router)
router.include_router(reports_router)
router.include_router(report_create_router)
router.include_router(integration_router)
