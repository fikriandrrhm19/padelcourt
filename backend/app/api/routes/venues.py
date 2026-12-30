"""Public read-only venue and court discovery endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status
from pydantic import Field

from app.api.deps import AppSettings, DbSession
from app.schemas.availability import AvailabilityResponse
from app.schemas.venue import CourtRead, OperatingHourRead, PricingRead, VenuePublicRead
from app.services.availability_service import calculate_court_availability
from app.services.venue_service import (
    get_active_court,
    get_active_venue,
    list_active_courts_for_venue,
    list_active_venues,
)

router = APIRouter(tags=["Venues"])


class CourtDetailRead(CourtRead):
    """Public court detail including integer IDR pricing and weekly operating hours."""

    pricing: list[PricingRead] = Field(default_factory=list)
    operating_hours: list[OperatingHourRead] = Field(default_factory=list)


@router.get("/venues", response_model=list[VenuePublicRead], status_code=status.HTTP_200_OK)
def get_venues(
    db: DbSession,
    area: str | None = Query(default=None, max_length=120),
    search: str | None = Query(default=None, max_length=160),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[VenuePublicRead]:
    """List active padel venues."""
    venues = list_active_venues(db, area=area, search=search, limit=limit, offset=offset)
    return [VenuePublicRead.model_validate(v) for v in venues]


@router.get(
    "/venues/{venue_id}",
    response_model=VenuePublicRead,
    status_code=status.HTTP_200_OK,
)
def get_venue_detail(venue_id: int, db: DbSession) -> VenuePublicRead:
    """Return details for one active venue (404 if missing or inactive)."""
    venue = get_active_venue(db, venue_id)
    return VenuePublicRead.model_validate(venue)


@router.get(
    "/venues/{venue_id}/courts",
    response_model=list[CourtRead],
    status_code=status.HTTP_200_OK,
)
def get_venue_courts(venue_id: int, db: DbSession) -> list[CourtRead]:
    """List active courts for an active venue (404 if venue missing or inactive)."""
    courts = list_active_courts_for_venue(db, venue_id)
    return [CourtRead.model_validate(c) for c in courts]


@router.get(
    "/courts/{court_id}",
    response_model=CourtDetailRead,
    status_code=status.HTTP_200_OK,
)
def get_court_detail(court_id: int, db: DbSession) -> CourtDetailRead:
    """Return details for one active court under an active venue (404 otherwise)."""
    court = get_active_court(db, court_id)
    pricing_items = [
        PricingRead(day_type=p.day_type, hourly_rate=int(p.hourly_rate))
        for p in sorted(court.pricing, key=lambda x: x.day_type)
    ]
    hour_items = [
        OperatingHourRead.model_validate(h)
        for h in sorted(court.operating_hours, key=lambda x: x.day_of_week)
    ]
    return CourtDetailRead(
        id=court.id,
        venue_id=court.venue_id,
        name=court.name,
        description=court.description,
        image_path=court.image_path,
        is_active=court.is_active,
        pricing=pricing_items,
        operating_hours=hour_items,
    )


@router.get(
    "/courts/{court_id}/availability",
    response_model=AvailabilityResponse,
    status_code=status.HTTP_200_OK,
    tags=["Availability"],
)
def get_court_availability(
    court_id: int,
    db: DbSession,
    settings: AppSettings,
    target_date: Annotated[date, Query(alias="date")],
    duration_hours: Annotated[int, Query(ge=1, le=4)] = 1,
) -> AvailabilityResponse:
    """Return dynamic Asia/Jakarta slot availability for one active court."""
    return calculate_court_availability(
        db,
        court_id,
        target_date,
        duration_hours,
        max_advance_days=settings.max_advance_booking_days,
    )
