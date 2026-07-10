"""Inspection model (section 6)."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UtcDateTime

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.detection import Detection
    from app.models.media import Media
    from app.models.report import Report


class Inspection(Base):
    """Inspection record entity."""

    __tablename__ = "inspections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    asset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    detector_backend: Mapped[str] = mapped_column(String(64), default="")
    external_ref: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    callback_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, default="")
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(timezone.utc), index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)

    asset: Mapped["Asset"] = relationship(back_populates="inspections")
    media: Mapped[list["Media"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan", passive_deletes=True
    )
    detections: Mapped[list["Detection"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan", passive_deletes=True
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        Index("idx_inspections_asset_id", "asset_id"),
        Index("idx_inspections_status", "status"),
        Index("idx_inspections_created_at", "created_at"),
    )
