"""User ORM model."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.venue import Venue


class User(TimestampMixin, Base):
    """Application user (`customer` or pre-provisioned `venue_manager`)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('customer', 'venue_manager')", name="valid_role"),
        CheckConstraint("email = lower(btrim(email)) AND email <> ''", name="normalized_email"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    venues: Mapped[list["Venue"]] = relationship(
        back_populates="manager",
        passive_deletes=True,
    )
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="customer",
        foreign_keys="Booking.customer_id",
        passive_deletes=True,
    )
