"""Transactional booking creation service with PostgreSQL court-row locking."""

from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.time import (
    BUSINESS_TZ,
    get_day_type,
    to_business_tz,
    to_utc,
    utc_now,
)
from app.models.booking import Booking, Payment
from app.models.enums import BLOCKING_BOOKING_STATUSES, BookingStatus, DayType
from app.models.user import User
from app.models.venue import Court
from app.schemas.booking import BookingCancelRequest, BookingCreateRequest
from app.services.venue_service import is_court_config_complete
from app.utils.booking_code import generate_booking_code
from app.utils.money import calculate_deposit_amount, derive_payment_status

OVERLAP_CONSTRAINT_NAME = "excl_bookings_no_overlap"


def create_customer_booking(
    db: Session,
    customer: User,
    payload: BookingCreateRequest,
    *,
    deposit_percent: int,
    max_advance_days: int = 60,
    now_utc: datetime | None = None,
) -> Booking:
    """Create a pending booking and its simulated payment record atomically.

    Acquires `SELECT ... FROM courts WHERE id = :court_id FOR UPDATE` inside the
    PostgreSQL transaction so concurrent bookings and schedule mutations are serialized.
    """
    current_utc = now_utc if now_utc is not None else utc_now()
    today_local = to_business_tz(current_utc, BUSINESS_TZ).date()

    utc_start = to_utc(payload.start_at)
    utc_end = utc_start + timedelta(hours=payload.duration_hours)
    local_start = to_business_tz(utc_start, BUSINESS_TZ)
    local_end = to_business_tz(utc_end, BUSINESS_TZ)
    local_date = local_start.date()

    if utc_start <= current_utc:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="PAST_TIME",
            detail="Waktu mulai booking tidak boleh berada di masa lalu.",
        )
    if local_date > today_local + timedelta(days=max_advance_days):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="DATE_BEYOND_HORIZON",
            detail=f"Tanggal pemesanan maksimal {max_advance_days} hari ke depan.",
        )

    # Lock the court row first without outer joins (PostgreSQL rejects FOR UPDATE on outer joins).
    locked_court = db.execute(
        select(Court).where(Court.id == payload.court_id).with_for_update()
    ).scalar_one_or_none()
    if locked_court is None or not locked_court.is_active:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURT_NOT_FOUND",
            detail="Lapangan tidak ditemukan.",
        )

    court = db.execute(
        select(Court)
        .options(
            joinedload(Court.venue),
            joinedload(Court.pricing),
            joinedload(Court.operating_hours),
        )
        .where(Court.id == locked_court.id)
    ).unique().scalar_one()

    if not court.venue.is_active:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURT_NOT_FOUND",
            detail="Lapangan tidak ditemukan.",
        )
    if not is_court_config_complete(court):
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="COURT_NOT_CONFIGURED",
            detail="Konfigurasi harga atau jadwal lapangan belum lengkap.",
        )

    schedule_by_day = {h.day_of_week: h for h in court.operating_hours}
    schedule = schedule_by_day[local_date.weekday()]
    if schedule.is_closed or schedule.open_time is None or schedule.close_time is None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="COURT_CLOSED",
            detail="Lapangan tutup pada hari yang dipilih.",
        )
    if (
        local_end.date() != local_date
        or local_start.time() < schedule.open_time
        or local_end.time() > schedule.close_time
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="OUTSIDE_OPERATING_HOURS",
            detail="Jadwal booking berada di luar jam operasional lapangan.",
        )

    has_overlap = db.execute(
        select(Booking.id)
        .where(
            Booking.court_id == court.id,
            Booking.status.in_(BLOCKING_BOOKING_STATUSES),
            Booking.start_at < utc_end,
            Booking.end_at > utc_start,
        )
        .limit(1)
    ).scalar_one_or_none()
    if has_overlap is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="BOOKING_SLOT_UNAVAILABLE",
            detail="Slot waktu yang dipilih sudah dipesan.",
        )

    day_type = DayType(get_day_type(local_date))
    pricing_by_type = {p.day_type: p for p in court.pricing}
    hourly_rate_int = int(pricing_by_type[day_type.value].hourly_rate)
    total_price_int = hourly_rate_int * payload.duration_hours
    deposit_amount_int = calculate_deposit_amount(total_price_int, deposit_percent)
    payment_status = derive_payment_status(0, deposit_amount_int, total_price_int)

    booking = Booking(
        booking_code=generate_booking_code(local_start),
        customer_id=customer.id,
        court_id=court.id,
        start_at=utc_start,
        end_at=utc_end,
        duration_hours=payload.duration_hours,
        hourly_rate_snapshot=Decimal(hourly_rate_int),
        total_price=Decimal(total_price_int),
        status=BookingStatus.PENDING.value,
    )
    payment = Payment(
        booking=booking,
        total_amount=Decimal(total_price_int),
        deposit_amount=Decimal(deposit_amount_int),
        amount_paid=Decimal(0),
        status=payment_status.value,
    )
    db.add(booking)
    db.add(payment)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if OVERLAP_CONSTRAINT_NAME in str(exc.orig):
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="BOOKING_SLOT_UNAVAILABLE",
                detail="Slot waktu yang dipilih sudah dipesan.",
            ) from exc
        raise

    return db.execute(
        select(Booking).options(joinedload(Booking.payment)).where(Booking.id == booking.id)
    ).scalar_one()


def list_customer_bookings(
    db: Session,
    customer: User,
    *,
    status_filter: BookingStatus | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[Booking], int]:
    """Return paginated bookings belonging to `customer` ordered newest-first."""
    filters = [Booking.customer_id == customer.id]
    if status_filter is not None:
        filters.append(Booking.status == status_filter.value)

    total = db.execute(select(func.count(Booking.id)).where(*filters)).scalar_one()
    items = list(
        db.execute(
            select(Booking)
            .options(joinedload(Booking.payment))
            .where(*filters)
            .order_by(Booking.created_at.desc(), Booking.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return items, total


def get_booking_detail(db: Session, booking_id: int, current_user: User) -> Booking:
    """Return booking detail for the owning customer or assigned venue manager."""
    booking = db.execute(
        select(Booking)
        .options(
            joinedload(Booking.payment),
            joinedload(Booking.court).joinedload(Court.venue),
        )
        .where(Booking.id == booking_id)
    ).scalar_one_or_none()
    if booking is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="BOOKING_NOT_FOUND",
            detail="Booking tidak ditemukan.",
        )
    is_owner = booking.customer_id == current_user.id
    is_venue_manager = booking.court.venue.manager_id == current_user.id
    if not (is_owner or is_venue_manager):
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN_BOOKING_ACCESS",
            detail="Anda tidak memiliki akses ke booking ini.",
        )
    return booking


def cancel_customer_booking(
    db: Session,
    booking_id: int,
    customer: User,
    payload: BookingCancelRequest | None = None,
) -> Booking:
    """Cancel a customer's own `pending` booking using row-level locking."""
    booking = db.execute(
        select(Booking).where(Booking.id == booking_id).with_for_update()
    ).scalar_one_or_none()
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
    if booking.status != BookingStatus.PENDING.value:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="INVALID_STATUS_TRANSITION",
            detail="Hanya booking berstatus pending yang dapat dibatalkan oleh pelanggan.",
        )

    booking.status = BookingStatus.CANCELLED.value
    booking.status_updated_by = customer.id
    if payload is not None and payload.cancellation_note is not None:
        booking.cancellation_note = payload.cancellation_note
    db.commit()

    return db.execute(
        select(Booking).options(joinedload(Booking.payment)).where(Booking.id == booking.id)
    ).scalar_one()
