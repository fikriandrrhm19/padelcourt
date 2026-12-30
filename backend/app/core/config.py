"""Centralized application settings with strict startup validation."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"
MIN_JWT_SECRET_LENGTH = 32
ALLOWED_POSTGRES_SCHEMES = frozenset({"postgresql", "postgresql+psycopg"})
ALLOWED_JWT_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})
PLACEHOLDER_MARKERS = ("CHANGE_ME", "YOUR_SECRET", "PLACEHOLDER")


def validate_postgres_url(value: str, field_name: str) -> str:
    """Ensure a database URL uses PostgreSQL and explicitly reject SQLite."""
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty.")
    try:
        parsed = make_url(cleaned)
    except ArgumentError as exc:
        raise ValueError(f"{field_name} is not a valid SQLAlchemy database URL.") from exc

    driver = parsed.drivername.lower()
    if driver.startswith("sqlite"):
        raise ValueError(f"{field_name} must use PostgreSQL; SQLite is not supported.")
    if driver not in ALLOWED_POSTGRES_SCHEMES:
        raise ValueError(
            f"{field_name} must use a PostgreSQL scheme (postgresql:// or postgresql+psycopg://), "
            f"got '{driver}'."
        )
    if not parsed.database:
        raise ValueError(f"{field_name} must specify a PostgreSQL database name.")
    return cleaned


class Settings(BaseSettings):
    """Application settings loaded from environment variables or root `.env`."""

    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "PadelCourt API"
    app_version: str = "0.2.0"
    app_env: Literal["development", "test", "production"] = "development"
    app_timezone: str = "Asia/Jakarta"

    deposit_percent: int = Field(default=30, ge=0, le=100)
    max_advance_booking_days: int = Field(default=60, ge=1, le=365)

    database_url: str
    test_database_url: str | None = None

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=5, le=1440)

    cors_origins: str = "http://127.0.0.1:5173"

    @field_validator("app_timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"Invalid APP_TIMEZONE: '{cleaned}'.") from exc
        return cleaned

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        return validate_postgres_url(value, "DATABASE_URL")

    @field_validator("test_database_url")
    @classmethod
    def validate_test_database_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return validate_postgres_url(value, "TEST_DATABASE_URL")

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        cleaned = value.strip()
        upper = cleaned.upper()
        if any(marker in upper for marker in PLACEHOLDER_MARKERS):
            raise ValueError("JWT_SECRET_KEY still contains a placeholder value.")
        if len(cleaned) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"JWT_SECRET_KEY must be at least {MIN_JWT_SECRET_LENGTH} characters long."
            )
        return cleaned

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if cleaned not in ALLOWED_JWT_ALGORITHMS:
            allowed = ", ".join(sorted(ALLOWED_JWT_ALGORITHMS))
            raise ValueError(f"JWT_ALGORITHM must be one of: {allowed}.")
        return cleaned

    @property
    def tzinfo(self) -> ZoneInfo:
        return ZoneInfo(self.app_timezone)

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def safe_database_target(self) -> str:
        """Database URL safe for logs/diagnostics (password masked)."""
        return make_url(self.database_url).render_as_string(hide_password=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings validated from the environment."""
    return Settings()
