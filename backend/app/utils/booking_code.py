"""Booking code generator matching Decision D-019 (`PDL-YYYYMMDD-XXXXXX`)."""

import secrets
from datetime import datetime

from app.core.time import BUSINESS_TZ, to_business_tz

BOOKING_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
BOOKING_CODE_RANDOM_LENGTH = 6


def generate_booking_code(start_at: datetime) -> str:
    """Generate a human-readable booking code keyed to the local Asia/Jakarta date."""
    local_date = to_business_tz(start_at, BUSINESS_TZ).strftime("%Y%m%d")
    suffix = "".join(
        secrets.choice(BOOKING_CODE_ALPHABET) for _ in range(BOOKING_CODE_RANDOM_LENGTH)
    )
    return f"PDL-{local_date}-{suffix}"
