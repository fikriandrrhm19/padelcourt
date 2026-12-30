"""Availability response schemas (endpoints deferred to Phase 4)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.models.enums import DayType

SlotReason = Literal["past", "booked", "exceeds_closing"]


class AvailabilitySlotRead(BaseModel):
    """One candidate booking slot (safe — exposes no customer/booking IDs)."""

    start_at: datetime
    end_at: datetime
    local_start: str
    local_end: str
    available: bool
    reason: SlotReason | None = None


class AvailabilityResponse(BaseModel):
    """Availability result for one court and local Asia/Jakarta date."""

    court_id: int
    date: date
    timezone: str = "Asia/Jakarta"
    is_closed: bool
    open_time: str | None = None
    close_time: str | None = None
    day_type: DayType
    hourly_rate: int
    duration_hours: int
    slots: list[AvailabilitySlotRead]
