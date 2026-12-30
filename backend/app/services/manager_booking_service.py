"""Manager booking listing, status transitions, and simulated payment service (D-014, D-016, D-022)."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.time import BUSINESS_TZ, to_utc, utc_now
from app.models.booking import Booking, Payment
from app.models.enums import BookingStatus
from app.models.user import User
from app.models.venue import Court, Venue
from app.schemas.booking import BookingStatusUpdateRequest, PaymentUpdateRequest
from app.services.ownership import get_owned_venue
from app.utils.money import derive_payment_status

ALLOWED_MANAGER_TRANSITIONS: dict[str, frozenset[str]] = {
    BookingStatus.PENDING.value: frozenset(
        {
            BookingStatus.CONFIRMED.value,
            BookingStatus.REJECTED.value,
            BookingStatus.CANCELLED.value,
        }
    ),
    BookingStatus.CONFIRMED.value: frozenset(
        {
            BookingStatus.CANCELLED.value,
            BookingStatus.COMPLETED.value,
        }
    ),
}

PAYMENT_LOCKED_BOOKING_STATUSES: frozenset[str] = frozenset(
    {
        BookingStatus.REJECTED.value,
        BookingStatus.CANCELLED.value,
    }
)


def _lock_manager_booking(db: Session, booking_id: int, manager: User) -> Booking:
    """Lock the booking row for update, then verify it belongs to `manager`'s venue."""
    booking = db.execute(
        select(Booking).where(Booking.id == booking_id).with_for_update()
    ).scalar_one_or_none()
    if booking is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="BOOKING_NOT_FOUND",
            detail="Booking tidak ditemukan.",
        )

    owner_id = db.execute(
        select(Venue.manager_id)
        .join(Court, Court.venue_id == Venue.id)
        .where(Court.id == booking.court_id)
    ).scalar_one()
    if owner_id != manager.id:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN_BOOKING_ACCESS",
            detail="Anda tidak memiliki akses ke booking ini.",
        )
    return booking


def list_manager_bookings(
    db: Session,
    manager: User,
    *,
    venue_id: int | None = None,
    court_id: int | None = None,
    target_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    status_filter: BookingStatus | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[Booking], int]:
    """Return paginated bookings belonging exclusively to venues owned by `manager`."""
    if venue_id is not None:
        get_owned_venue(db, venue_id, manager)

    filters = [Venue.manager_id == manager.id]
    if venue_id is not None:
        filters.append(Venue.id == venue_id)
    if court_id is not None:
        filters.append(Booking.court_id == court_id)
    if status_filter is not None:
        filters.append(Booking.status == status_filter.value)

    if target_date is not None:
        day_start_utc = to_utc(datetime.combine(target_date, time(0, 0), tzinfo=BUSINESS_TZ))
        day_end_utc = day_start_utc + timedelta(days=1)
        filters.extend([Booking.start_at >= day_start_utc, Booking.start_at < day_end_utc])
    else:
        if start_date is not None:
            range_start_utc = to_utc(datetime.combine(start_date, time(0, 0), tzinfo=BUSINESS_TZ))
            filters.append(Booking.start_at >= range_start_utc)
        if end_date is not None:
            range_end_utc = to_utc(
                datetime.combine(end_date + timedelta(days=1), time(0, 0), tzinfo=BUSINESS_TZ)
            )
            filters.append(Booking.start_at < range_end_utc)

    if q:
        cleaned = q.strip()
        if cleaned:
            filters.append(Booking.booking_code.ilike(f"%{cleaned}%"))

    base_join = (
        select(Booking.id)
        .join(Court, Booking.court_id == Court.id)
        .join(Venue, Court.venue_id == Venue.id)
        .where(*filters)
    )
    total = db.execute(select(func.count()).select_from(base_join.subquery())).scalar_one()

    items = list(
        db.execute(
            select(Booking)
            .join(Court, Booking.court_id == Court.id)
            .join(Venue, Court.venue_id == Venue.id)
            .options(joinedload(Booking.payment))
            .where(*filters)
            .order_by(Booking.start_at.desc(), Booking.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return items, total


def update_booking_status(
    db: Session,
    booking_id: int,
    manager: User,
    payload: BookingStatusUpdateRequest,
    *,
    now_utc: datetime | None = None,
) -> Booking:
    """Transition a booking status under row-level locking following D-016 rules."""
    booking = _lock_manager_booking(db, booking_id, manager)
    target_status = payload.status.value
    allowed = ALLOWED_MANAGER_TRANSITIONS.get(booking.status, frozenset())

    if target_status not in allowed:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="INVALID_STATUS_TRANSITION",
            detail=f"Transisi status dari '{booking.status}' ke '{target_status}' tidak diizinkan.",
        )

    if target_status == BookingStatus.COMPLETED.value:
        current_utc = now_utc if now_utc is not None else utc_now()
        if current_utc < booking.end_at:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="INVALID_STATUS_TRANSITION",
                detail="Booking hanya dapat diselesaikan setelah waktu bermain berakhir.",
            )

    booking.status = target_status
    booking.status_updated_by = manager.id
    if (
        target_status in (BookingStatus.REJECTED.value, BookingStatus.CANCELLED.value)
        and payload.cancellation_note is not None
    ):
        booking.cancellation_note = payload.cancellation_note
    db.commit()

    return db.execute(
        select(Booking).options(joinedload(Booking.payment)).where(Booking.id == booking.id)
    ).scalar_one()


def update_booking_payment(
    db: Session,
    booking_id: int,
    manager: User,
    payload: PaymentUpdateRequest,
) -> Booking:
    """Set cumulative whole-IDR `amount_paid` with server-side status derivation (D-022)."""
    booking = _lock_manager_booking(db, booking_id, manager)
    if booking.status in PAYMENT_LOCKED_BOOKING_STATUSES:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="PAYMENT_EDIT_FORBIDDEN",
            detail="Pembayaran tidak dapat diubah untuk booking yang ditolak atau dibatalkan.",
        )

    payment = db.execute(
        select(Payment).where(Payment.booking_id == booking.id).with_for_update()
    ).scalar_one_or_none()
    if payment is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="PAYMENT_NOT_FOUND",
            detail="Data pembayaran tidak ditemukan.",
        )

    total_amount = int(payment.total_amount)
    deposit_amount = int(payment.deposit_amount)
    current_paid = int(payment.amount_paid)
    new_paid = int(payload.amount_paid)

    if new_paid < 0 or new_paid > total_amount:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_PAYMENT_AMOUNT",
            detail="Jumlah pembayaran harus berada antara 0 dan total tagihan.",
        )

    if new_paid < current_paid and not (payload.payment_note and payload.payment_note.strip()):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="PAYMENT_NOTE_REQUIRED",
            detail="Catatan pembayaran wajib diisi untuk koreksi penurunan nominal.",
        )

    payment.amount_paid = Decimal(new_paid)
    payment.status = derive_payment_status(new_paid, deposit_amount, total_amount).value
    if payload.payment_note is not None:
        payment.payment_note = payload.payment_note.strip() or None
    payment.updated_by = manager.id
    db.commit()

    return db.execute(
        select(Booking).options(joinedload(Booking.payment)).where(Booking.id == booking.id)
    ).scalar_one()
