"""PostgreSQL integration tests for manager dashboard KPI & weighted occupancy (Batch 3)."""

from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.core.time import BUSINESS_TZ, to_business_tz, utc_now
from app.models.booking import Booking, Payment
from app.models.enums import BookingStatus, DayType, PaymentStatus, UserRole
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue


def _auth_header(user: User, test_settings) -> dict[str, str]:
    token = create_access_token(user.id, test_settings, role=user.role)
    return {"Authorization": f"Bearer {token}"}


def _seed_court_with_hours(
    db: Session,
    venue: Venue,
    name: str,
    *,
    is_active: bool = True,
    open_t: time = time(8, 0),
    close_t: time = time(12, 0),
    closed_days: set[int] | None = None,
) -> Court:
    court = Court(venue_id=venue.id, name=name, is_active=is_active)
    db.add(court)
    db.flush()

    db.add_all(
        [
            CourtPricing(
                court_id=court.id, day_type=DayType.WEEKDAY.value, hourly_rate=Decimal(200_000)
            ),
            CourtPricing(
                court_id=court.id, day_type=DayType.WEEKEND.value, hourly_rate=Decimal(300_000)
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
    return court


def _seed_booking(
    db: Session,
    *,
    customer: User,
    court: Court,
    start_at: datetime,
    duration_hours: int = 1,
    hourly_rate: int = 200_000,
    amount_paid: int = 0,
    status: str = BookingStatus.CONFIRMED.value,
) -> Booking:
    total = hourly_rate * duration_hours
    deposit = round(total * 0.3)
    if amount_paid == total:
        pay_status = PaymentStatus.PAID.value
    elif amount_paid >= deposit > 0:
        pay_status = PaymentStatus.DEPOSIT_PAID.value
    else:
        pay_status = PaymentStatus.UNPAID.value

    booking = Booking(
        booking_code=f"PDL-{uuid4().hex[:8].upper()}",
        customer_id=customer.id,
        court_id=court.id,
        start_at=start_at,
        end_at=start_at + timedelta(hours=duration_hours),
        duration_hours=duration_hours,
        hourly_rate_snapshot=Decimal(hourly_rate),
        total_price=Decimal(total),
        status=status,
    )
    payment = Payment(
        booking=booking,
        total_amount=Decimal(total),
        deposit_amount=Decimal(deposit),
        amount_paid=Decimal(amount_paid),
        status=pay_status,
    )
    db.add_all([booking, payment])
    db.flush()
    return booking


def _seed_users_and_venues(db: Session) -> tuple[User, User, User, Venue, Venue, Venue]:
    suffix = uuid4().hex[:6]
    customer = User(
        full_name="Dash Customer",
        email=f"dc-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.CUSTOMER.value,
    )
    mgr_a = User(
        full_name="Dash Manager A",
        email=f"dma-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.VENUE_MANAGER.value,
    )
    mgr_b = User(
        full_name="Dash Manager B",
        email=f"dmb-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.VENUE_MANAGER.value,
    )
    db.add_all([customer, mgr_a, mgr_b])
    db.flush()

    venue_a1 = Venue(
        manager_id=mgr_a.id,
        name=f"Arena A1 {suffix}",
        slug=f"arena-a1-{suffix}",
        address="Jl. A1",
        area="Jakarta Selatan",
        is_active=True,
    )
    venue_a2 = Venue(
        manager_id=mgr_a.id,
        name=f"Arena A2 Inactive {suffix}",
        slug=f"arena-a2-{suffix}",
        address="Jl. A2",
        area="Jakarta Selatan",
        is_active=False,
    )
    venue_b = Venue(
        manager_id=mgr_b.id,
        name=f"Arena B {suffix}",
        slug=f"arena-b-{suffix}",
        address="Jl. B",
        area="Jakarta Pusat",
        is_active=True,
    )
    db.add_all([venue_a1, venue_a2, venue_b])
    db.flush()
    return customer, mgr_a, mgr_b, venue_a1, venue_a2, venue_b


def test_dashboard_auth_role_ownership_and_date_validation(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, mgr_a, _mgr_b, _va1, _va2, vb = _seed_users_and_venues(db_session)
    mgr_a_hdr = _auth_header(mgr_a, test_settings)

    for path in ("/api/manager/dashboard/summary", "/api/manager/dashboard/occupancy"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers=_auth_header(customer, test_settings)).status_code == 403
        assert client.get(path, headers=mgr_a_hdr, params={"venue_id": vb.id}).status_code == 403
        assert client.get(path, headers=mgr_a_hdr, params={"venue_id": 99999999}).status_code == 404

    # start_date > end_date -> 422
    r_inv = client.get(
        "/api/manager/dashboard/summary",
        headers=mgr_a_hdr,
        params={"start_date": "2027-01-10", "end_date": "2027-01-05"},
    )
    assert r_inv.status_code == 422
    assert r_inv.json()["code"] == "INVALID_DATE_RANGE"

    # 90 inclusive days succeeds; 91 inclusive days fails with 422
    r_90 = client.get(
        "/api/manager/dashboard/summary",
        headers=mgr_a_hdr,
        params={"start_date": "2027-01-01", "end_date": "2027-03-31"},
    )
    assert r_90.status_code == 200

    r_91 = client.get(
        "/api/manager/dashboard/summary",
        headers=mgr_a_hdr,
        params={"start_date": "2027-01-01", "end_date": "2027-04-01"},
    )
    assert r_91.status_code == 422
    assert r_91.json()["code"] == "DATE_RANGE_TOO_LARGE"

    # Default range is current Monday–Sunday in Asia/Jakarta
    today_local = to_business_tz(utc_now(), BUSINESS_TZ).date()
    expected_mon = today_local - timedelta(days=today_local.weekday())
    expected_sun = expected_mon + timedelta(days=6)
    r_def = client.get("/api/manager/dashboard/summary", headers=mgr_a_hdr)
    assert r_def.status_code == 200
    assert r_def.json()["start_date"] == expected_mon.isoformat()
    assert r_def.json()["end_date"] == expected_sun.isoformat()


def test_weighted_occupancy_summary_totals_and_wib_boundary(
    client: TestClient, db_session: Session, test_settings
) -> None:
    customer, mgr_a, _mgr_b, va1, va2_inactive, vb = _seed_users_and_venues(db_session)

    # Active court 1: 4 open hours/day (08:00-12:00)
    c1 = _seed_court_with_hours(db_session, va1, "C1", open_t=time(8, 0), close_t=time(12, 0))
    # Active court 2: 8 open hours/day (08:00-16:00)
    c2 = _seed_court_with_hours(db_session, va1, "C2", open_t=time(8, 0), close_t=time(16, 0))
    # Inactive court & inactive venue court must be excluded from available_hours and booked_hours
    c_inactive = _seed_court_with_hours(
        db_session, va1, "C-Off", is_active=False, open_t=time(8, 0), close_t=time(16, 0)
    )
    c_venue_off = _seed_court_with_hours(
        db_session, va2_inactive, "C-VOff", open_t=time(8, 0), close_t=time(16, 0)
    )
    # Other manager's court must never leak into results
    c_other = _seed_court_with_hours(db_session, vb, "C-Other", open_t=time(8, 0), close_t=time(16, 0))

    target_day = date(2027, 2, 10)  # Wednesday
    # Weighted test on single day:
    # c1: 2 booked / 4 avail (50%), c2: 2 booked / 8 avail (25%)
    # Weighted aggregate: 4 / 12 = 33.3% (NOT average of 50% and 25% = 37.5%!)
    _seed_booking(
        db_session,
        customer=customer,
        court=c1,
        start_at=datetime.combine(target_day, time(8, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=2,
        hourly_rate=200_000,
        amount_paid=400_000,
        status=BookingStatus.CONFIRMED.value,
    )
    _seed_booking(
        db_session,
        customer=customer,
        court=c2,
        start_at=datetime.combine(target_day, time(9, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=2,
        hourly_rate=200_000,
        amount_paid=120_000,
        status=BookingStatus.COMPLETED.value,
    )
    # Non-occupied statuses excluded from booked_hours and confirmed monetary totals
    _seed_booking(
        db_session,
        customer=customer,
        court=c1,
        start_at=datetime.combine(target_day, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=1,
        status=BookingStatus.PENDING.value,
    )
    _seed_booking(
        db_session,
        customer=customer,
        court=c1,
        start_at=datetime.combine(target_day, time(11, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=1,
        status=BookingStatus.REJECTED.value,
    )
    _seed_booking(
        db_session,
        customer=customer,
        court=c2,
        start_at=datetime.combine(target_day, time(13, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=1,
        status=BookingStatus.CANCELLED.value,
    )
    # Bookings on inactive court / inactive venue / other manager
    _seed_booking(
        db_session,
        customer=customer,
        court=c_inactive,
        start_at=datetime.combine(target_day, time(8, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=1,
        status=BookingStatus.CONFIRMED.value,
    )
    _seed_booking(
        db_session,
        customer=customer,
        court=c_venue_off,
        start_at=datetime.combine(target_day, time(8, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=1,
        status=BookingStatus.CONFIRMED.value,
    )
    _seed_booking(
        db_session,
        customer=customer,
        court=c_other,
        start_at=datetime.combine(target_day, time(8, 0), tzinfo=BUSINESS_TZ).astimezone(UTC),
        duration_hours=3,
        status=BookingStatus.CONFIRMED.value,
    )

    mgr_a_hdr = _auth_header(mgr_a, test_settings)
    params = {"start_date": target_day.isoformat(), "end_date": target_day.isoformat()}

    r_sum = client.get("/api/manager/dashboard/summary", headers=mgr_a_hdr, params=params)
    assert r_sum.status_code == 200
    s_data = r_sum.json()
    assert s_data["booked_hours"] == 4
    assert s_data["available_hours"] == 12
    assert s_data["occupancy_pct"] == 33.3
    assert s_data["pending_count"] == 1
    assert s_data["rejected_count"] == 1
    assert s_data["cancelled_count"] == 1
    # Confirmed/completed counts include inactive-court/inactive-venue bookings owned by mgr_a,
    # excluding mgr_b's booking.
    assert s_data["confirmed_count"] == 3
    assert s_data["completed_count"] == 1
    assert s_data["total_confirmed_value"] == 1_200_000  # (2+2+1+1) * 200k
    assert s_data["total_amount_paid"] == 520_000  # 400k + 120k

    r_occ = client.get(
        "/api/manager/dashboard/occupancy",
        headers=mgr_a_hdr,
        params={**params, "venue_id": va1.id},
    )
    assert r_occ.status_code == 200
    o_data = r_occ.json()
    assert o_data["overall"] == {"booked_hours": 4, "available_hours": 12, "occupancy_pct": 33.3}
    assert len(o_data["by_date"]) == 1
    assert o_data["by_date"][0]["occupancy_pct"] == 33.3
    by_court = {item["court_id"]: item for item in o_data["by_court"]}
    assert set(by_court.keys()) == {c1.id, c2.id}
    assert by_court[c1.id]["occupancy_pct"] == 50.0
    assert by_court[c2.id]["occupancy_pct"] == 25.0


def test_zero_available_hours_returns_null_occupancy(
    client: TestClient, db_session: Session, test_settings
) -> None:
    _cust, mgr_a, _mgr_b, va1, _va2, _vb = _seed_users_and_venues(db_session)
    # Closed on Monday (weekday=0)
    _seed_court_with_hours(db_session, va1, "ClosedMon", closed_days={0})
    monday = date(2027, 2, 8)

    mgr_a_hdr = _auth_header(mgr_a, test_settings)
    params = {
        "venue_id": va1.id,
        "start_date": monday.isoformat(),
        "end_date": monday.isoformat(),
    }
    r_sum = client.get("/api/manager/dashboard/summary", headers=mgr_a_hdr, params=params)
    assert r_sum.status_code == 200
    assert r_sum.json()["available_hours"] == 0
    assert r_sum.json()["occupancy_pct"] is None

    r_occ = client.get("/api/manager/dashboard/occupancy", headers=mgr_a_hdr, params=params)
    assert r_occ.status_code == 200
    assert r_occ.json()["overall"]["occupancy_pct"] is None
    assert r_occ.json()["by_date"][0]["occupancy_pct"] is None
