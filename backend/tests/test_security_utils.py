"""Security, timezone, booking-code, and whole-IDR money helper tests."""

import re
from datetime import UTC, datetime, time, timedelta

import jwt
import pytest
from app.core.config import Settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.core.time import (
    BUSINESS_TZ,
    get_day_type,
    is_whole_hour_datetime,
    is_whole_hour_time,
    to_business_tz,
)
from app.models.enums import PaymentStatus
from app.utils.booking_code import generate_booking_code
from app.utils.money import calculate_deposit_amount, derive_payment_status


def _settings() -> Settings:
    return Settings(
        database_url="postgresql+psycopg://u:p@127.0.0.1:5432/padelcourt_test",
        jwt_secret_key="test-secret-key-with-more-than-thirty-two-chars",
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
        _env_file=None,
    )


def test_bcrypt_hash_and_verify() -> None:
    hashed = hash_password("SangatAman123!")
    assert hashed.startswith("$2")
    assert hashed != "SangatAman123!"
    assert verify_password("SangatAman123!", hashed) is True
    assert verify_password("SalahPassword!", hashed) is False


def test_password_policy_enforces_min_and_72_utf8_bytes() -> None:
    with pytest.raises(ValueError, match="minimal"):
        hash_password("short")
    # 19 four-byte emojis = 76 UTF-8 bytes (> 72 byte bcrypt limit)
    with pytest.raises(ValueError, match="72 byte"):
        hash_password("🔥" * 19)
    assert verify_password("🔥" * 19, hash_password("ValidPass123!")) is False


def test_jwt_create_decode_and_expiry() -> None:
    settings = _settings()
    token = create_access_token(42, settings, role="customer")
    decoded = decode_access_token(token, settings)
    assert decoded["sub"] == "42"
    assert decoded["role"] == "customer"

    expired = create_access_token(42, settings, expires_delta=timedelta(seconds=-10))
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired, settings)


def test_booking_code_uses_asia_jakarta_local_date() -> None:
    # Friday 2027-01-15 17:00 UTC == Saturday 2027-01-16 00:00 WIB
    utc_instant = datetime(2027, 1, 15, 17, 0, tzinfo=UTC)
    code = generate_booking_code(utc_instant)
    assert re.fullmatch(r"PDL-20270116-[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}", code)
    assert get_day_type(to_business_tz(utc_instant, BUSINESS_TZ).date()) == "weekend"


def test_whole_hour_validators() -> None:
    assert is_whole_hour_datetime(datetime(2027, 1, 15, 12, 0, tzinfo=UTC)) is True
    assert is_whole_hour_datetime(datetime(2027, 1, 15, 12, 30, tzinfo=UTC)) is False
    assert is_whole_hour_time(time(7, 0)) is True
    assert is_whole_hour_time(time(7, 30)) is False


def test_deposit_rounding_half_up_and_zero_percent() -> None:
    # 333335 * 30% = 100000.5 -> 100001 (ROUND_HALF_UP, not banker's rounding)
    assert calculate_deposit_amount(333335, 30) == 100001
    assert calculate_deposit_amount(500000, 30) == 150000
    assert calculate_deposit_amount(500000, 0) == 0


@pytest.mark.parametrize(
    ("total", "deposit", "paid", "expected"),
    [
        (500000, 150000, 0, PaymentStatus.UNPAID),
        (500000, 150000, 100000, PaymentStatus.UNPAID),
        (500000, 150000, 150000, PaymentStatus.DEPOSIT_PAID),
        (500000, 150000, 499999, PaymentStatus.DEPOSIT_PAID),
        (500000, 150000, 500000, PaymentStatus.PAID),
        # Zero-deposit scenarios
        (500000, 0, 0, PaymentStatus.UNPAID),
        (500000, 0, 100000, PaymentStatus.DEPOSIT_PAID),
        (500000, 0, 500000, PaymentStatus.PAID),
        # 100% deposit scenarios
        (500000, 500000, 499999, PaymentStatus.UNPAID),
        (500000, 500000, 500000, PaymentStatus.PAID),
        (0, 0, 0, PaymentStatus.PAID),
    ],
)
def test_derive_payment_status_matrix(
    total: int, deposit: int, paid: int, expected: PaymentStatus
) -> None:
    assert derive_payment_status(paid, deposit, total) is expected
