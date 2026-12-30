"""Venue and Court ORM models (Decisions D-021 and D-023 Option A)."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.schedule import CourtOperatingHours, CourtPricing
    from app.models.user import User


class Venue(TimestampMixin, Base):
    """Padel venue managed by one responsible Venue Manager."""

    __tablename__ = "venues"
    __table_args__ = (
        CheckConstraint("slug = lower(btrim(slug)) AND slug <> ''", name="normalized_slug"),
        Index("ix_venues_is_active_area", "is_active", "area"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    manager_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    area: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # D-023 Option A: nullable JSONB string array, nullable rules, single image path
    facilities: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    rules: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    manager: Mapped["User"] = relationship(back_populates="venues")
    courts: Mapped[list["Court"]] = relationship(
        back_populates="venue",
        passive_deletes=True,
    )


class Court(TimestampMixin, Base):
    """Individual padel court belonging to a venue."""

    __tablename__ = "courts"
    __table_args__ = (Index("ix_courts_venue_id_is_active", "venue_id", "is_active"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(
        ForeignKey("venues.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # D-021: new courts default to inactive until pricing & 7-day schedule exist.
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    venue: Mapped["Venue"] = relationship(back_populates="courts")
    operating_hours: Mapped[list["CourtOperatingHours"]] = relationship(
        back_populates="court",
        passive_deletes=True,
    )
    pricing: Mapped[list["CourtPricing"]] = relationship(
        back_populates="court",
        passive_deletes=True,
    )
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="court",
        passive_deletes=True,
    )
