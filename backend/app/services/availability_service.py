"""Dynamic Asia/Jakarta court availability calculator (D-006, D-009, D-021, D-029).

NOTE FOR PHASE 5 (BOOKING CREATION):
Availability returned by this module is informational only and is NEVER a reservation.
Booking creation must acquire `SELECT ... FROM courts WHERE id = :court_id FOR UPDATE`
and revalidate operating hours, pricing, and overlapping active bookings inside its own
PostgreSQL transaction.
"""

from datetime import date, datetime, time, timedelta

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.time import (
    BUSINESS_TIMEZONE_NAME,
    BUSINESS_TZ,
    get_day_type,
    to_business_tz,
    to_utc,
    utc_now,
)
from app.models.booking import Booking
from app.models.enums import BLOCKING_BOOKING_STATUSES, DayType
from app.schemas.availability import AvailabilityResponse, AvailabilitySlotRead
from app.services.venue_service import get_active_court, is_court_config_complete


def calculate_court_availability(
    db: Session,
    court_id: int,
    target_date: date,
    duration_hours: int = 1,
    *,
    max_advance_days: int = 60,
    now_utc: datetime | None = None,
) -> AvailabilityResponse:
    """Compute whole-hour slot availability for an active court on a local WIB date."""
    current_utc = now_utc if now_utc is not None else utc_now()
    today_local = to_business_tz(current_utc, BUSINESS_TZ).date()

    if target_date < today_local:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="PAST_DATE",
            detail="Tanggal tidak boleh berada di masa lalu.",
        )
    if target_date > today_local + timedelta(days=max_advance_days):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="DATE_BEYOND_HORIZON",
            detail=f"Tanggal pemesanan maksimal {max_advance_days} hari ke depan.",
        )

    court = get_active_court(db, court_id)
    if not is_court_config_complete(court):
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="COURT_NOT_CONFIGURED",
            detail="Konfigurasi harga atau jadwal lapangan belum lengkap.",
        )

    day_type = DayType(get_day_type(target_date))
    pricing_by_type = {p.day_type: p for p in court.pricing}
    hourly_rate = int(pricing_by_type[day_type.value].hourly_rate)

    schedule_by_day = {h.day_of_week: h for h in court.operating_hours}
    schedule = schedule_by_day[target_date.weekday()]

    if schedule.is_closed or schedule.open_time is None or schedule.close_time is None:
        return AvailabilityResponse(
            court_id=court.id,
            date=target_date,
            timezone=BUSINESS_TIMEZONE_NAME,
            is_closed=True,
            open_time=None,
            close_time=None,
            day_type=day_type,
            hourly_rate=hourly_rate,
            duration_hours=duration_hours,
            slots=[],
        )

    day_open_utc = to_utc(datetime.combine(target_date, schedule.open_time, tzinfo=BUSINESS_TZ))
    day_close_utc = to_utc(datetime.combine(target_date, schedule.close_time, tzinfo=BUSINESS_TZ))

    blocking_intervals = list(
        db.execute(
            select(Booking.start_at, Booking.end_at).where(
                Booking.court_id == court.id,
                Booking.status.in_(BLOCKING_BOOKING_STATUSES),
                Booking.start_at < day_close_utc,
                Booking.end_at > day_open_utc,
            )
        ).all()
    )

    slots: list[AvailabilitySlotRead] = []
    open_hour = schedule.open_time.hour
    close_hour = schedule.close_time.hour

    for hour in range(open_hour, close_hour):
        local_start = datetime.combine(target_date, time(hour, 0), tzinfo=BUSINESS_TZ)
        local_end = local_start + timedelta(hours=duration_hours)
        utc_start = to_utc(local_start)
        utc_end = to_utc(local_end)

        if local_end.date() != target_date or local_end.time() > schedule.close_time:
            available = False
            reason = "exceeds_closing"
        elif utc_start <= current_utc:
            available = False
            reason = "past"
        elif any(b_start < utc_end and b_end > utc_start for b_start, b_end in blocking_intervals):
            available = False
            reason = "booked"
        else:
            available = True
            reason = None

        slots.append(
            AvailabilitySlotRead(
                start_at=utc_start,
                end_at=utc_end,
                local_start=local_start.strftime("%H:%M"),
                local_end=local_end.strftime("%H:%M"),
                available=available,
                reason=reason,
            )
        )

    return AvailabilityResponse(
        court_id=court.id,
        date=target_date,
        timezone=BUSINESS_TIMEZONE_NAME,
        is_closed=False,
        open_time=schedule.open_time.strftime("%H:%M"),
        close_time=schedule.close_time.strftime("%H:%M"),
        day_type=day_type,
        hourly_rate=hourly_rate,
        duration_hours=duration_hours,
        slots=slots,
    )
