"""PostgreSQL engine, session factory, and FastAPI dependency injection."""

from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings, validate_postgres_url


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy 2.x PostgreSQL engine (strictly rejects SQLite)."""
    validated_url = validate_postgres_url(database_url, "DATABASE_URL")
    return create_engine(
        validated_url,
        pool_pre_ping=True,
        future=True,
    )


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Lazily initialize the process-wide PostgreSQL engine from settings."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = build_engine(settings.database_url)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Lazily initialize the SQLAlchemy sessionmaker."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=True,
            class_=Session,
        )
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """Provide one scoped SQLAlchemy session per FastAPI request."""
    session = get_session_factory()()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def ping_database(session: Session) -> bool:
    """Check PostgreSQL connectivity for the `/api/health` readiness endpoint."""
    result = session.execute(text("SELECT 1")).scalar_one()
    return result == 1
