"""Customer booking endpoints (Phase 5 – Batch 1 & Batch 2)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import AppSettings, DbSession, get_current_user, require_customer
from app.models.enums import BookingStatus
from app.models.user import User
from app.schemas.booking import (
    BookingCancelRequest,
    BookingCreateRequest,
    BookingListResponse,
    BookingRead,
)
from app.services.booking_service import (
    cancel_customer_booking,
    create_customer_booking,
    get_booking_detail,
    list_customer_bookings,
)

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreateRequest,
    db: DbSession,
    settings: AppSettings,
    customer: Annotated[User, Depends(require_customer)],
) -> BookingRead:
    """Create a new pending booking for the authenticated customer."""
    return create_customer_booking(
        db,
        customer,
        payload,
        deposit_percent=settings.deposit_percent,
        max_advance_days=settings.max_advance_booking_days,
    )


@router.get("/me", response_model=BookingListResponse, status_code=status.HTTP_200_OK)
def get_my_bookings(
    db: DbSession,
    customer: Annotated[User, Depends(require_customer)],
    booking_status: Annotated[BookingStatus | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
) -> BookingListResponse:
    """List paginated bookings belonging to the authenticated customer."""
    items, total = list_customer_bookings(
        db,
        customer,
        status_filter=booking_status,
        page=page,
        page_size=page_size,
    )
    return BookingListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{booking_id}", response_model=BookingRead, status_code=status.HTTP_200_OK)
def read_booking_detail(
    booking_id: int,
    db: DbSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> BookingRead:
    """Return booking detail for the owning customer or assigned venue manager."""
    return get_booking_detail(db, booking_id, current_user)


@router.patch("/{booking_id}/cancel", response_model=BookingRead, status_code=status.HTTP_200_OK)
def cancel_booking(
    booking_id: int,
    db: DbSession,
    customer: Annotated[User, Depends(require_customer)],
    payload: BookingCancelRequest | None = None,
) -> BookingRead:
    """Cancel an authenticated customer's own pending booking."""
    return cancel_customer_booking(db, booking_id, customer, payload)
