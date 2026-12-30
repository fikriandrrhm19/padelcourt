"""Startup configuration validation tests."""

import pytest
from app.core.config import Settings, validate_postgres_url
from app.db.session import build_engine
from pydantic import ValidationError

VALID_PG_URL = "postgresql+psycopg://app_user:secret@127.0.0.1:5432/padelcourt_test"
VALID_SECRET = "a-very-strong-test-secret-key-longer-than-32-chars"


def _make_settings(**overrides) -> Settings:
    payload = {
        "database_url": VALID_PG_URL,
        "jwt_secret_key": VALID_SECRET,
        "app_timezone": "Asia/Jakarta",
        "deposit_percent": 30,
        "_env_file": None,
    }
    payload.update(overrides)
    return Settings(**payload)


def test_valid_settings_parse_and_mask_password() -> None:
    settings = _make_settings(cors_origins="http://127.0.0.1:5173, http://localhost:5173")
    assert settings.app_timezone == "Asia/Jakarta"
    assert settings.cors_origins_list == ["http://127.0.0.1:5173", "http://localhost:5173"]
    assert "secret" not in settings.safe_database_target
    assert "***" in settings.safe_database_target


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "sqlite:///./padelcourt.db",
        "sqlite+pysqlite:///:memory:",
        "mysql+pymysql://user:pass@127.0.0.1:3306/db",
        "postgresql://user:pass@127.0.0.1:5432/",
        "not-a-valid-url",
    ],
)
def test_rejects_sqlite_and_invalid_database_urls(bad_url: str) -> None:
    with pytest.raises(ValidationError):
        _make_settings(database_url=bad_url)


def test_build_engine_explicitly_rejects_sqlite() -> None:
    with pytest.raises(ValueError, match="SQLite"):
        build_engine("sqlite:///:memory:")


def test_rejects_sqlite_test_database_url() -> None:
    with pytest.raises(ValidationError, match="SQLite"):
        _make_settings(test_database_url="sqlite:///./test.db")


@pytest.mark.parametrize(
    "bad_secret",
    [
        "",
        "too-short-secret",
        "CHANGE_ME_GENERATE_RANDOM_SECRET_LONG_ENOUGH_1234",
        "placeholder-secret-value-long-enough-1234567890",
    ],
)
def test_rejects_weak_or_placeholder_jwt_secret(bad_secret: str) -> None:
    with pytest.raises(ValidationError):
        _make_settings(jwt_secret_key=bad_secret)


def test_rejects_invalid_timezone() -> None:
    with pytest.raises(ValidationError, match="APP_TIMEZONE"):
        _make_settings(app_timezone="Mars/Olympus_Mons")


@pytest.mark.parametrize("percent", [0, 30, 100])
def test_accepts_valid_deposit_percentages_including_zero(percent: int) -> None:
    assert _make_settings(deposit_percent=percent).deposit_percent == percent


@pytest.mark.parametrize("percent", [-1, 101])
def test_rejects_out_of_range_deposit_percentage(percent: int) -> None:
    with pytest.raises(ValidationError):
        _make_settings(deposit_percent=percent)


def test_validate_postgres_url_accepts_plain_postgresql_scheme() -> None:
    url = "postgresql://user:pass@127.0.0.1:5432/padelcourt_test"
    assert validate_postgres_url(url, "TEST_DATABASE_URL") == url
