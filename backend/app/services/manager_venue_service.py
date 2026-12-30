"""Manager venue, court, pricing, and operating-hours CRUD service (D-021, D-026)."""

from decimal import Decimal

from fastapi import status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.time import BUSINESS_TZ, to_business_tz, utc_now
from app.models.booking import Booking
from app.models.enums import BLOCKING_BOOKING_STATUSES, DayType
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue
from app.schemas.venue import (
    CourtCreateRequest,
    CourtUpdateRequest,
    OperatingHourItemRequest,
    PricingItemRequest,
    VenueUpdateRequest,
)
from app.services.ownership import get_owned_court, get_owned_venue

REQUIRED_DAY_TYPES = {DayType.WEEKDAY.value, DayType.WEEKEND.value}
REQUIRED_DAYS_OF_WEEK = set(range(7))


def _get_owned_venue_or_404(db: Session, venue_id: int, manager: User, *, for_update: bool = False) -> Venue:
    """Return venue owned by `manager`, or raise 404 without leaking other managers' data."""
    stmt = select(Venue).where(Venue.id == venue_id, Venue.manager_id == manager.id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    venue = db.execute(stmt).scalar_one_or_none()
    if venue is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="VENUE_NOT_FOUND",
            detail="Venue tidak ditemukan.",
        )
    return venue


def _lock_owned_court_or_404(db: Session, court_id: int, manager: User) -> Court:
    """Lock target court row (`FOR UPDATE`) and verify parent venue ownership (404 otherwise)."""
    court = (
        db.execute(
            select(Court)
            .join(Court.venue)
            .options(joinedload(Court.venue))
            .where(Court.id == court_id, Venue.manager_id == manager.id)
            .with_for_update(of=Court)
            .execution_options(populate_existing=True)
        )
        .unique()
        .scalar_one_or_none()
    )
    if court is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURT_NOT_FOUND",
            detail="Lapangan tidak ditemukan.",
        )
    return court


def list_manager_venues(db: Session, manager: User) -> list[Venue]:
    """List all venues owned by the authenticated manager (active and inactive)."""
    return list(
        db.execute(
            select(Venue).where(Venue.manager_id == manager.id).order_by(Venue.id.asc())
        )
        .scalars()
        .all()
    )


def list_manager_venue_courts(db: Session, venue_id: int, manager: User) -> list[Court]:
    """List all courts on a venue owned by `manager` (404 missing, 403 cross-owner)."""
    get_owned_venue(db, venue_id, manager)
    return list(
        db.execute(select(Court).where(Court.venue_id == venue_id).order_by(Court.id.asc()))
        .scalars()
        .all()
    )


def get_manager_court_pricing(
    db: Session, court_id: int, manager: User
) -> list[CourtPricing]:
    """Return pricing entries for a court owned by `manager` (404 missing, 403 cross-owner)."""
    get_owned_court(db, court_id, manager)
    return list(
        db.execute(
            select(CourtPricing)
            .where(CourtPricing.court_id == court_id)
            .order_by(CourtPricing.day_type.asc())
        )
        .scalars()
        .all()
    )


def get_manager_court_operating_hours(
    db: Session, court_id: int, manager: User
) -> list[CourtOperatingHours]:
    """Return weekly operating hours for a court owned by `manager` (404 / 403)."""
    get_owned_court(db, court_id, manager)
    return list(
        db.execute(
            select(CourtOperatingHours)
            .where(CourtOperatingHours.court_id == court_id)
            .order_by(CourtOperatingHours.day_of_week.asc())
        )
        .scalars()
        .all()
    )


def delete_manager_court(db: Session, court_id: int, manager: User) -> None:
    """Delete an owned court without booking history, along with its pricing & schedule.

    Enforces D-014 (`404` missing, `403` cross-owner) and rejects deletion with `409`
    if any booking record references the court.
    """
    court = (
        db.execute(
            select(Court)
            .options(joinedload(Court.venue))
            .where(Court.id == court_id)
            .with_for_update(of=Court)
            .execution_options(populate_existing=True)
        )
        .unique()
        .scalar_one_or_none()
    )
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

    has_booking = (
        db.execute(select(Booking.id).where(Booking.court_id == court.id).limit(1))
        .scalar_one_or_none()
        is not None
    )
    if has_booking:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="COURT_HAS_BOOKINGS",
            detail="Lapangan tidak dapat dihapus karena sudah memiliki riwayat booking. Nonaktifkan saja.",
        )

    db.execute(delete(CourtPricing).where(CourtPricing.court_id == court.id))
    db.execute(delete(CourtOperatingHours).where(CourtOperatingHours.court_id == court.id))
    db.delete(court)
    db.commit()


def update_manager_venue(
    db: Session, venue_id: int, manager: User, payload: VenueUpdateRequest
) -> Venue:
    """Update metadata fields on a venue owned by `manager`."""
    venue = _get_owned_venue_or_404(db, venue_id, manager, for_update=True)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(venue, field, value)
    db.commit()
    db.refresh(venue)
    return venue


def create_manager_court(
    db: Session, venue_id: int, manager: User, payload: CourtCreateRequest
) -> Court:
    """Create a new court on an owned venue (always defaults to `is_active = False`, D-021)."""
    _get_owned_venue_or_404(db, venue_id, manager)
    court = Court(
        venue_id=venue_id,
        name=payload.name,
        description=payload.description,
        image_path=payload.image_path,
        is_active=False,
    )
    db.add(court)
    db.commit()
    db.refresh(court)
    return court


def _assert_court_config_complete(db: Session, court_id: int) -> None:
    """Verify weekday & weekend pricing and all 7 operating-hours rows exist (D-021)."""
    day_types = set(
        db.execute(select(CourtPricing.day_type).where(CourtPricing.court_id == court_id))
        .scalars()
        .all()
    )
    days_of_week = set(
        db.execute(
            select(CourtOperatingHours.day_of_week).where(CourtOperatingHours.court_id == court_id)
        )
        .scalars()
        .all()
    )
    missing: list[str] = []
    if not REQUIRED_DAY_TYPES.issubset(day_types):
        missing.append("harga hari kerja dan akhir pekan")
    if not REQUIRED_DAYS_OF_WEEK.issubset(days_of_week):
        missing.append("jadwal operasional lengkap 7 hari")
    if missing:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="COURT_NOT_CONFIGURED",
            detail=f"Lapangan belum dapat diaktifkan; lengkapi {', '.join(missing)}.",
        )


def update_manager_court(
    db: Session, court_id: int, manager: User, payload: CourtUpdateRequest
) -> Court:
    """Update court fields; enforce D-021 completeness transactionally when activating."""
    court = _lock_owned_court_or_404(db, court_id, manager)
    updates = payload.model_dump(exclude_unset=True)

    if updates.get("is_active") is True:
        _assert_court_config_complete(db, court.id)

    for field, value in updates.items():
        setattr(court, field, value)
    db.commit()
    db.refresh(court)
    return court


def replace_court_pricing(
    db: Session, court_id: int, manager: User, items: list[PricingItemRequest]
) -> list[CourtPricing]:
    """Validate and transactionally replace weekday and weekend whole-IDR pricing."""
    day_types = [item.day_type.value for item in items]
    if len(items) != 2 or len(set(day_types)) != 2 or set(day_types) != REQUIRED_DAY_TYPES:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_PRICING_PAYLOAD",
            detail="Harga wajib memuat tepat satu entri weekday dan satu entri weekend.",
        )

    court = _lock_owned_court_or_404(db, court_id, manager)
    existing = {
        row.day_type: row
        for row in db.execute(
            select(CourtPricing).where(CourtPricing.court_id == court.id)
        )
        .scalars()
        .all()
    }

    saved: list[CourtPricing] = []
    for item in items:
        key = item.day_type.value
        rate = Decimal(item.hourly_rate)
        if key in existing:
            existing[key].hourly_rate = rate
            saved.append(existing[key])
        else:
            row = CourtPricing(court_id=court.id, day_type=key, hourly_rate=rate)
            db.add(row)
            saved.append(row)

    db.commit()
    for row in saved:
        db.refresh(row)
    return sorted(saved, key=lambda r: r.day_type)


def _check_schedule_conflicts(
    db: Session, court_id: int, new_schedule_by_day: dict[int, OperatingHourItemRequest]
) -> None:
    """Reject schedule reduction/closure with 409 if active future bookings conflict (D-026)."""
    now_utc = utc_now()
    active_bookings = (
        db.execute(
            select(Booking).where(
                Booking.court_id == court_id,
                Booking.status.in_(BLOCKING_BOOKING_STATUSES),
                Booking.end_at > now_utc,
            )
        )
        .scalars()
        .all()
    )
    for booking in active_bookings:
        local_start = to_business_tz(booking.start_at, BUSINESS_TZ)
        local_end = to_business_tz(booking.end_at, BUSINESS_TZ)
        day_rule = new_schedule_by_day[local_start.weekday()]
        if day_rule.is_closed:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="SCHEDULE_CONFLICT_EXISTING_BOOKINGS",
                detail="Jadwal tidak dapat ditutup karena terdapat booking aktif pada hari tersebut.",
            )
        if (
            day_rule.open_time is None
            or day_rule.close_time is None
            or local_start.time() < day_rule.open_time
            or local_end.time() > day_rule.close_time
        ):
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="SCHEDULE_CONFLICT_EXISTING_BOOKINGS",
                detail="Jadwal baru memotong waktu booking aktif yang sudah ada.",
            )


def replace_court_operating_hours(
    db: Session, court_id: int, manager: User, items: list[OperatingHourItemRequest]
) -> list[CourtOperatingHours]:
    """Validate and transactionally replace all 7 weekly operating-hours rows (D-026)."""
    days = [item.day_of_week for item in items]
    if len(items) != 7 or len(set(days)) != 7 or set(days) != REQUIRED_DAYS_OF_WEEK:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_OPERATING_HOURS_PAYLOAD",
            detail="Jadwal operasional wajib memuat tepat 7 entri unik (day_of_week 0 sampai 6).",
        )

    schedule_by_day = {item.day_of_week: item for item in items}
    court = _lock_owned_court_or_404(db, court_id, manager)
    _check_schedule_conflicts(db, court.id, schedule_by_day)

    existing = {
        row.day_of_week: row
        for row in db.execute(
            select(CourtOperatingHours).where(CourtOperatingHours.court_id == court.id)
        )
        .scalars()
        .all()
    }

    saved: list[CourtOperatingHours] = []
    for day_idx in range(7):
        item = schedule_by_day[day_idx]
        if day_idx in existing:
            row = existing[day_idx]
            row.is_closed = item.is_closed
            row.open_time = item.open_time
            row.close_time = item.close_time
            saved.append(row)
        else:
            row = CourtOperatingHours(
                court_id=court.id,
                day_of_week=day_idx,
                is_closed=item.is_closed,
                open_time=item.open_time,
                close_time=item.close_time,
            )
            db.add(row)
            saved.append(row)

    db.commit()
    for row in saved:
        db.refresh(row)
    return sorted(saved, key=lambda r: r.day_of_week)
