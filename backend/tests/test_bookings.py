"""PostgreSQL-backed customer booking creation and concurrency tests (Phase 5 Batch 1)."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import create_access_token, hash_password
from app.core.time import BUSINESS_TZ, to_business_tz, utc_now
from app.models.booking import Booking, Payment
from app.models.enums import DayType, PaymentStatus, UserRole
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue
from app.schemas.booking import BookingCreateRequest
from app.services.booking_service import create_customer_booking


def _auth_header(user: User, test_settings) -> dict[str, str]:
    token = create_access_token(user.id, test_settings, role=user.role)
    return {"Authorization": f"Bearer {token}"}


def _next_weekday(weekday: int) -> date:
    today = to_business_tz(utc_now(), BUSINESS_TZ).date()
    days_ahead = (weekday - today.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return today + timedelta(days=days_ahead)


def _seed_booking_fixture(
    db: Session,
    *,
    venue_active: bool = True,
    court_active: bool = True,
    with_pricing: bool = True,
    weekday_rate: int = 250_000,
    weekend_rate: int = 350_000,
    open_t: time = time(8, 0),
    close_t: time = time(22, 0),
    closed_days: set[int] | None = None,
) -> tuple[User, User, Venue, Court]:
    suffix = uuid4().hex[:8]
    customer = User(
        full_name="Booking Customer",
        email=f"cust-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.CUSTOMER.value,
    )
    manager = User(
        full_name="Booking Manager",
        email=f"mgr-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.VENUE_MANAGER.value,
    )
    db.add_all([customer, manager])
    db.flush()

    venue = Venue(
        manager_id=manager.id,
        name=f"Padel Arena {suffix}",
        slug=f"padel-arena-{suffix}",
        address="Jl. Sudirman No. 1, Jakarta",
        area="Jakarta Selatan",
        is_active=venue_active,
    )
    db.add(venue)
    db.flush()

    court = Court(
        venue_id=venue.id,
        name="Court 1",
        is_active=court_active,
    )
    db.add(court)
    db.flush()

    if with_pricing:
        db.add_all(
            [
                CourtPricing(
                    court_id=court.id,
                    day_type=DayType.WEEKDAY.value,
                    hourly_rate=Decimal(weekday_rate),
                ),
                CourtPricing(
                    court_id=court.id,
                    day_type=DayType.WEEKEND.value,
                    hourly_rate=Decimal(weekend_rate),
                ),
            ]
        )

    closed = closed_days or set()
    for day in range(7):
        is_closed = day in closed
        db.add(
            CourtOperatingHours(
                court_id=court.id,
                day_of_week=day,
                is_closed=is_closed,
                open_time=None if is_closed else open_t,
                close_time=None if is_closed else close_t,
            )
        )
    db.flush()
    return customer, manager, venue, court


def _wib_iso(target_date: date, hour: int) -> str:
    return datetime.combine(target_date, time(hour, 0), tzinfo=BUSINESS_TZ).isoformat()


def test_create_booking_happy_path_snapshot_and_payment(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, _mgr, _venue, court = _seed_booking_fixture(
        db_session, weekday_rate=250_000, weekend_rate=350_000
    )
    target = _next_weekday(2)  # Wednesday

    resp = client.post(
        "/api/bookings",
        headers=_auth_header(customer, test_settings),
        json={
            "court_id": court.id,
            "start_at": _wib_iso(target, 9),
            "duration_hours": 2,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert re.fullmatch(rf"PDL-{target.strftime('%Y%m%d')}-[A-Z0-9]{{6}}", data["booking_code"])
    assert data["customer_id"] == customer.id
    assert data["court_id"] == court.id
    assert data["duration_hours"] == 2
    assert data["hourly_rate_snapshot"] == 250_000
    assert data["total_price"] == 500_000
    assert data["status"] == "pending"

    payment = data["payment"]
    assert payment is not None
    assert payment["total_amount"] == 500_000
    assert payment["deposit_amount"] == 150_000  # 30% default
    assert payment["amount_paid"] == 0
    assert payment["status"] == PaymentStatus.UNPAID.value


def test_create_booking_weekend_pricing_and_adjacent_slots_allowed(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, _mgr, _venue, court = _seed_booking_fixture(
        db_session, weekday_rate=250_000, weekend_rate=350_000
    )
    saturday = _next_weekday(5)
    headers = _auth_header(customer, test_settings)

    r1 = client.post(
        "/api/bookings",
        headers=headers,
        json={"court_id": court.id, "start_at": _wib_iso(saturday, 9), "duration_hours": 2},
    )
    assert r1.status_code == 201
    assert r1.json()["hourly_rate_snapshot"] == 350_000
    assert r1.json()["total_price"] == 700_000
    assert r1.json()["payment"]["deposit_amount"] == 210_000

    # Adjacent [11:00, 13:00) must succeed under half-open [start, end)
    r2 = client.post(
        "/api/bookings",
        headers=headers,
        json={"court_id": court.id, "start_at": _wib_iso(saturday, 11), "duration_hours": 2},
    )
    assert r2.status_code == 201

    # Overlapping [10:00, 12:00) must fail with 409 BOOKING_SLOT_UNAVAILABLE
    r_overlap = client.post(
        "/api/bookings",
        headers=headers,
        json={"court_id": court.id, "start_at": _wib_iso(saturday, 10), "duration_hours": 2},
    )
    assert r_overlap.status_code == 409
    assert r_overlap.json()["code"] == "BOOKING_SLOT_UNAVAILABLE"


def test_auth_role_and_strict_payload_rejected(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, manager, _venue, court = _seed_booking_fixture(db_session)
    target = _next_weekday(1)

    assert (
        client.post(
            "/api/bookings",
            json={"court_id": court.id, "start_at": _wib_iso(target, 10), "duration_hours": 1},
        ).status_code
        == 401
    )

    r_mgr = client.post(
        "/api/bookings",
        headers=_auth_header(manager, test_settings),
        json={"court_id": court.id, "start_at": _wib_iso(target, 10), "duration_hours": 1},
    )
    assert r_mgr.status_code == 403
    assert r_mgr.json()["code"] == "CUSTOMER_ROLE_REQUIRED"

    # Reject client-supplied prices / ownership / status
    r_extra = client.post(
        "/api/bookings",
        headers=_auth_header(customer, test_settings),
        json={
            "court_id": court.id,
            "start_at": _wib_iso(target, 10),
            "duration_hours": 1,
            "total_price": 1,
            "customer_id": manager.id,
            "status": "confirmed",
        },
    )
    assert r_extra.status_code == 422


def test_validation_operating_hours_closed_day_and_inactive_court(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, _mgr, _venue, court = _seed_booking_fixture(
        db_session, open_t=time(8, 0), close_t=time(12, 0), closed_days={0}
    )
    headers = _auth_header(customer, test_settings)
    monday = _next_weekday(0)
    tuesday = _next_weekday(1)
    today = to_business_tz(utc_now(), BUSINESS_TZ).date()

    # Closed day
    r_closed = client.post(
        "/api/bookings",
        headers=headers,
        json={"court_id": court.id, "start_at": _wib_iso(monday, 9), "duration_hours": 1},
    )
    assert r_closed.status_code == 409
    assert r_closed.json()["code"] == "COURT_CLOSED"

    # Exceeds closing time
    r_out = client.post(
        "/api/bookings",
        headers=headers,
        json={"court_id": court.id, "start_at": _wib_iso(tuesday, 11), "duration_hours": 2},
    )
    assert r_out.status_code == 422
    assert r_out.json()["code"] == "OUTSIDE_OPERATING_HOURS"

    # Past time
    r_past = client.post(
        "/api/bookings",
        headers=headers,
        json={
            "court_id": court.id,
            "start_at": _wib_iso(today - timedelta(days=1), 10),
            "duration_hours": 1,
        },
    )
    assert r_past.status_code == 422
    assert r_past.json()["code"] == "PAST_TIME"

    # Beyond 60-day horizon
    r_far = client.post(
        "/api/bookings",
        headers=headers,
        json={
            "court_id": court.id,
            "start_at": _wib_iso(today + timedelta(days=61), 10),
            "duration_hours": 1,
        },
    )
    assert r_far.status_code == 422
    assert r_far.json()["code"] == "DATE_BEYOND_HORIZON"

    # Non-whole hour start_at
    r_half = client.post(
        "/api/bookings",
        headers=headers,
        json={
            "court_id": court.id,
            "start_at": datetime.combine(tuesday, time(9, 30), tzinfo=BUSINESS_TZ).isoformat(),
            "duration_hours": 1,
        },
    )
    assert r_half.status_code == 422

    # Inactive court and unconfigured court
    _c1, _m1, _v1, inactive_court = _seed_booking_fixture(db_session, court_active=False)
    _c2, _m2, _v2, unconfigured_court = _seed_booking_fixture(db_session, with_pricing=False)

    assert (
        client.post(
            "/api/bookings",
            headers=headers,
            json={
                "court_id": inactive_court.id,
                "start_at": _wib_iso(tuesday, 9),
                "duration_hours": 1,
            },
        ).status_code
        == 404
    )
    r_inc = client.post(
        "/api/bookings",
        headers=headers,
        json={
            "court_id": unconfigured_court.id,
            "start_at": _wib_iso(tuesday, 9),
            "duration_hours": 1,
        },
    )
    assert r_inc.status_code == 409
    assert r_inc.json()["code"] == "COURT_NOT_CONFIGURED"


def test_non_blocking_booking_does_not_prevent_new_booking(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, _mgr, _venue, court = _seed_booking_fixture(db_session)
    target = _next_weekday(3)
    start_at = datetime.combine(target, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)

    db_session.add(
        Booking(
            booking_code=f"PDL-CNCL-{uuid4().hex[:6].upper()}",
            customer_id=customer.id,
            court_id=court.id,
            start_at=start_at,
            end_at=start_at + timedelta(hours=1),
            duration_hours=1,
            hourly_rate_snapshot=Decimal(250_000),
            total_price=Decimal(250_000),
            status="cancelled",
        )
    )
    db_session.flush()

    resp = client.post(
        "/api/bookings",
        headers=_auth_header(customer, test_settings),
        json={"court_id": court.id, "start_at": _wib_iso(target, 10), "duration_hours": 1},
    )
    assert resp.status_code == 201


def test_concurrent_bookings_same_slot_only_one_succeeds(migrated_engine: Engine) -> None:
    with Session(migrated_engine) as setup_db:
        customer, mgr, venue, court = _seed_booking_fixture(setup_db)
        setup_db.commit()
        customer_id = customer.id
        manager_id = mgr.id
        venue_id = venue.id
        court_id = court.id

    target = _next_weekday(4)
    start_dt = datetime.combine(target, time(14, 0), tzinfo=BUSINESS_TZ)
    barrier = Barrier(2)

    def _attempt() -> str:
        with Session(migrated_engine) as db:
            user = db.get(User, customer_id)
            assert user is not None
            payload = BookingCreateRequest(
                court_id=court_id,
                start_at=start_dt,
                duration_hours=1,
            )
            barrier.wait()
            try:
                create_customer_booking(db, user, payload, deposit_percent=30)
                return "created"
            except AppError as exc:
                return f"error:{exc.status_code}:{exc.code}"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: _attempt(), range(2)))

        assert sorted(results) == ["created", "error:409:BOOKING_SLOT_UNAVAILABLE"]

        with Session(migrated_engine) as verify_db:
            bookings = list(
                verify_db.execute(
                    select(Booking).where(Booking.court_id == court_id)
                ).scalars().all()
            )
            assert len(bookings) == 1
            payments = list(
                verify_db.execute(
                    select(Payment).where(Payment.booking_id == bookings[0].id)
                ).scalars().all()
            )
            assert len(payments) == 1
    finally:
        with Session(migrated_engine) as cleanup:
            booking_ids = select(Booking.id).where(Booking.court_id == court_id)
            cleanup.execute(delete(Payment).where(Payment.booking_id.in_(booking_ids)))
            cleanup.execute(delete(Booking).where(Booking.court_id == court_id))
            cleanup.execute(delete(CourtPricing).where(CourtPricing.court_id == court_id))
            cleanup.execute(
                delete(CourtOperatingHours).where(CourtOperatingHours.court_id == court_id)
            )
            cleanup.execute(delete(Court).where(Court.id == court_id))
            cleanup.execute(delete(Venue).where(Venue.id == venue_id))
            cleanup.execute(delete(User).where(User.id.in_([customer_id, manager_id])))
            cleanup.commit()
