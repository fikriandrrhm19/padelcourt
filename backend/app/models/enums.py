"""Shared domain enums stored as constrained VARCHAR values in PostgreSQL."""

from enum import StrEnum


class UserRole(StrEnum):
    CUSTOMER = "customer"
    VENUE_MANAGER = "venue_manager"


class DayType(StrEnum):
    WEEKDAY = "weekday"
    WEEKEND = "weekend"


class BookingStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class PaymentStatus(StrEnum):
    UNPAID = "unpaid"
    DEPOSIT_PAID = "deposit_paid"
    PAID = "paid"


BLOCKING_BOOKING_STATUSES: tuple[str, ...] = (
    BookingStatus.PENDING.value,
    BookingStatus.CONFIRMED.value,
)
