"""Timezone-aware clock and Asia/Jakarta business-time utilities."""

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

BUSINESS_TIMEZONE_NAME = "Asia/Jakarta"
BUSINESS_TZ = ZoneInfo(BUSINESS_TIMEZONE_NAME)


def utc_now() -> datetime:
    """Return current timezone-aware UTC instant (centralized for testability)."""
    return datetime.now(tz=UTC)


def ensure_aware(value: datetime, field_name: str = "timestamp") -> datetime:
    """Ensure a datetime carries timezone information (reject naive inputs)."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must include timezone information.")
    return value


def to_utc(value: datetime) -> datetime:
    """Convert a timezone-aware datetime to UTC."""
    return ensure_aware(value).astimezone(UTC)


def to_business_tz(value: datetime, tz: ZoneInfo = BUSINESS_TZ) -> datetime:
    """Convert a timezone-aware datetime to the configured business timezone."""
    return ensure_aware(value).astimezone(tz)


def is_whole_hour_datetime(value: datetime, tz: ZoneInfo = BUSINESS_TZ) -> bool:
    """Check whether a timezone-aware instant aligns to HH:00:00.000000 in business TZ."""
    local = to_business_tz(value, tz)
    return local.minute == 0 and local.second == 0 and local.microsecond == 0


def is_whole_hour_time(value: time) -> bool:
    """Check whether a local wall-clock time aligns to HH:00:00.000000."""
    return value.minute == 0 and value.second == 0 and value.microsecond == 0


def get_day_type(local_date: date) -> str:
    """Classify local Asia/Jakarta date as `weekday` (Mon–Fri) or `weekend` (Sat–Sun)."""
    return "weekend" if local_date.weekday() >= 5 else "weekday"
