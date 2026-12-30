"""Alembic migration environment (PostgreSQL-only, supports programmatic URL override)."""

from logging.config import fileConfig

import app.models  # noqa: F401  # Register all ORM tables on Base.metadata
from alembic import context
from app.core.config import get_settings, validate_postgres_url
from app.db.base import Base
from sqlalchemy import create_engine, pool

config = context.config

if config.config_file_name is not None and not config.attributes.get("skip_logging_config"):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def resolve_database_url() -> str:
    """Resolve database URL directly without ConfigParser `%` interpolation pitfalls."""
    override_url = config.attributes.get("database_url")
    if override_url:
        return validate_postgres_url(str(override_url), "ALEMBIC_DATABASE_URL")
    return get_settings().database_url


def run_migrations_offline() -> None:
    """Run migrations in offline SQL generation mode."""
    url = resolve_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live PostgreSQL connection."""
    connection = config.attributes.get("connection")
    if connection is not None:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(resolve_database_url(), poolclass=pool.NullPool)
    try:
        with engine.connect() as conn:
            context.configure(
                connection=conn,
                target_metadata=target_metadata,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
