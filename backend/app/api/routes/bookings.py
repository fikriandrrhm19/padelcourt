"""Customer booking endpoints (Phase 5 – Batch 1: creation)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import AppSettings, DbSession, require_customer
from app.models.user import User
from app.schemas.booking import BookingCreateRequest, BookingRead
from app.services.booking_service import create_customer_booking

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
