"""Pytest fixtures strictly isolated to PostgreSQL TEST_DATABASE_URL."""

import os
from collections.abc import Generator

import pytest
from alembic import command
from alembic.config import Config
from app.api.deps import get_settings
from app.core.config import Settings, validate_postgres_url
from app.db.session import get_db
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


def _resolve_test_database_url() -> str:
    """Resolve TEST_DATABASE_URL strictly — never fall back to DATABASE_URL or SQLite."""
    env_test_url = os.environ.get("TEST_DATABASE_URL")
    base_settings = Settings()
    raw_test_url = env_test_url if env_test_url is not None else base_settings.test_database_url
    if not raw_test_url:
        raise RuntimeError(
            "TEST_DATABASE_URL must be explicitly set for backend tests. "
            "Refusing to fall back to DATABASE_URL or SQLite."
        )

    test_url = validate_postgres_url(raw_test_url, "TEST_DATABASE_URL")
    dev_parsed = make_url(base_settings.database_url)
    test_parsed = make_url(test_url)
    if (
        test_parsed.host == dev_parsed.host
        and test_parsed.port == dev_parsed.port
        and test_parsed.database == dev_parsed.database
    ):
        raise RuntimeError(
            "TEST_DATABASE_URL points to the same database as DATABASE_URL. "
            "Refusing to run tests against the development database."
        )
    return test_url


@pytest.fixture(scope="session")
def test_database_url() -> str:
    return _resolve_test_database_url()


@pytest.fixture(scope="session")
def test_settings(test_database_url: str) -> Settings:
    return Settings(
        app_env="test",
        database_url=test_database_url,
        test_database_url=test_database_url,
        jwt_secret_key="test-only-jwt-secret-key-at-least-32-characters-long",
        jwt_algorithm="HS256",
        app_timezone="Asia/Jakarta",
        deposit_percent=30,
    )


@pytest.fixture(scope="session")
def migrated_engine(test_database_url: str) -> Generator[Engine, None, None]:
    """Ensure TEST_DATABASE_URL is migrated to head once per test session."""
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.attributes["database_url"] = test_database_url
    alembic_cfg.attributes["skip_logging_config"] = True
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(test_database_url, pool_pre_ping=True, future=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(migrated_engine: Engine) -> Generator[Session, None, None]:
    """Provide an isolated transactional session rolled back after every test."""
    connection = migrated_engine.connect()
    outer_tx = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        autocommit=False,
    )
    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session, test_settings: Settings) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated test DB session and test settings."""
    app = create_app(test_settings)

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    def _override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_settings] = _override_get_settings

    with TestClient(app) as test_client:
        yield test_client
