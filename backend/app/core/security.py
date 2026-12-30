"""Password hashing (bcrypt) and JWT token helpers — foundation only."""

from datetime import timedelta
from typing import Any

import bcrypt
import jwt

from app.core.config import Settings
from app.core.time import utc_now

MAX_BCRYPT_PASSWORD_BYTES = 72
MIN_PASSWORD_LENGTH = 8


def validate_password_policy(password: str) -> str:
    """Enforce minimum length and bcrypt's strict 72 UTF-8 byte ceiling."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password minimal {MIN_PASSWORD_LENGTH} karakter.")
    if len(password.encode("utf-8")) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError(f"Password maksimal {MAX_BCRYPT_PASSWORD_BYTES} byte UTF-8.")
    return password


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt directly (no passlib)."""
    validate_password_policy(password)
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    encoded = plain_password.encode("utf-8")
    if len(encoded) > MAX_BCRYPT_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(encoded, password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    subject: str | int,
    settings: Settings,
    *,
    role: str | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT bearer token with UTC `iat` and `exp` claims."""
    now = utc_now()
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if role is not None:
        payload["role"] = role
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate signature and expiry of a JWT bearer token."""
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "iat"]},
    )
