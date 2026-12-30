"""PostgreSQL-backed Asia/Jakarta availability calculator tests (Batch 3)."""

from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.time import BUSINESS_TZ, to_business_tz, utc_now
from app.models.booking import Booking
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue
from app.services.availability_service import calculate_court_availability


def _seed_court(
    session: Session,
    *,
    venue_active: bool = True,
    court_active: bool = True,
    closed_days: set[int] | None = None,
    open_t: time = time(7, 0),
    close_t: time = time(12, 0),
    with_pricing: bool = True,
    with_hours: bool = True,
) -> tuple[User, Venue, Court]:
    closed = closed_days or set()
    suffix = str(id(session))[-6:] + str(int(datetime.now(UTC).timestamp() * 1000))[-5:]
    mgr = User(
        full_name="Avail Manager",
        email=f"mgr-{suffix}@example.test",
        password_hash=hash_password("ManagerPass123!"),
        role="venue_manager",
    )
    cust = User(
        full_name="Avail Customer",
        email=f"cust-{suffix}@example.test",
        password_hash=hash_password("CustomerPass123!"),
        role="customer",
    )
    session.add_all([mgr, cust])
    session.flush()

    venue = Venue(
        manager_id=mgr.id,
        name="Avail Venue",
        slug=f"avail-venue-{suffix}",
        address="Jl. Avail No. 1",
        area="Jakarta Selatan",
        is_active=venue_active,
    )
    session.add(venue)
    session.flush()

    court = Court(venue_id=venue.id, name="Court Avail", is_active=court_active)
    session.add(court)
    session.flush()

    if with_pricing:
        session.add_all(
            [
                CourtPricing(court_id=court.id, day_type="weekday", hourly_rate=Decimal(250000)),
                CourtPricing(court_id=court.id, day_type="weekend", hourly_rate=Decimal(350000)),
            ]
        )
    if with_hours:
        for d in range(7):
            is_closed = d in closed
            session.add(
                CourtOperatingHours(
                    court_id=court.id,
                    day_of_week=d,
                    is_closed=is_closed,
                    open_time=None if is_closed else open_t,
                    close_time=None if is_closed else close_t,
                )
            )
    session.flush()
    return cust, venue, court


def _next_weekday(target_weekday: int, min_days_ahead: int = 2) -> date:
    today = to_business_tz(utc_now(), BUSINESS_TZ).date()
    d = today + timedelta(days=min_days_ahead)
    while d.weekday() != target_weekday:
        d += timedelta(days=1)
    return d


def test_open_day_slots_overlaps_and_no_leakage(
    client: TestClient, db_session: Session
) -> None:
    cust, _venue, court = _seed_court(db_session, open_t=time(8, 0), close_t=time(13, 0))
    target = _next_weekday(4)  # Friday (weekday)

    # Pending 09:00-10:00 WIB (02:00-03:00 UTC)
    p_start = datetime.combine(target, time(9, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    # Confirmed 11:00-12:00 WIB (04:00-05:00 UTC)
    c_start = datetime.combine(target, time(11, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    # Cancelled 10:00-11:00 WIB (should NOT block)
    x_start = datetime.combine(target, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    # Rejected 12:00-13:00 WIB (should NOT block)
    r_start = datetime.combine(target, time(12, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)

    db_session.add_all(
        [
            Booking(
                booking_code="PDL-AVAIL-P1",
                customer_id=cust.id,
                court_id=court.id,
                start_at=p_start,
                end_at=p_start + timedelta(hours=1),
                duration_hours=1,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(250000),
                status="pending",
            ),
            Booking(
                booking_code="PDL-AVAIL-C1",
                customer_id=cust.id,
                court_id=court.id,
                start_at=c_start,
                end_at=c_start + timedelta(hours=1),
                duration_hours=1,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(250000),
                status="confirmed",
            ),
            Booking(
                booking_code="PDL-AVAIL-X1",
                customer_id=cust.id,
                court_id=court.id,
                start_at=x_start,
                end_at=x_start + timedelta(hours=1),
                duration_hours=1,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(250000),
                status="cancelled",
            ),
            Booking(
                booking_code="PDL-AVAIL-R1",
                customer_id=cust.id,
                court_id=court.id,
                start_at=r_start,
                end_at=r_start + timedelta(hours=1),
                duration_hours=1,
                hourly_rate_snapshot=Decimal(250000),
                total_price=Decimal(250000),
                status="rejected",
            ),
        ]
    )
    db_session.flush()

    resp = client.get(
        f"/api/courts/{court.id}/availability",
        params={"date": target.isoformat(), "duration_hours": 1},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["timezone"] == "Asia/Jakarta"
    assert body["day_type"] == "weekday"
    assert body["hourly_rate"] == 250000
    assert body["is_closed"] is False

    by_start = {s["local_start"]: s for s in body["slots"]}
    # Back-to-back 08:00 and 10:00 are available even adjacent to 09:00 and 11:00
    assert by_start["08:00"]["available"] is True
    assert by_start["09:00"]["available"] is False
    assert by_start["09:00"]["reason"] == "booked"
    assert by_start["10:00"]["available"] is True
    assert by_start["11:00"]["available"] is False
    assert by_start["11:00"]["reason"] == "booked"
    assert by_start["12:00"]["available"] is True

    # Ensure zero leakage of booking/customer/internal keys
    allowed_slot_keys = {"start_at", "end_at", "local_start", "local_end", "available", "reason"}
    for slot in body["slots"]:
        assert set(slot.keys()) == allowed_slot_keys


def test_partial_multi_hour_overlap_and_exceeds_closing(
    client: TestClient, db_session: Session
) -> None:
    cust, _venue, court = _seed_court(db_session, open_t=time(8, 0), close_t=time(13, 0))
    target = _next_weekday(1)  # Tuesday
    booked_start = datetime.combine(target, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    db_session.add(
        Booking(
            booking_code="PDL-AVAIL-M1",
            customer_id=cust.id,
            court_id=court.id,
            start_at=booked_start,
            end_at=booked_start + timedelta(hours=1),
            duration_hours=1,
            hourly_rate_snapshot=Decimal(250000),
            total_price=Decimal(250000),
            status="confirmed",
        )
    )
    db_session.flush()

    resp = client.get(
        f"/api/courts/{court.id}/availability",
        params={"date": target.isoformat(), "duration_hours": 2},
    )
    assert resp.status_code == 200
    by_start = {s["local_start"]: s for s in resp.json()["slots"]}
    # 08:00-10:00 fits right before 10:00-11:00
    assert by_start["08:00"]["available"] is True
    # 09:00-11:00 partially overlaps 10:00-11:00 -> booked
    assert by_start["09:00"]["available"] is False
    assert by_start["09:00"]["reason"] == "booked"
    # 10:00-12:00 overlaps -> booked
    assert by_start["10:00"]["available"] is False
    assert by_start["10:00"]["reason"] == "booked"
    # 11:00-13:00 fits cleanly
    assert by_start["11:00"]["available"] is True
    # 12:00-14:00 exceeds close_time 13:00
    assert by_start["12:00"]["available"] is False
    assert by_start["12:00"]["reason"] == "exceeds_closing"


def test_closed_day_weekend_pricing_and_utc_wib_boundary(
    client: TestClient, db_session: Session
) -> None:
    _cust, _venue, court = _seed_court(
        db_session, closed_days={0}, open_t=time(0, 0), close_t=time(4, 0)
    )
    monday = _next_weekday(0)
    saturday = _next_weekday(5)

    r_closed = client.get(
        f"/api/courts/{court.id}/availability", params={"date": monday.isoformat()}
    )
    assert r_closed.status_code == 200
    assert r_closed.json()["is_closed"] is True
    assert r_closed.json()["slots"] == []

    # Saturday 00:00 WIB == Friday 17:00 UTC -> must still use weekend pricing
    r_sat = client.get(
        f"/api/courts/{court.id}/availability", params={"date": saturday.isoformat()}
    )
    assert r_sat.status_code == 200
    body = r_sat.json()
    assert body["day_type"] == "weekend"
    assert body["hourly_rate"] == 350000
    assert body["slots"][0]["local_start"] == "00:00"
    assert body["slots"][0]["start_at"].endswith("T17:00:00Z")


def test_past_date_beyond_horizon_and_invalid_duration(
    client: TestClient, db_session: Session
) -> None:
    _cust, _venue, court = _seed_court(db_session)
    today = to_business_tz(utc_now(), BUSINESS_TZ).date()

    r_past = client.get(
        f"/api/courts/{court.id}/availability",
        params={"date": (today - timedelta(days=1)).isoformat()},
    )
    assert r_past.status_code == 422
    assert r_past.json()["code"] == "PAST_DATE"

    r_far = client.get(
        f"/api/courts/{court.id}/availability",
        params={"date": (today + timedelta(days=61)).isoformat()},
    )
    assert r_far.status_code == 422
    assert r_far.json()["code"] == "DATE_BEYOND_HORIZON"

    assert (
        client.get(
            f"/api/courts/{court.id}/availability",
            params={"date": (today + timedelta(days=1)).isoformat(), "duration_hours": 0},
        ).status_code
        == 422
    )
    assert (
        client.get(
            f"/api/courts/{court.id}/availability",
            params={"date": (today + timedelta(days=1)).isoformat(), "duration_hours": 5},
        ).status_code
        == 422
    )


def test_inactive_court_inactive_venue_and_incomplete_config(
    client: TestClient, db_session: Session
) -> None:
    target = _next_weekday(2).isoformat()
    _c1, _v1, inactive_court = _seed_court(db_session, court_active=False)
    _c2, _v2, inactive_venue_court = _seed_court(db_session, venue_active=False)
    _c3, _v3, incomplete_court = _seed_court(db_session, with_pricing=False)

    assert (
        client.get(
            f"/api/courts/{inactive_court.id}/availability", params={"date": target}
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/courts/{inactive_venue_court.id}/availability", params={"date": target}
        ).status_code
        == 404
    )
    r_inc = client.get(
        f"/api/courts/{incomplete_court.id}/availability", params={"date": target}
    )
    assert r_inc.status_code == 409
    assert r_inc.json()["code"] == "COURT_NOT_CONFIGURED"


def test_elapsed_slots_today_marked_past_with_injected_clock(db_session: Session) -> None:
    _cust, _venue, court = _seed_court(db_session, open_t=time(8, 0), close_t=time(13, 0))
    target = _next_weekday(3)  # Thursday
    # Inject 10:00 WIB as "now" on target date.
    injected_now_utc = datetime.combine(target, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)

    result = calculate_court_availability(
        db_session,
        court.id,
        target,
        duration_hours=1,
        now_utc=injected_now_utc,
    )
    by_start = {s.local_start: s for s in result.slots}
    for elapsed in ("08:00", "09:00", "10:00"):
        assert by_start[elapsed].available is False
        assert by_start[elapsed].reason == "past"
    assert by_start["11:00"].available is True
    assert by_start["11:00"].reason is None
    assert by_start["12:00"].available is True


def test_completed_booking_does_not_block_availability(
    client: TestClient, db_session: Session
) -> None:
    cust, _venue, court = _seed_court(db_session, open_t=time(8, 0), close_t=time(12, 0))
    target = _next_weekday(2)  # Wednesday
    start_at = datetime.combine(target, time(9, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    db_session.add(
        Booking(
            booking_code="PDL-AVAIL-DONE1",
            customer_id=cust.id,
            court_id=court.id,
            start_at=start_at,
            end_at=start_at + timedelta(hours=1),
            duration_hours=1,
            hourly_rate_snapshot=Decimal(250000),
            total_price=Decimal(250000),
            status="completed",
        )
    )
    db_session.flush()

    resp = client.get(
        f"/api/courts/{court.id}/availability",
        params={"date": target.isoformat(), "duration_hours": 1},
    )
    assert resp.status_code == 200
    by_start = {s["local_start"]: s for s in resp.json()["slots"]}
    assert by_start["09:00"]["available"] is True
    assert by_start["09:00"]["reason"] is None


def test_slots_never_exceed_closing_time_and_60_day_inclusive_horizon(
    client: TestClient, db_session: Session
) -> None:
    _cust, _venue, court = _seed_court(db_session, open_t=time(8, 0), close_t=time(12, 0))
    today = to_business_tz(utc_now(), BUSINESS_TZ).date()
    horizon_date = today + timedelta(days=60)

    for duration in (1, 2, 3, 4):
        resp = client.get(
            f"/api/courts/{court.id}/availability",
            params={"date": horizon_date.isoformat(), "duration_hours": duration},
        )
        assert resp.status_code == 200
        for slot in resp.json()["slots"]:
            if slot["available"]:
                assert slot["local_end"] <= "12:00"
            elif slot["local_end"] > "12:00":
                assert slot["reason"] == "exceeds_closing"
