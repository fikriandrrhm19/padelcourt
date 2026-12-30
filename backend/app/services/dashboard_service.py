"""Manager dashboard KPI & weighted occupancy analytics service (Decision D-015)."""

from datetime import date, datetime, time, timedelta

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.time import (
    BUSINESS_TIMEZONE_NAME,
    BUSINESS_TZ,
    to_business_tz,
    to_utc,
    utc_now,
)
from app.models.booking import Booking
from app.models.enums import BookingStatus
from app.models.user import User
from app.models.venue import Court, Venue
from app.schemas.dashboard import (
    CourtOccupancyItem,
    DailyOccupancyItem,
    DashboardOccupancyResponse,
    DashboardSummaryResponse,
    OccupancyMetrics,
)
from app.services.ownership import get_owned_venue

MAX_DASHBOARD_DAYS = 90
OCCUPIED_STATUSES: frozenset[str] = frozenset(
    {
        BookingStatus.CONFIRMED.value,
        BookingStatus.COMPLETED.value,
    }
)


def resolve_dashboard_date_range(
    start_date: date | None,
    end_date: date | None,
    *,
    now_utc: datetime | None = None,
) -> tuple[date, date]:
    """Resolve inclusive Asia/Jakarta date range (default: current Monday–Sunday, max 90 days)."""
    current_utc = now_utc if now_utc is not None else utc_now()
    today_local = to_business_tz(current_utc, BUSINESS_TZ).date()

    if start_date is None and end_date is None:
        monday = today_local - timedelta(days=today_local.weekday())
        return monday, monday + timedelta(days=6)
    if start_date is None:
        assert end_date is not None
        start_date = end_date - timedelta(days=6)
    if end_date is None:
        end_date = start_date + timedelta(days=6)

    if start_date > end_date:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_DATE_RANGE",
            detail="start_date tidak boleh lebih besar dari end_date.",
        )

    inclusive_days = (end_date - start_date).days + 1
    if inclusive_days > MAX_DASHBOARD_DAYS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="DATE_RANGE_TOO_LARGE",
            detail=f"Rentang tanggal maksimal {MAX_DASHBOARD_DAYS} hari kalender inklusif.",
        )
    return start_date, end_date


def _compute_occupancy_pct(booked_hours: int, available_hours: int) -> float | None:
    """Weighted aggregate occupancy percentage; returns None when available_hours == 0."""
    if available_hours <= 0:
        return None
    return round((booked_hours / available_hours) * 100, 1)


def _date_bounds_utc(start_date: date, end_date: date) -> tuple[datetime, datetime]:
    """Convert inclusive local WIB calendar dates to [start_utc, end_exclusive_utc)."""
    start_utc = to_utc(datetime.combine(start_date, time(0, 0), tzinfo=BUSINESS_TZ))
    end_exclusive_utc = to_utc(
        datetime.combine(end_date + timedelta(days=1), time(0, 0), tzinfo=BUSINESS_TZ)
    )
    return start_utc, end_exclusive_utc


def _load_active_courts_with_hours(
    db: Session,
    manager: User,
    venue_id: int | None,
) -> list[Court]:
    """Load active courts under active venues owned by `manager` with operating hours."""
    if venue_id is not None:
        get_owned_venue(db, venue_id, manager)

    stmt = (
        select(Court)
        .join(Venue, Court.venue_id == Venue.id)
        .options(joinedload(Court.operating_hours))
        .where(
            Venue.manager_id == manager.id,
            Venue.is_active.is_(True),
            Court.is_active.is_(True),
        )
        .order_by(Court.id.asc())
    )
    if venue_id is not None:
        stmt = stmt.where(Venue.id == venue_id)

    return list(db.execute(stmt).unique().scalars().all())


def _compute_available_hours(
    active_courts: list[Court],
    start_date: date,
    end_date: date,
) -> tuple[int, dict[date, int], dict[int, int]]:
    """Compute total, per-date, and per-court open whole hours across active courts."""
    total_available = 0
    by_date: dict[date, int] = {}
    by_court: dict[int, int] = {court.id: 0 for court in active_courts}

    hours_by_court_day: dict[int, dict[int, int]] = {}
    for court in active_courts:
        day_map: dict[int, int] = {}
        for schedule in court.operating_hours:
            if (
                not schedule.is_closed
                and schedule.open_time is not None
                and schedule.close_time is not None
            ):
                day_map[schedule.day_of_week] = schedule.close_time.hour - schedule.open_time.hour
        hours_by_court_day[court.id] = day_map

    day_count = (end_date - start_date).days + 1
    for offset in range(day_count):
        current_date = start_date + timedelta(days=offset)
        weekday = current_date.weekday()
        daily_hours = 0
        for court in active_courts:
            open_hours = hours_by_court_day[court.id].get(weekday, 0)
            if open_hours > 0:
                daily_hours += open_hours
                by_court[court.id] += open_hours
        by_date[current_date] = daily_hours
        total_available += daily_hours

    return total_available, by_date, by_court


def _load_manager_bookings_in_range(
    db: Session,
    manager: User,
    venue_id: int | None,
    start_utc: datetime,
    end_exclusive_utc: datetime,
) -> list[Booking]:
    """Load all manager-scoped bookings whose start_at falls inside [start_utc, end_exclusive_utc)."""
    stmt = (
        select(Booking)
        .join(Court, Booking.court_id == Court.id)
        .join(Venue, Court.venue_id == Venue.id)
        .options(joinedload(Booking.payment))
        .where(
            Venue.manager_id == manager.id,
            Booking.start_at >= start_utc,
            Booking.start_at < end_exclusive_utc,
        )
    )
    if venue_id is not None:
        stmt = stmt.where(Venue.id == venue_id)

    return list(db.execute(stmt).scalars().all())


def get_dashboard_summary(
    db: Session,
    manager: User,
    *,
    venue_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    now_utc: datetime | None = None,
) -> DashboardSummaryResponse:
    """Compute manager KPI summary and weighted occupancy for an inclusive WIB date range."""
    resolved_start, resolved_end = resolve_dashboard_date_range(
        start_date, end_date, now_utc=now_utc
    )
    active_courts = _load_active_courts_with_hours(db, manager, venue_id)
    active_court_ids = {court.id for court in active_courts}

    total_available, _avail_by_date, _avail_by_court = _compute_available_hours(
        active_courts, resolved_start, resolved_end
    )

    start_utc, end_exclusive_utc = _date_bounds_utc(resolved_start, resolved_end)
    bookings = _load_manager_bookings_in_range(db, manager, venue_id, start_utc, end_exclusive_utc)

    status_counts = {
        BookingStatus.PENDING.value: 0,
        BookingStatus.CONFIRMED.value: 0,
        BookingStatus.COMPLETED.value: 0,
        BookingStatus.REJECTED.value: 0,
        BookingStatus.CANCELLED.value: 0,
    }
    booked_hours = 0
    total_confirmed_value = 0
    total_amount_paid = 0

    for booking in bookings:
        if booking.status in status_counts:
            status_counts[booking.status] += 1
        if booking.status in OCCUPIED_STATUSES:
            total_confirmed_value += int(booking.total_price)
            if booking.payment is not None:
                total_amount_paid += int(booking.payment.amount_paid)
            if booking.court_id in active_court_ids:
                booked_hours += booking.duration_hours

    return DashboardSummaryResponse(
        start_date=resolved_start,
        end_date=resolved_end,
        timezone=BUSINESS_TIMEZONE_NAME,
        pending_count=status_counts[BookingStatus.PENDING.value],
        confirmed_count=status_counts[BookingStatus.CONFIRMED.value],
        completed_count=status_counts[BookingStatus.COMPLETED.value],
        rejected_count=status_counts[BookingStatus.REJECTED.value],
        cancelled_count=status_counts[BookingStatus.CANCELLED.value],
        booked_hours=booked_hours,
        available_hours=total_available,
        occupancy_pct=_compute_occupancy_pct(booked_hours, total_available),
        total_confirmed_value=total_confirmed_value,
        total_amount_paid=total_amount_paid,
    )


def get_dashboard_occupancy(
    db: Session,
    manager: User,
    *,
    venue_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    now_utc: datetime | None = None,
) -> DashboardOccupancyResponse:
    """Compute weighted overall, per-date, and per-court occupancy breakdowns (D-015)."""
    resolved_start, resolved_end = resolve_dashboard_date_range(
        start_date, end_date, now_utc=now_utc
    )
    active_courts = _load_active_courts_with_hours(db, manager, venue_id)
    active_court_ids = {court.id for court in active_courts}

    total_available, avail_by_date, avail_by_court = _compute_available_hours(
        active_courts, resolved_start, resolved_end
    )

    start_utc, end_exclusive_utc = _date_bounds_utc(resolved_start, resolved_end)
    bookings = _load_manager_bookings_in_range(db, manager, venue_id, start_utc, end_exclusive_utc)

    booked_total = 0
    booked_by_date: dict[date, int] = {d: 0 for d in avail_by_date}
    booked_by_court: dict[int, int] = {court.id: 0 for court in active_courts}

    for booking in bookings:
        if booking.status in OCCUPIED_STATUSES and booking.court_id in active_court_ids:
            local_date = to_business_tz(booking.start_at, BUSINESS_TZ).date()
            booked_total += booking.duration_hours
            if local_date in booked_by_date:
                booked_by_date[local_date] += booking.duration_hours
            booked_by_court[booking.court_id] += booking.duration_hours

    by_date_items = [
        DailyOccupancyItem(
            date=d,
            booked_hours=booked_by_date[d],
            available_hours=avail_by_date[d],
            occupancy_pct=_compute_occupancy_pct(booked_by_date[d], avail_by_date[d]),
        )
        for d in sorted(avail_by_date)
    ]

    by_court_items = [
        CourtOccupancyItem(
            court_id=court.id,
            court_name=court.name,
            booked_hours=booked_by_court[court.id],
            available_hours=avail_by_court[court.id],
            occupancy_pct=_compute_occupancy_pct(
                booked_by_court[court.id], avail_by_court[court.id]
            ),
        )
        for court in active_courts
    ]

    return DashboardOccupancyResponse(
        start_date=resolved_start,
        end_date=resolved_end,
        timezone=BUSINESS_TIMEZONE_NAME,
        overall=OccupancyMetrics(
            booked_hours=booked_total,
            available_hours=total_available,
            occupancy_pct=_compute_occupancy_pct(booked_total, total_available),
        ),
        by_date=by_date_items,
        by_court=by_court_items,
    )
