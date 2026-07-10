"""Stats repository (section 8, 10)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Asset, Detection, Inspection, Media
from app.models.enums import SEVERITY_ORDER


class StatsRepository:
    """Stats data access repository."""

    def __init__(self, db: Session) -> None:
        """Initialize with database session."""
        self.db = db

    def overview(self) -> dict:
        """Return overview stats matching section 10 shape exactly."""
        now_utc = datetime.now(timezone.utc)
        
        # Total counts
        assets_total = self.db.scalar(select(func.count(Asset.id)))
        inspections_total = self.db.scalar(select(func.count(Inspection.id)))
        detections_total = self.db.scalar(select(func.count(Detection.id)))

        # Inspections by status
        inspections_by_status = {
            "pending": 0,
            "processing": 0,
            "completed": 0,
            "failed": 0,
        }
        status_rows = self.db.execute(
            select(Inspection.status, func.count(Inspection.id)).group_by(Inspection.status)
        ).all()
        for status, count in status_rows:
            if status in inspections_by_status:
                inspections_by_status[status] = count

        # Detections by severity
        detections_by_severity = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
        }
        severity_rows = self.db.execute(
            select(Detection.severity, func.count(Detection.id)).group_by(Detection.severity)
        ).all()
        for severity, count in severity_rows:
            if severity in detections_by_severity:
                detections_by_severity[severity] = count

        # Detections by class (only non-zero)
        detections_by_class = {}
        class_rows = self.db.execute(
            select(Detection.defect_class, func.count(Detection.id)).group_by(
                Detection.defect_class
            )
        ).all()
        for defect_class, count in class_rows:
            if count > 0:
                detections_by_class[defect_class] = count

        # Inspections per day (last 14 days, zero-filled)
        inspections_per_day = []
        for i in range(13, -1, -1):  # 14 days including today
            target_date = now_utc.date() - timedelta(days=i)
            target_start = datetime.combine(target_date, datetime.min.time()).replace(
                tzinfo=timezone.utc
            )
            target_end = target_start + timedelta(days=1)
            
            count = self.db.scalar(
                select(func.count(Inspection.id)).where(
                    (Inspection.created_at >= target_start)
                    & (Inspection.created_at < target_end)
                )
            )
            inspections_per_day.append(
                {"date": target_date.isoformat(), "count": count or 0}
            )

        # Top assets by detection count
        top_assets = []
        asset_detection_rows = self.db.execute(
            select(
                Asset.id,
                Asset.name,
                func.count(Detection.id).label("detection_count"),
                func.sum(
                    case((Detection.severity == "critical", 1), else_=0)
                ).label("critical_count"),
            )
            .join(Inspection, Asset.id == Inspection.asset_id)
            .join(Detection, Inspection.id == Detection.inspection_id)
            .group_by(Asset.id, Asset.name)
            .order_by(func.count(Detection.id).desc())
            .limit(5)
        ).all()
        for asset_id, asset_name, detection_count, critical_count in asset_detection_rows:
            top_assets.append(
                {
                    "asset_id": asset_id,
                    "asset_name": asset_name,
                    "detections": detection_count,
                    "critical": critical_count or 0,
                }
            )

        return {
            "assets_total": assets_total or 0,
            "inspections_total": inspections_total or 0,
            "detections_total": detections_total or 0,
            "inspections_by_status": inspections_by_status,
            "detections_by_severity": detections_by_severity,
            "detections_by_class": detections_by_class,
            "inspections_per_day": inspections_per_day,
            "top_assets": top_assets,
        }
