"""Alembic migration upgrade/downgrade tests strictly on TEST_DATABASE_URL."""

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


def test_migration_roundtrip_preserves_btree_gist_and_exclusion_constraint(
    test_database_url: str,
) -> None:
    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = test_database_url
    cfg.attributes["skip_logging_config"] = True

    command.downgrade(cfg, "base")
    engine = create_engine(test_database_url, future=True)
    try:
        with engine.connect() as conn:
            tables_after_down = inspect(conn).get_table_names()
            assert "bookings" not in tables_after_down
            assert "payments" not in tables_after_down
            # Admin-managed btree_gist extension MUST remain installed.
            ext_exists = conn.execute(
                text("SELECT 1 FROM pg_extension WHERE extname = 'btree_gist'")
            ).scalar_one_or_none()
            assert ext_exists == 1

        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            tables_after_up = set(inspect(conn).get_table_names())
            assert {
                "users",
                "venues",
                "courts",
                "court_operating_hours",
                "court_pricing",
                "bookings",
                "payments",
            }.issubset(tables_after_up)

            excl_exists = conn.execute(
                text(
                    """
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'excl_bookings_no_overlap' AND contype = 'x'
                    """
                )
            ).scalar_one_or_none()
            assert excl_exists == 1
    finally:
        engine.dispose()
