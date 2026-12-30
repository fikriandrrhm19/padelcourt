"""Venue manager booking management & simulated payment endpoints (Phase 5 – Batch 2)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import DbSession, require_manager
from app.models.enums import BookingStatus
from app.models.user import User
from app.schemas.booking import (
    BookingListResponse,
    BookingRead,
    BookingStatusUpdateRequest,
    PaymentUpdateRequest,
)
from app.services.manager_booking_service import (
    list_manager_bookings,
    update_booking_payment,
    update_booking_status,
)

router = APIRouter(prefix="/manager/bookings", tags=["Manager"])


@router.get("", response_model=BookingListResponse, status_code=status.HTTP_200_OK)
def get_manager_bookings(
    db: DbSession,
    manager: Annotated[User, Depends(require_manager)],
    venue_id: Annotated[int | None, Query(gt=0)] = None,
    court_id: Annotated[int | None, Query(gt=0)] = None,
    target_date: Annotated[date | None, Query(alias="date")] = None,
    start_date: date | None = None,
    end_date: date | None = None,
    booking_status: Annotated[BookingStatus | None, Query(alias="status")] = None,
    q: Annotated[str | None, Query(max_length=50)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
) -> BookingListResponse:
    """List paginated bookings belonging only to venues owned by the authenticated manager."""
    items, total = list_manager_bookings(
        db,
        manager,
        venue_id=venue_id,
        court_id=court_id,
        target_date=target_date,
        start_date=start_date,
        end_date=end_date,
        status_filter=booking_status,
        q=q,
        page=page,
        page_size=page_size,
    )
    return BookingListResponse(items=items, total=total, page=page, page_size=page_size)


@router.patch(
    "/{booking_id}/status",
    response_model=BookingRead,
    status_code=status.HTTP_200_OK,
)
def patch_manager_booking_status(
    booking_id: int,
    payload: BookingStatusUpdateRequest,
    db: DbSession,
    manager: Annotated[User, Depends(require_manager)],
) -> BookingRead:
    """Transition a booking status following the approved lifecycle matrix."""
    return update_booking_status(db, booking_id, manager, payload)


@router.patch(
    "/{booking_id}/payment",
    response_model=BookingRead,
    status_code=status.HTTP_200_OK,
    tags=["Payments"],
)
def patch_manager_booking_payment(
    booking_id: int,
    payload: PaymentUpdateRequest,
    db: DbSession,
    manager: Annotated[User, Depends(require_manager)],
) -> BookingRead:
    """Record cumulative simulated payment amount_paid (Decision D-022)."""
    return update_booking_payment(db, booking_id, manager, payload)
