"""Booking and simulated payment schemas (endpoints deferred to Phase 5)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.time import ensure_aware, is_whole_hour_datetime
from app.models.enums import BookingStatus, PaymentStatus
from app.schemas.common import StrictInputModel, WholeIdr


class BookingCreateRequest(StrictInputModel):
    """Customer booking creation payload (never accepts prices, status, or customer_id)."""

    court_id: int = Field(gt=0)
    start_at: datetime
    duration_hours: int = Field(ge=1, le=4)

    @field_validator("start_at")
    @classmethod
    def validate_start_at(cls, value: datetime) -> datetime:
        aware = ensure_aware(value, "start_at")
        if not is_whole_hour_datetime(aware):
            raise ValueError("start_at harus berada pada batas jam penuh (HH:00) WIB.")
        return aware


class BookingCancelRequest(StrictInputModel):
    """Optional cancellation note payload."""

    cancellation_note: str | None = Field(default=None, max_length=500)


class BookingStatusUpdateRequest(StrictInputModel):
    """Manager booking status transition payload."""

    status: BookingStatus
    cancellation_note: str | None = Field(default=None, max_length=500)


class PaymentUpdateRequest(StrictInputModel):
    """Manager cumulative simulated payment update payload (Decision D-022)."""

    amount_paid: WholeIdr
    payment_note: str | None = Field(default=None, max_length=500)


class PaymentRead(BaseModel):
    """Payment summary response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    total_amount: int
    deposit_amount: int
    amount_paid: int
    status: PaymentStatus
    payment_note: str | None = None
    updated_by: int | None = None
    updated_at: datetime


class BookingRead(BaseModel):
    """Booking response schema (payment typed nullable defensively)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_code: str
    customer_id: int
    court_id: int
    start_at: datetime
    end_at: datetime
    duration_hours: int
    hourly_rate_snapshot: int
    total_price: int
    status: BookingStatus
    cancellation_note: str | None = None
    status_updated_by: int | None = None
    payment: PaymentRead | None = None
    created_at: datetime
    updated_at: datetime


class BookingListResponse(BaseModel):
    """Paginated booking list response matching the REST API contract."""

    items: list[BookingRead]
    total: int
    page: int
    page_size: int
