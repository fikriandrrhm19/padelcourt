"""Venue, court, pricing, and operating-hours schemas (D-021, D-023 Option A)."""

from datetime import time

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.time import is_whole_hour_time
from app.models.enums import DayType
from app.schemas.common import PositiveWholeIdr, StrictInputModel


class VenuePublicRead(BaseModel):
    """Public representation of an active padel venue."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    area: str
    address: str
    description: str | None = None
    facilities: list[str] | None = None
    rules: str | None = None
    image_path: str | None = None
    is_active: bool


class VenueUpdateRequest(StrictInputModel):
    """Manager venue metadata update payload (D-023 Option A)."""

    name: str | None = Field(default=None, min_length=2, max_length=160)
    address: str | None = Field(default=None, min_length=4, max_length=1000)
    area: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    facilities: list[str] | None = None
    rules: str | None = Field(default=None, max_length=3000)
    image_path: str | None = Field(default=None, max_length=500)


class CourtCreateRequest(StrictInputModel):
    """Create court payload (defaults inactive per D-021)."""

    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    image_path: str | None = Field(default=None, max_length=500)


class CourtUpdateRequest(StrictInputModel):
    """Update or activate/deactivate court payload."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    image_path: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None


class CourtRead(BaseModel):
    """Court read schema."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    venue_id: int
    name: str
    description: str | None = None
    image_path: str | None = None
    is_active: bool


class PricingItemRequest(StrictInputModel):
    """One day-type pricing entry (whole IDR > 0)."""

    day_type: DayType
    hourly_rate: PositiveWholeIdr


class PricingRead(BaseModel):
    """Read schema for court pricing."""

    model_config = ConfigDict(from_attributes=True)

    day_type: DayType
    hourly_rate: int


class OperatingHourItemRequest(StrictInputModel):
    """One weekly schedule entry aligned to whole hours (`<= 23:00` WIB)."""

    day_of_week: int = Field(ge=0, le=6)
    is_closed: bool = False
    open_time: time | None = None
    close_time: time | None = None

    @model_validator(mode="after")
    def validate_hours(self) -> "OperatingHourItemRequest":
        if self.is_closed:
            if self.open_time is not None or self.close_time is not None:
                raise ValueError("open_time dan close_time harus kosong saat hari tutup.")
            return self
        if self.open_time is None or self.close_time is None:
            raise ValueError("open_time dan close_time wajib diisi saat hari buka.")
        if not is_whole_hour_time(self.open_time) or not is_whole_hour_time(self.close_time):
            raise ValueError("Jam operasional harus berada pada batas jam penuh (HH:00).")
        if self.open_time >= self.close_time:
            raise ValueError("open_time harus lebih awal dari close_time.")
        if self.close_time > time(23, 0):
            raise ValueError("close_time maksimum adalah 23:00 WIB pada MVP.")
        return self


class OperatingHourRead(BaseModel):
    """Read schema for weekly operating hours."""

    model_config = ConfigDict(from_attributes=True)

    day_of_week: int
    is_closed: bool
    open_time: time | None = None
    close_time: time | None = None
