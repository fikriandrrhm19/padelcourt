"""Court operating hours and whole-IDR weekday/weekend pricing models."""

from datetime import time
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.venue import Court

OPERATING_HOURS_CHECK = """
(is_closed = true AND open_time IS NULL AND close_time IS NULL)
OR (
    is_closed = false
    AND open_time IS NOT NULL
    AND close_time IS NOT NULL
    AND open_time < close_time
    AND close_time <= TIME '23:00:00'
    AND EXTRACT(MINUTE FROM open_time) = 0
    AND EXTRACT(SECOND FROM open_time) = 0
    AND EXTRACT(MINUTE FROM close_time) = 0
    AND EXTRACT(SECOND FROM close_time) = 0
)
"""


class CourtOperatingHours(TimestampMixin, Base):
    """Per-court schedule row for one day of the week (0=Monday .. 6=Sunday)."""

    __tablename__ = "court_operating_hours"
    __table_args__ = (
        UniqueConstraint("court_id", "day_of_week", name="uq_court_operating_hours_court_day"),
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="valid_day_of_week"),
        CheckConstraint(OPERATING_HOURS_CHECK, name="valid_open_close_hours"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    court_id: Mapped[int] = mapped_column(
        ForeignKey("courts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    open_time: Mapped[time | None] = mapped_column(Time(timezone=False), nullable=True)
    close_time: Mapped[time | None] = mapped_column(Time(timezone=False), nullable=True)
    is_closed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    court: Mapped["Court"] = relationship(back_populates="operating_hours")


class CourtPricing(TimestampMixin, Base):
    """Whole-IDR hourly rental rate per court and day category (`weekday`/`weekend`)."""

    __tablename__ = "court_pricing"
    __table_args__ = (
        UniqueConstraint("court_id", "day_type", name="uq_court_pricing_court_day_type"),
        CheckConstraint("day_type IN ('weekday', 'weekend')", name="valid_day_type"),
        CheckConstraint("hourly_rate > 0", name="positive_hourly_rate"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    court_id: Mapped[int] = mapped_column(
        ForeignKey("courts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    day_type: Mapped[str] = mapped_column(String(16), nullable=False)
    hourly_rate: Mapped[Decimal] = mapped_column(Numeric(12, 0), nullable=False)

    court: Mapped["Court"] = relationship(back_populates="pricing")
