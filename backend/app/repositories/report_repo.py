"""Report repository (section 8)."""

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import Report


class ReportRepository:
    """Report data access repository."""

    def __init__(self, db: Session) -> None:
        """Initialize with database session."""
        self.db = db

    def create(self, inspection_id: str, format: str, file_path: str) -> Report:
        """Create a new report."""
        report = Report(
            inspection_id=inspection_id,
            format=format,
            file_path=file_path,
        )
        self.db.add(report)
        self.db.flush()
        return report

    def get(self, report_id: str) -> Report | None:
        """Get report by ID."""
        return self.db.scalar(select(Report).where(Report.id == report_id))

    def list(
        self,
        page: int,
        page_size: int,
        inspection_id: str | None = None,
    ) -> tuple[list[Report], int]:
        """List reports with pagination."""
        query = select(Report)

        if inspection_id:
            query = query.where(Report.inspection_id == inspection_id)

        query = query.order_by(desc(Report.created_at))

        items = self.db.scalars(query).all()
        total = len(items)

        items = self.db.scalars(
            query.offset((page - 1) * page_size).limit(page_size)
        ).all()

        return list(items), total
