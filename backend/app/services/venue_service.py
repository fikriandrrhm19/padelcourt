"""Public venue and court discovery service (D-014, D-021)."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from starlette import status

from app.core.errors import AppError
from app.models.enums import DayType
from app.models.venue import Court, Venue

REQUIRED_DAY_TYPES = {DayType.WEEKDAY.value, DayType.WEEKEND.value}
REQUIRED_DAYS_OF_WEEK = set(range(7))


def is_court_config_complete(court: Court) -> bool:
    """Return True iff court has both weekday/weekend pricing and all 7 schedule rows (D-021)."""
    day_types = {p.day_type for p in court.pricing}
    days_of_week = {h.day_of_week for h in court.operating_hours}
    return REQUIRED_DAY_TYPES.issubset(day_types) and REQUIRED_DAYS_OF_WEEK.issubset(days_of_week)


def list_active_venues(
    db: Session,
    *,
    area: str | None = None,
    search: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Venue]:
    """List active venues with optional area/search filtering and pagination."""
    stmt = select(Venue).where(Venue.is_active.is_(True))
    if area:
        stmt = stmt.where(Venue.area.ilike(f"%{area.strip()}%"))
    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.where(Venue.name.ilike(term) | Venue.address.ilike(term))
    stmt = stmt.order_by(Venue.id.asc()).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars().all())


def get_active_venue(db: Session, venue_id: int) -> Venue:
    """Return an active venue or raise 404 (D-014)."""
    venue = db.execute(
        select(Venue).where(Venue.id == venue_id, Venue.is_active.is_(True))
    ).scalar_one_or_none()
    if venue is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="VENUE_NOT_FOUND",
            detail="Venue tidak ditemukan.",
        )
    return venue


def list_active_courts_for_venue(db: Session, venue_id: int) -> list[Court]:
    """List active courts belonging to an active venue (404 if venue missing/inactive)."""
    get_active_venue(db, venue_id)
    stmt = (
        select(Court)
        .where(Court.venue_id == venue_id, Court.is_active.is_(True))
        .order_by(Court.id.asc())
    )
    return list(db.execute(stmt).scalars().all())


def get_active_court(db: Session, court_id: int) -> Court:
    """Return an active court under an active venue with pricing & schedule loaded (404 otherwise)."""
    court = (
        db.execute(
            select(Court)
            .options(
                joinedload(Court.venue),
                joinedload(Court.pricing),
                joinedload(Court.operating_hours),
            )
            .where(Court.id == court_id)
        )
        .unique()
        .scalar_one_or_none()
    )
    if court is None or not court.is_active or not court.venue.is_active:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURT_NOT_FOUND",
            detail="Lapangan tidak ditemukan.",
        )
    return court
