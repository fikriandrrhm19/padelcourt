"""Booking and Payment ORM models with anti-clash exclusion & zero-deposit CHECK."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.venue import Court

# Whole-hour alignment in Asia/Jakarta for both start_at and end_at.
BOOKING_WHOLE_HOUR_CHECK = """
EXTRACT(MINUTE FROM start_at AT TIME ZONE 'Asia/Jakarta') = 0
AND EXTRACT(SECOND FROM start_at AT TIME ZONE 'Asia/Jakarta') = 0
AND EXTRACT(MINUTE FROM end_at AT TIME ZONE 'Asia/Jakarta') = 0
AND EXTRACT(SECOND FROM end_at AT TIME ZONE 'Asia/Jakarta') = 0
"""

# Exact mutually-exclusive mapping including zero-deposit bookings.
PAYMENT_STATUS_CONSISTENCY_CHECK = """
(
    status = 'unpaid'
    AND (
        amount_paid < deposit_amount
        OR (deposit_amount = 0 AND amount_paid = 0 AND total_amount > 0)
    )
)
OR (
    status = 'deposit_paid'
    AND amount_paid < total_amount
    AND (
        (deposit_amount > 0 AND amount_paid >= deposit_amount)
        OR (deposit_amount = 0 AND amount_paid > 0)
    )
)
OR (
    status = 'paid'
    AND amount_paid = total_amount
)
"""


class Booking(TimestampMixin, Base):
    """Court booking using half-open `[start_at, end_at)` intervals and whole-IDR snapshots."""

    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("duration_hours BETWEEN 1 AND 4", name="valid_duration_hours"),
        CheckConstraint("end_at > start_at", name="end_after_start"),
        CheckConstraint(
            "end_at = start_at + make_interval(hours => duration_hours)",
            name="exact_duration_interval",
        ),
        CheckConstraint(BOOKING_WHOLE_HOUR_CHECK, name="whole_hour_jakarta"),
        CheckConstraint("hourly_rate_snapshot > 0", name="positive_rate_snapshot"),
        CheckConstraint(
            "total_price = hourly_rate_snapshot * duration_hours",
            name="consistent_total_price",
        ),
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'rejected', 'cancelled', 'completed')",
            name="valid_status",
        ),
        # Requires pre-installed `btree_gist` extension (managed by DB admin).
        ExcludeConstraint(
            (text("court_id"), "="),
            (text("tstzrange(start_at, end_at, '[)')"), "&&"),
            name="excl_bookings_no_overlap",
            using="gist",
            where=text("status IN ('pending', 'confirmed')"),
        ),
        Index("ix_bookings_court_status_range", "court_id", "status", "start_at", "end_at"),
        Index("ix_bookings_customer_created", "customer_id", "created_at"),
        Index("ix_bookings_status_start", "status", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    court_id: Mapped[int] = mapped_column(
        ForeignKey("courts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    hourly_rate_snapshot: Mapped[Decimal] = mapped_column(Numeric(12, 0), nullable=False)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 0), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
    )
    cancellation_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_updated_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    customer: Mapped["User"] = relationship(
        back_populates="bookings",
        foreign_keys=[customer_id],
    )
    status_updater: Mapped["User | None"] = relationship(foreign_keys=[status_updated_by])
    court: Mapped["Court"] = relationship(back_populates="bookings")
    payment: Mapped["Payment | None"] = relationship(
        back_populates="booking",
        uselist=False,
        passive_deletes=True,
    )


class Payment(TimestampMixin, Base):
    """One-to-one simulated payment summary for a booking (Decision D-022)."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="non_negative_total"),
        CheckConstraint(
            "deposit_amount >= 0 AND deposit_amount <= total_amount",
            name="valid_deposit_bounds",
        ),
        CheckConstraint(
            "amount_paid >= 0 AND amount_paid <= total_amount",
            name="valid_amount_paid_bounds",
        ),
        CheckConstraint(
            "status IN ('unpaid', 'deposit_paid', 'paid')",
            name="valid_status",
        ),
        CheckConstraint(PAYMENT_STATUS_CONSISTENCY_CHECK, name="consistent_payment_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 0), nullable=False)
    deposit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 0), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(12, 0),
        nullable=False,
        default=Decimal(0),
        server_default=text("0"),
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="unpaid",
        server_default=text("'unpaid'"),
    )
    payment_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    booking: Mapped["Booking"] = relationship(back_populates="payment")
    updater: Mapped["User | None"] = relationship(foreign_keys=[updated_by])
