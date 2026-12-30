"""Manager venue, court, pricing, and operating-hours CRUD endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import DbSession, require_manager
from app.models.user import User
from app.schemas.venue import (
    CourtCreateRequest,
    CourtRead,
    CourtUpdateRequest,
    OperatingHourItemRequest,
    OperatingHourRead,
    PricingItemRequest,
    PricingRead,
    VenuePublicRead,
    VenueUpdateRequest,
)
from app.services.manager_venue_service import (
    create_manager_court,
    replace_court_operating_hours,
    replace_court_pricing,
    update_manager_court,
    update_manager_venue,
)

router = APIRouter(prefix="/manager", tags=["Manager"])

CurrentManager = Annotated[User, Depends(require_manager)]


@router.patch(
    "/venues/{venue_id}",
    response_model=VenuePublicRead,
    status_code=status.HTTP_200_OK,
)
def patch_manager_venue(
    venue_id: int,
    payload: VenueUpdateRequest,
    db: DbSession,
    manager: CurrentManager,
) -> VenuePublicRead:
    """Update metadata for a venue owned by the authenticated manager."""
    venue = update_manager_venue(db, venue_id, manager, payload)
    return VenuePublicRead.model_validate(venue)


@router.post(
    "/venues/{venue_id}/courts",
    response_model=CourtRead,
    status_code=status.HTTP_201_CREATED,
)
def post_manager_court(
    venue_id: int,
    payload: CourtCreateRequest,
    db: DbSession,
    manager: CurrentManager,
) -> CourtRead:
    """Create a court on an owned venue (defaults to `is_active = false`, D-021)."""
    court = create_manager_court(db, venue_id, manager, payload)
    return CourtRead.model_validate(court)


@router.patch(
    "/courts/{court_id}",
    response_model=CourtRead,
    status_code=status.HTTP_200_OK,
)
def patch_manager_court(
    court_id: int,
    payload: CourtUpdateRequest,
    db: DbSession,
    manager: CurrentManager,
) -> CourtRead:
    """Update or activate/deactivate a court (enforces D-021 completeness)."""
    court = update_manager_court(db, court_id, manager, payload)
    return CourtRead.model_validate(court)


@router.put(
    "/courts/{court_id}/pricing",
    response_model=list[PricingRead],
    status_code=status.HTTP_200_OK,
)
def put_court_pricing(
    court_id: int,
    payload: list[PricingItemRequest],
    db: DbSession,
    manager: CurrentManager,
) -> list[PricingRead]:
    """Replace weekday and weekend whole-IDR pricing for an owned court."""
    rows = replace_court_pricing(db, court_id, manager, payload)
    return [PricingRead(day_type=r.day_type, hourly_rate=int(r.hourly_rate)) for r in rows]


@router.put(
    "/courts/{court_id}/operating-hours",
    response_model=list[OperatingHourRead],
    status_code=status.HTTP_200_OK,
)
def put_court_operating_hours(
    court_id: int,
    payload: list[OperatingHourItemRequest],
    db: DbSession,
    manager: CurrentManager,
) -> list[OperatingHourRead]:
    """Replace all 7 weekly operating-hours entries for an owned court (D-026)."""
    rows = replace_court_operating_hours(db, court_id, manager, payload)
    return [OperatingHourRead.model_validate(r) for r in rows]
