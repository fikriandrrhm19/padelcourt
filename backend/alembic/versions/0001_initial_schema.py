"""Initial PadelCourt schema (Decisions D-006, D-013, D-017, D-021, D-022, D-023A).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-30 03:40:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OPERATING_HOURS_CHECK = """
(is_closed = true AND open_time IS NULL AND close_time IS NULL)
OR (
    is_closed = false
    AND open_time IS NOT NULL
    AND close_time IS NOT NULL
    AND open_time < close_time
    AND close_time <= TIME '23:00:00'
    AND EXTRACT(MINUTE FROM open_time) = 0
    AND EXTRACT(SECOND FROM open_time) = 0
    AND EXTRACT(MINUTE FROM close_time) = 0
    AND EXTRACT(SECOND FROM close_time) = 0
)
"""

BOOKING_WHOLE_HOUR_CHECK = """
EXTRACT(MINUTE FROM start_at AT TIME ZONE 'Asia/Jakarta') = 0
AND EXTRACT(SECOND FROM start_at AT TIME ZONE 'Asia/Jakarta') = 0
AND EXTRACT(MINUTE FROM end_at AT TIME ZONE 'Asia/Jakarta') = 0
AND EXTRACT(SECOND FROM end_at AT TIME ZONE 'Asia/Jakarta') = 0
"""

PAYMENT_STATUS_CONSISTENCY_CHECK = """
(
    status = 'unpaid'
    AND (
        amount_paid < deposit_amount
        OR (deposit_amount = 0 AND amount_paid = 0 AND total_amount > 0)
    )
)
OR (
    status = 'deposit_paid'
    AND amount_paid < total_amount
    AND (
        (deposit_amount > 0 AND amount_paid >= deposit_amount)
        OR (deposit_amount = 0 AND amount_paid > 0)
    )
)
OR (
    status = 'paid'
    AND amount_paid = total_amount
)
"""


def _require_btree_gist_extension() -> None:
    """Verify admin-installed `btree_gist` without calling CREATE EXTENSION."""
    bind = op.get_bind()
    exists = bind.execute(
        sa.text("SELECT 1 FROM pg_extension WHERE extname = 'btree_gist'")
    ).scalar_one_or_none()
    if exists != 1:
        raise RuntimeError(
            "Required PostgreSQL extension 'btree_gist' is not installed in this database. "
            "Ask the database administrator to run: CREATE EXTENSION IF NOT EXISTS btree_gist;"
        )


def upgrade() -> None:
    _require_btree_gist_extension()

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('customer', 'venue_manager')", name="ck_users_valid_role"),
        sa.CheckConstraint(
            "email = lower(btrim(email)) AND email <> ''", name="ck_users_normalized_email"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.create_table(
        "venues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("manager_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("area", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("facilities", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("rules", sa.Text(), nullable=True),
        sa.Column("image_path", sa.String(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "slug = lower(btrim(slug)) AND slug <> ''", name="ck_venues_normalized_slug"
        ),
        sa.ForeignKeyConstraint(
            ["manager_id"], ["users.id"], name="fk_venues_manager_id_users", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_venues"),
        sa.UniqueConstraint("slug", name="uq_venues_slug"),
    )
    op.create_index("ix_venues_is_active_area", "venues", ["is_active", "area"], unique=False)

    op.create_table(
        "courts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("venue_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("image_path", sa.String(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["venue_id"], ["venues.id"], name="fk_courts_venue_id_venues", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_courts"),
    )
    op.create_index("ix_courts_venue_id_is_active", "courts", ["venue_id", "is_active"], unique=False)

    op.create_table(
        "court_operating_hours",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("court_id", sa.Integer(), nullable=False),
        sa.Column("day_of_week", sa.SmallInteger(), nullable=False),
        sa.Column("open_time", sa.Time(), nullable=True),
        sa.Column("close_time", sa.Time(), nullable=True),
        sa.Column("is_closed", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "day_of_week BETWEEN 0 AND 6", name="ck_court_operating_hours_valid_day_of_week"
        ),
        sa.CheckConstraint(
            OPERATING_HOURS_CHECK, name="ck_court_operating_hours_valid_open_close_hours"
        ),
        sa.ForeignKeyConstraint(
            ["court_id"],
            ["courts.id"],
            name="fk_court_operating_hours_court_id_courts",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_court_operating_hours"),
        sa.UniqueConstraint("court_id", "day_of_week", name="uq_court_operating_hours_court_day"),
    )

    op.create_table(
        "court_pricing",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("court_id", sa.Integer(), nullable=False),
        sa.Column("day_type", sa.String(length=16), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(precision=12, scale=0), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "day_type IN ('weekday', 'weekend')", name="ck_court_pricing_valid_day_type"
        ),
        sa.CheckConstraint("hourly_rate > 0", name="ck_court_pricing_positive_hourly_rate"),
        sa.ForeignKeyConstraint(
            ["court_id"],
            ["courts.id"],
            name="fk_court_pricing_court_id_courts",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_court_pricing"),
        sa.UniqueConstraint("court_id", "day_type", name="uq_court_pricing_court_day_type"),
    )

    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("booking_code", sa.String(length=24), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("court_id", sa.Integer(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_hours", sa.SmallInteger(), nullable=False),
        sa.Column("hourly_rate_snapshot", sa.Numeric(precision=12, scale=0), nullable=False),
        sa.Column("total_price", sa.Numeric(precision=12, scale=0), nullable=False),
        sa.Column("status", sa.String(length=20), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("cancellation_note", sa.Text(), nullable=True),
        sa.Column("status_updated_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("duration_hours BETWEEN 1 AND 4", name="ck_bookings_valid_duration_hours"),
        sa.CheckConstraint("end_at > start_at", name="ck_bookings_end_after_start"),
        sa.CheckConstraint(
            "end_at = start_at + make_interval(hours => duration_hours)",
            name="ck_bookings_exact_duration_interval",
        ),
        sa.CheckConstraint(BOOKING_WHOLE_HOUR_CHECK, name="ck_bookings_whole_hour_jakarta"),
        sa.CheckConstraint("hourly_rate_snapshot > 0", name="ck_bookings_positive_rate_snapshot"),
        sa.CheckConstraint(
            "total_price = hourly_rate_snapshot * duration_hours",
            name="ck_bookings_consistent_total_price",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'confirmed', 'rejected', 'cancelled', 'completed')",
            name="ck_bookings_valid_status",
        ),
        sa.ForeignKeyConstraint(
            ["court_id"], ["courts.id"], name="fk_bookings_court_id_courts", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"], ["users.id"], name="fk_bookings_customer_id_users", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["status_updated_by"],
            ["users.id"],
            name="fk_bookings_status_updated_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_bookings"),
        sa.UniqueConstraint("booking_code", name="uq_bookings_booking_code"),
    )
    op.create_index(
        "ix_bookings_court_status_range",
        "bookings",
        ["court_id", "status", "start_at", "end_at"],
        unique=False,
    )
    op.create_index(
        "ix_bookings_customer_created",
        "bookings",
        ["customer_id", "created_at"],
        unique=False,
    )
    op.create_index("ix_bookings_status_start", "bookings", ["status", "start_at"], unique=False)
    op.execute(
        """
        ALTER TABLE bookings
        ADD CONSTRAINT excl_bookings_no_overlap
        EXCLUDE USING gist (
            court_id WITH =,
            tstzrange(start_at, end_at, '[)') WITH &&
        )
        WHERE (status IN ('pending', 'confirmed'));
        """
    )

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("booking_id", sa.Integer(), nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=0), nullable=False),
        sa.Column("deposit_amount", sa.Numeric(precision=12, scale=0), nullable=False),
        sa.Column(
            "amount_paid",
            sa.Numeric(precision=12, scale=0),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=20), server_default=sa.text("'unpaid'"), nullable=False),
        sa.Column("payment_note", sa.Text(), nullable=True),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("total_amount >= 0", name="ck_payments_non_negative_total"),
        sa.CheckConstraint(
            "deposit_amount >= 0 AND deposit_amount <= total_amount",
            name="ck_payments_valid_deposit_bounds",
        ),
        sa.CheckConstraint(
            "amount_paid >= 0 AND amount_paid <= total_amount",
            name="ck_payments_valid_amount_paid_bounds",
        ),
        sa.CheckConstraint(
            "status IN ('unpaid', 'deposit_paid', 'paid')", name="ck_payments_valid_status"
        ),
        sa.CheckConstraint(
            PAYMENT_STATUS_CONSISTENCY_CHECK, name="ck_payments_consistent_payment_status"
        ),
        sa.ForeignKeyConstraint(
            ["booking_id"],
            ["bookings.id"],
            name="fk_payments_booking_id_bookings",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name="fk_payments_updated_by_users", ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_payments"),
        sa.UniqueConstraint("booking_id", name="uq_payments_booking_id"),
    )


def downgrade() -> None:
    # Do NOT drop `btree_gist` — it is managed by the PostgreSQL administrator.
    op.drop_table("payments")
    op.drop_table("bookings")
    op.drop_table("court_pricing")
    op.drop_table("court_operating_hours")
    op.drop_table("courts")
    op.drop_table("venues")
    op.drop_table("users")
