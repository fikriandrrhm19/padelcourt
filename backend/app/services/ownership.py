"""Reusable resource ownership helpers enforcing D-014 (404 missing vs 403 forbidden)."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from starlette import status

from app.core.errors import AppError
from app.models.booking import Booking
from app.models.user import User
from app.models.venue import Court, Venue


def get_owned_venue(db: Session, venue_id: int, manager: User) -> Venue:
    """Return venue owned by `manager`; raise 404 if missing or 403 if owned by another."""
    venue = db.get(Venue, venue_id)
    if venue is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="VENUE_NOT_FOUND",
            detail="Venue tidak ditemukan.",
        )
    if venue.manager_id != manager.id:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN_VENUE_ACCESS",
            detail="Anda tidak memiliki akses ke venue ini.",
        )
    return venue


def get_owned_court(db: Session, court_id: int, manager: User) -> Court:
    """Return court belonging to `manager`'s venue; raise 404 if missing or 403 otherwise."""
    court = db.execute(
        select(Court).options(joinedload(Court.venue)).where(Court.id == court_id)
    ).scalar_one_or_none()
    if court is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURT_NOT_FOUND",
            detail="Lapangan tidak ditemukan.",
        )
    if court.venue.manager_id != manager.id:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN_COURT_ACCESS",
            detail="Anda tidak memiliki akses ke lapangan ini.",
        )
    return court


def get_customer_booking(db: Session, booking_id: int, customer: User) -> Booking:
    """Return booking owned by `customer`; raise 404 if missing or 403 if owned by another."""
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="BOOKING_NOT_FOUND",
            detail="Booking tidak ditemukan.",
        )
    if booking.customer_id != customer.id:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN_BOOKING_ACCESS",
            detail="Anda tidak memiliki akses ke booking ini.",
        )
    return booking


def get_manager_booking(db: Session, booking_id: int, manager: User) -> Booking:
    """Return booking belonging to `manager`'s venue; raise 404 if missing or 403 otherwise."""
    booking = db.execute(
        select(Booking)
        .options(joinedload(Booking.court).joinedload(Court.venue))
        .where(Booking.id == booking_id)
    ).scalar_one_or_none()
    if booking is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="BOOKING_NOT_FOUND",
            detail="Booking tidak ditemukan.",
        )
    if booking.court.venue.manager_id != manager.id:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN_BOOKING_ACCESS",
            detail="Anda tidak memiliki akses ke booking ini.",
        )
    return booking
