"""PostgreSQL constraint, anti-clash exclusion, locking, and payment CHECK tests."""

from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

import pytest
from app.models import (
    Booking,
    Court,
    CourtOperatingHours,
    CourtPricing,
    Payment,
    User,
    Venue,
)
from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, joinedload


def _seed_graph(session: Session) -> tuple[User, User, Venue, Court]:
    manager = User(
        full_name="Manager Satu",
        email="manager1@example.test",
        password_hash="$2b$12$placeholderhashvalueforconstraintstestonly1234567890",
        role="venue_manager",
    )
    customer = User(
        full_name="Customer Satu",
        email="customer1@example.test",
        password_hash="$2b$12$placeholderhashvalueforconstraintstestonly1234567890",
        role="customer",
    )
    session.add_all([manager, customer])
    session.flush()

    venue = Venue(
        manager_id=manager.id,
        name="Venue Uji",
        slug="venue-uji",
        address="Jl. Uji No. 1",
        area="Jakarta Selatan",
        facilities=["Parkir", "Ruang Ganti"],
        rules="Gunakan sepatu olahraga indoor.",
    )
    session.add(venue)
    session.flush()

    court = Court(venue_id=venue.id, name="Court 1")
    session.add(court)
    session.flush()
    return manager, customer, venue, court


def _assert_integrity_error(session: Session, action) -> IntegrityError:
    with pytest.raises(IntegrityError) as exc_info, session.begin_nested():
        action()
        session.flush()
    return exc_info.value


def test_court_defaults_inactive_and_venue_option_a_fields(db_session: Session) -> None:
    _mgr, _cust, venue, court = _seed_graph(db_session)
    db_session.refresh(court)
    assert court.is_active is False  # D-021
    assert venue.facilities == ["Parkir", "Ruang Ganti"]  # D-023 Option A
    assert venue.rules is not None
    assert venue.image_path is None


def test_venue_slug_unique_and_normalized(db_session: Session) -> None:
    manager, _cust, _venue, _court = _seed_graph(db_session)
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Venue(
                manager_id=manager.id,
                name="Duplicate Slug",
                slug="venue-uji",
                address="Addr",
                area="Area",
            )
        ),
    )
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Venue(
                manager_id=manager.id,
                name="Uppercase Slug",
                slug="Venue-Bad",
                address="Addr",
                area="Area",
            )
        ),
    )


def test_operating_hours_and_pricing_constraints(db_session: Session) -> None:
    _mgr, _cust, _venue, court = _seed_graph(db_session)
    db_session.add(
        CourtOperatingHours(
            court_id=court.id,
            day_of_week=0,
            is_closed=True,
            open_time=None,
            close_time=None,
        )
    )
    db_session.add(
        CourtPricing(court_id=court.id, day_type="weekday", hourly_rate=Decimal(250000))
    )
    db_session.flush()

    # Closed day with non-null time fails
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            CourtOperatingHours(
                court_id=court.id,
                day_of_week=1,
                is_closed=True,
                open_time=time(7, 0),
                close_time=time(22, 0),
            )
        ),
    )
    # Non-whole-hour schedule fails
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            CourtOperatingHours(
                court_id=court.id,
                day_of_week=2,
                is_closed=False,
                open_time=time(7, 30),
                close_time=time(22, 0),
            )
        ),
    )
    # close_time past 23:00 fails
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            CourtOperatingHours(
                court_id=court.id,
                day_of_week=3,
                is_closed=False,
                open_time=time(7, 0),
                close_time=time(23, 30),
            )
        ),
    )
    # Zero hourly_rate fails
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            CourtPricing(court_id=court.id, day_type="weekend", hourly_rate=Decimal(0))
        ),
    )


def test_booking_half_open_adjacent_allowed_and_overlap_rejected(db_session: Session) -> None:
    _mgr, customer, venue, court1 = _seed_graph(db_session)
    court2 = Court(venue_id=venue.id, name="Court 2", is_active=True)
    db_session.add(court2)
    db_session.flush()

    base = datetime(2027, 1, 15, 2, 0, tzinfo=UTC)  # 09:00 WIB
    b1 = Booking(
        booking_code="PDL-20270115-AAA001",
        customer_id=customer.id,
        court_id=court1.id,
        start_at=base,
        end_at=base + timedelta(hours=1),
        duration_hours=1,
        hourly_rate_snapshot=Decimal(250000),
        total_price=Decimal(250000),
        status="pending",
    )
    # Adjacent [10:00, 11:00) on same court MUST succeed under `[)` semantics.
    b2 = Booking(
        booking_code="PDL-20270115-AAA002",
        customer_id=customer.id,
        court_id=court1.id,
        start_at=base + timedelta(hours=1),
        end_at=base + timedelta(hours=2),
        duration_hours=1,
        hourly_rate_snapshot=Decimal(250000),
        total_price=Decimal(250000),
        status="confirmed",
    )
    # Same slot on different court MUST succeed.
    b3 = Booking(
        booking_code="PDL-20270115-AAA003",
        customer_id=customer.id,
        court_id=court2.id,
        start_at=base,
        end_at=base + timedelta(hours=1),
        duration_hours=1,
        hourly_rate_snapshot=Decimal(250000),
        total_price=Decimal(250000),
        status="pending",
    )
    # Non-blocking cancelled booking overlapping b1 MUST succeed.
    b_cancelled = Booking(
        booking_code="PDL-20270115-AAA004",
        customer_id=customer.id,
        court_id=court1.id,
        start_at=base,
        end_at=base + timedelta(hours=2),
        duration_hours=2,
        hourly_rate_snapshot=Decimal(250000),
        total_price=Decimal(500000),
        status="cancelled",
    )
    db_session.add_all([b1, b2, b3, b_cancelled])
    db_session.flush()

    # Overlapping active booking on same court MUST raise PostgreSQL ExclusionViolation (23P01).
    err = _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Booking(
                booking_code="PDL-20270115-AAA005",
                customer_id=customer.id,
                court_id=court1.id,
                start_at=base,
                end_at=base + timedelta(hours=2),
                duration_hours=2,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(500000),
                status="pending",
            )
        ),
    )
    assert err.orig.sqlstate == "23P01"


def test_booking_whole_hour_jakarta_enforced_on_start_and_end(db_session: Session) -> None:
    _mgr, customer, _venue, court = _seed_graph(db_session)
    # 09:30–10:30 WIB (duration is 1 hour, but NOT aligned to whole hours!)
    start_bad = datetime(2027, 1, 15, 2, 30, tzinfo=UTC)
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Booking(
                booking_code="PDL-20270115-BAD001",
                customer_id=customer.id,
                court_id=court.id,
                start_at=start_bad,
                end_at=start_bad + timedelta(hours=1),
                duration_hours=1,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(250000),
                status="pending",
            )
        ),
    )
    # Whole-hour start, mismatched non-whole-hour end
    start_ok = datetime(2027, 1, 15, 2, 0, tzinfo=UTC)
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Booking(
                booking_code="PDL-20270115-BAD002",
                customer_id=customer.id,
                court_id=court.id,
                start_at=start_ok,
                end_at=start_ok + timedelta(minutes=90),
                duration_hours=1,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(250000),
                status="pending",
            )
        ),
    )


def test_payment_zero_deposit_and_status_consistency_checks(db_session: Session) -> None:
    _mgr, customer, _venue, court = _seed_graph(db_session)
    base = datetime(2027, 1, 15, 5, 0, tzinfo=UTC)

    def _new_booking(code: str, offset_h: int) -> Booking:
        b = Booking(
            booking_code=code,
            customer_id=customer.id,
            court_id=court.id,
            start_at=base + timedelta(hours=offset_h),
            end_at=base + timedelta(hours=offset_h + 1),
            duration_hours=1,
            hourly_rate_snapshot=Decimal(500000),
            total_price=Decimal(500000),
            status="pending",
        )
        db_session.add(b)
        db_session.flush()
        return b

    b_zero_unpaid = _new_booking("PDL-20270115-PAY001", 0)
    b_zero_partial = _new_booking("PDL-20270115-PAY002", 1)
    b_zero_paid = _new_booking("PDL-20270115-PAY003", 2)
    b_bad = _new_booking("PDL-20270115-PAY004", 3)

    # Zero deposit + 0 paid -> unpaid (updated_by & payment_note nullable)
    db_session.add(
        Payment(
            booking_id=b_zero_unpaid.id,
            total_amount=Decimal(500000),
            deposit_amount=Decimal(0),
            amount_paid=Decimal(0),
            status="unpaid",
            updated_by=None,
            payment_note=None,
        )
    )
    # Zero deposit + partial paid -> deposit_paid
    db_session.add(
        Payment(
            booking_id=b_zero_partial.id,
            total_amount=Decimal(500000),
            deposit_amount=Decimal(0),
            amount_paid=Decimal(100000),
            status="deposit_paid",
            payment_note="Cicilan pertama",
        )
    )
    # Zero deposit + full paid -> paid
    db_session.add(
        Payment(
            booking_id=b_zero_paid.id,
            total_amount=Decimal(500000),
            deposit_amount=Decimal(0),
            amount_paid=Decimal(500000),
            status="paid",
        )
    )
    db_session.flush()

    # Zero deposit + 0 paid MUST NOT allow status='deposit_paid'
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Payment(
                booking_id=b_bad.id,
                total_amount=Decimal(500000),
                deposit_amount=Decimal(0),
                amount_paid=Decimal(0),
                status="deposit_paid",
            )
        ),
    )
    # Zero deposit + partial paid MUST NOT allow status='unpaid'
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Payment(
                booking_id=b_bad.id,
                total_amount=Decimal(500000),
                deposit_amount=Decimal(0),
                amount_paid=Decimal(100000),
                status="unpaid",
            )
        ),
    )
    # amount_paid > total_amount rejected
    _assert_integrity_error(
        db_session,
        lambda: db_session.add(
            Payment(
                booking_id=b_bad.id,
                total_amount=Decimal(500000),
                deposit_amount=Decimal(150000),
                amount_paid=Decimal(500001),
                status="paid",
            )
        ),
    )


def test_court_row_lock_serializes_concurrent_connections(migrated_engine: Engine) -> None:
    """Verify per-court `SELECT ... FOR UPDATE` with `populate_existing` locks cleanly."""
    with Session(migrated_engine) as setup_session:
        manager = User(
            full_name="Lock Manager",
            email="lockmgr@example.test",
            password_hash="$2b$12$placeholderhashvalueforconstraintstestonly1234567890",
            role="venue_manager",
        )
        setup_session.add(manager)
        setup_session.flush()
        venue = Venue(
            manager_id=manager.id,
            name="Lock Venue",
            slug="lock-venue",
            address="Jl. Lock",
            area="Jakarta",
        )
        setup_session.add(venue)
        setup_session.flush()
        court = Court(venue_id=venue.id, name="Lock Court")
        setup_session.add(court)
        setup_session.commit()
        court_id = court.id
        venue_id = venue.id
        manager_id = manager.id

    try:
        with Session(migrated_engine) as tx1, Session(migrated_engine) as tx2:
            locked = tx1.execute(
                select(Court)
                .options(joinedload(Court.venue))
                .where(Court.id == court_id)
                .with_for_update(of=Court)
                .execution_options(populate_existing=True)
            ).scalar_one()
            assert locked.id == court_id

            with pytest.raises(OperationalError):
                tx2.execute(
                    select(Court).where(Court.id == court_id).with_for_update(nowait=True)
                ).scalar_one()
            tx2.rollback()
            tx1.rollback()
    finally:
        with Session(migrated_engine) as cleanup:
            cleanup.query(Court).filter(Court.id == court_id).delete()
            cleanup.query(Venue).filter(Venue.id == venue_id).delete()
            cleanup.query(User).filter(User.id == manager_id).delete()
            cleanup.commit()
