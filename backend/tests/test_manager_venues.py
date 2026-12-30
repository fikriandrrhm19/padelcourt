"""Manager venue, court, pricing, and operating-hours CRUD tests (D-021, D-026)."""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import create_access_token, hash_password
from app.models.booking import Booking
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue
from app.schemas.venue import (
    CourtUpdateRequest,
)
from app.services.manager_venue_service import (
    _lock_owned_court_or_404,
    update_manager_court,
)


def _auth_header(user: User, settings: Settings) -> dict[str, str]:
    token = create_access_token(user.id, settings, role=user.role)
    return {"Authorization": f"Bearer {token}"}


def _seed_managers(session: Session) -> tuple[User, User, User, Venue, Venue]:
    mgr1 = User(
        full_name="Manager One",
        email="mgr1-crud@example.test",
        password_hash=hash_password("ManagerPass123!"),
        role="venue_manager",
    )
    mgr2 = User(
        full_name="Manager Two",
        email="mgr2-crud@example.test",
        password_hash=hash_password("ManagerPass123!"),
        role="venue_manager",
    )
    cust = User(
        full_name="Customer One",
        email="cust1-crud@example.test",
        password_hash=hash_password("CustomerPass123!"),
        role="customer",
    )
    session.add_all([mgr1, mgr2, cust])
    session.flush()

    v1 = Venue(
        manager_id=mgr1.id,
        name="Venue One",
        slug="venue-one-crud",
        address="Jl. One No. 1",
        area="Jakarta Selatan",
    )
    v2 = Venue(
        manager_id=mgr2.id,
        name="Venue Two",
        slug="venue-two-crud",
        address="Jl. Two No. 2",
        area="Jakarta Pusat",
    )
    session.add_all([v1, v2])
    session.flush()
    return mgr1, mgr2, cust, v1, v2


def _full_schedule(open_t: str = "07:00", close_t: str = "22:00") -> list[dict]:
    return [
        {
            "day_of_week": day,
            "is_closed": False,
            "open_time": open_t,
            "close_time": close_t,
        }
        for day in range(7)
    ]


def _full_pricing(weekday: int = 250000, weekend: int = 320000) -> list[dict]:
    return [
        {"day_type": "weekday", "hourly_rate": weekday},
        {"day_type": "weekend", "hourly_rate": weekend},
    ]


def test_unauthenticated_and_customer_rejected(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    _mgr1, _mgr2, cust, v1, _v2 = _seed_managers(db_session)

    assert client.patch(f"/api/manager/venues/{v1.id}", json={"name": "X"}).status_code == 401
    assert (
        client.post(f"/api/manager/venues/{v1.id}/courts", json={"name": "Court X"}).status_code
        == 401
    )

    cust_headers = _auth_header(cust, test_settings)
    resp = client.patch(f"/api/manager/venues/{v1.id}", json={"name": "X"}, headers=cust_headers)
    assert resp.status_code == 403


def test_cross_manager_returns_404_without_leaking(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    mgr1, _mgr2, _cust, _v1, v2 = _seed_managers(db_session)
    other_court = Court(venue_id=v2.id, name="Other Court")
    db_session.add(other_court)
    db_session.flush()

    headers = _auth_header(mgr1, test_settings)
    assert (
        client.patch(
            f"/api/manager/venues/{v2.id}", json={"name": "Hijack"}, headers=headers
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/manager/venues/{v2.id}/courts", json={"name": "Hijack Court"}, headers=headers
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/manager/courts/{other_court.id}", json={"name": "Hijack"}, headers=headers
        ).status_code
        == 404
    )
    assert (
        client.put(
            f"/api/manager/courts/{other_court.id}/pricing",
            json=_full_pricing(),
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        client.put(
            f"/api/manager/courts/{other_court.id}/operating-hours",
            json=_full_schedule(),
            headers=headers,
        ).status_code
        == 404
    )


def test_venue_update_valid_and_invalid(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    mgr1, _mgr2, _cust, v1, _v2 = _seed_managers(db_session)
    headers = _auth_header(mgr1, test_settings)

    ok = client.patch(
        f"/api/manager/venues/{v1.id}",
        json={"name": "Venue One Updated", "facilities": ["Parkir", "Mushola"]},
        headers=headers,
    )
    assert ok.status_code == 200
    assert ok.json()["name"] == "Venue One Updated"
    assert ok.json()["facilities"] == ["Parkir", "Mushola"]

    bad = client.patch(
        f"/api/manager/venues/{v1.id}",
        json={"manager_id": 999},  # extra="forbid"
        headers=headers,
    )
    assert bad.status_code == 422


def test_court_defaults_inactive_and_d021_activation_completeness(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    mgr1, _mgr2, _cust, v1, _v2 = _seed_managers(db_session)
    headers = _auth_header(mgr1, test_settings)

    created = client.post(
        f"/api/manager/venues/{v1.id}/courts",
        json={"name": "Court Alpha", "description": "Indoor glass"},
        headers=headers,
    )
    assert created.status_code == 201
    court_id = created.json()["id"]
    assert created.json()["is_active"] is False

    # Activation rejected when both pricing and operating hours missing
    r1 = client.patch(f"/api/manager/courts/{court_id}", json={"is_active": True}, headers=headers)
    assert r1.status_code == 409
    assert r1.json()["code"] == "COURT_NOT_CONFIGURED"

    # Add pricing only -> still rejected (operating hours missing)
    pr = client.put(
        f"/api/manager/courts/{court_id}/pricing", json=_full_pricing(), headers=headers
    )
    assert pr.status_code == 200
    r2 = client.patch(f"/api/manager/courts/{court_id}", json={"is_active": True}, headers=headers)
    assert r2.status_code == 409

    # Add all 7 operating hours -> activation succeeds
    hr = client.put(
        f"/api/manager/courts/{court_id}/operating-hours",
        json=_full_schedule(),
        headers=headers,
    )
    assert hr.status_code == 200
    r3 = client.patch(f"/api/manager/courts/{court_id}", json={"is_active": True}, headers=headers)
    assert r3.status_code == 200
    assert r3.json()["is_active"] is True


def test_pricing_validation_rules(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    mgr1, _mgr2, _cust, v1, _v2 = _seed_managers(db_session)
    court = Court(venue_id=v1.id, name="Court Price")
    db_session.add(court)
    db_session.flush()
    headers = _auth_header(mgr1, test_settings)

    # Missing weekend
    r_missing = client.put(
        f"/api/manager/courts/{court.id}/pricing",
        json=[{"day_type": "weekday", "hourly_rate": 250000}],
        headers=headers,
    )
    assert r_missing.status_code == 422

    # Duplicate weekday
    r_dup = client.put(
        f"/api/manager/courts/{court.id}/pricing",
        json=[
            {"day_type": "weekday", "hourly_rate": 250000},
            {"day_type": "weekday", "hourly_rate": 300000},
        ],
        headers=headers,
    )
    assert r_dup.status_code == 422

    # Fractional or non-positive rate rejected
    r_float = client.put(
        f"/api/manager/courts/{court.id}/pricing",
        json=[
            {"day_type": "weekday", "hourly_rate": 250000.5},
            {"day_type": "weekend", "hourly_rate": 300000},
        ],
        headers=headers,
    )
    assert r_float.status_code == 422

    # Ensure zero partial rows inserted
    count = len(
        db_session.execute(select(CourtPricing).where(CourtPricing.court_id == court.id))
        .scalars()
        .all()
    )
    assert count == 0


def test_operating_hours_validation_and_rollback(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    mgr1, _mgr2, _cust, v1, _v2 = _seed_managers(db_session)
    court = Court(venue_id=v1.id, name="Court Hours")
    db_session.add(court)
    db_session.flush()
    headers = _auth_header(mgr1, test_settings)

    # Fewer than 7 days rejected
    assert (
        client.put(
            f"/api/manager/courts/{court.id}/operating-hours",
            json=_full_schedule()[:6],
            headers=headers,
        ).status_code
        == 422
    )

    # Non-whole-hour rejected
    bad_minute = _full_schedule()
    bad_minute[0]["open_time"] = "07:30"
    assert (
        client.put(
            f"/api/manager/courts/{court.id}/operating-hours",
            json=bad_minute,
            headers=headers,
        ).status_code
        == 422
    )

    # Close time past 23:00 rejected
    bad_close = _full_schedule()
    bad_close[0]["close_time"] = "23:30"
    assert (
        client.put(
            f"/api/manager/courts/{court.id}/operating-hours",
            json=bad_close,
            headers=headers,
        ).status_code
        == 422
    )

    # Closed day with open_time rejected
    bad_closed = _full_schedule()
    bad_closed[6] = {
        "day_of_week": 6,
        "is_closed": True,
        "open_time": "08:00",
        "close_time": None,
    }
    assert (
        client.put(
            f"/api/manager/courts/{court.id}/operating-hours",
            json=bad_closed,
            headers=headers,
        ).status_code
        == 422
    )

    # No partial rows persisted
    assert (
        len(
            db_session.execute(
                select(CourtOperatingHours).where(CourtOperatingHours.court_id == court.id)
            )
            .scalars()
            .all()
        )
        == 0
    )


def test_d026_schedule_reduction_conflict_with_active_bookings(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    mgr1, _mgr2, cust, v1, _v2 = _seed_managers(db_session)
    court = Court(venue_id=v1.id, name="Court Schedule")
    db_session.add(court)
    db_session.flush()
    headers = _auth_header(mgr1, test_settings)

    # Initial schedule 07:00..22:00 WIB
    assert (
        client.put(
            f"/api/manager/courts/{court.id}/operating-hours",
            json=_full_schedule("07:00", "22:00"),
            headers=headers,
        ).status_code
        == 200
    )

    # Future Friday 2027-01-15 19:00-21:00 WIB (12:00-14:00 UTC) -> weekday 4
    start_at = datetime(2027, 1, 15, 12, 0, tzinfo=UTC)
    db_session.add(
        Booking(
            booking_code="PDL-20270115-SCH001",
            customer_id=cust.id,
            court_id=court.id,
            start_at=start_at,
            end_at=start_at + timedelta(hours=2),
            duration_hours=2,
            hourly_rate_snapshot=Decimal(250000),
            total_price=Decimal(500000),
            status="confirmed",
        )
    )
    # Cancelled booking on Saturday 2027-01-16 20:00-21:00 WIB (ignored by D-026)
    sat_start = datetime(2027, 1, 16, 13, 0, tzinfo=UTC)
    db_session.add(
        Booking(
            booking_code="PDL-20270116-CAN001",
            customer_id=cust.id,
            court_id=court.id,
            start_at=sat_start,
            end_at=sat_start + timedelta(hours=1),
            duration_hours=1,
            hourly_rate_snapshot=Decimal(320000),
            total_price=Decimal(320000),
            status="cancelled",
        )
    )
    db_session.flush()

    # Closing Friday (day 4) rejected with 409
    close_friday = _full_schedule("07:00", "22:00")
    close_friday[4] = {
        "day_of_week": 4,
        "is_closed": True,
        "open_time": None,
        "close_time": None,
    }
    r_close = client.put(
        f"/api/manager/courts/{court.id}/operating-hours",
        json=close_friday,
        headers=headers,
    )
    assert r_close.status_code == 409
    assert r_close.json()["code"] == "SCHEDULE_CONFLICT_EXISTING_BOOKINGS"

    # Shrinking Friday close_time to 20:00 (cuts off 19:00-21:00) rejected with 409
    shrink_friday = _full_schedule("07:00", "22:00")
    shrink_friday[4]["close_time"] = "20:00"
    assert (
        client.put(
            f"/api/manager/courts/{court.id}/operating-hours",
            json=shrink_friday,
            headers=headers,
        ).status_code
        == 409
    )

    # Shrinking Saturday (only cancelled booking) and keeping Friday 21:00 succeeds
    allowed = _full_schedule("07:00", "22:00")
    allowed[4]["close_time"] = "21:00"
    allowed[5]["close_time"] = "18:00"
    r_ok = client.put(
        f"/api/manager/courts/{court.id}/operating-hours",
        json=allowed,
        headers=headers,
    )
    assert r_ok.status_code == 200
    friday_row = next(r for r in r_ok.json() if r["day_of_week"] == 4)
    assert friday_row["close_time"] == time(21, 0).isoformat()


def test_concurrent_activation_waits_for_config_lock(migrated_engine: Engine) -> None:
    """Multi-connection PostgreSQL test: activation waits on court FOR UPDATE lock."""
    with Session(migrated_engine) as setup:
        mgr = User(
            full_name="Conc Manager",
            email="conc-mgr@example.test",
            password_hash=hash_password("ManagerPass123!"),
            role="venue_manager",
        )
        setup.add(mgr)
        setup.flush()
        venue = Venue(
            manager_id=mgr.id,
            name="Conc Venue",
            slug="conc-venue-audit",
            address="Jl. Audit No. 1",
            area="Jakarta Selatan",
        )
        setup.add(venue)
        setup.flush()
        court = Court(venue_id=venue.id, name="Conc Court", is_active=False)
        setup.add(court)
        setup.commit()
        mgr_id, venue_id, court_id = mgr.id, venue.id, court.id

    lock_acquired = threading.Event()

    def _config_writer() -> None:
        with Session(migrated_engine) as tx1:
            owner = tx1.get(User, mgr_id)
            assert owner is not None
            # Acquire the same court-row lock used by all Batch 2 mutators and hold it
            # until both pricing and 7-day operating hours are committed together.
            _lock_owned_court_or_404(tx1, court_id, owner)
            lock_acquired.set()
            tx1.add_all(
                [
                    CourtPricing(
                        court_id=court_id,
                        day_type=item["day_type"],
                        hourly_rate=Decimal(item["hourly_rate"]),
                    )
                    for item in _full_pricing()
                ]
            )
            tx1.add_all(
                [
                    CourtOperatingHours(
                        court_id=court_id,
                        day_of_week=item["day_of_week"],
                        is_closed=item["is_closed"],
                        open_time=item["open_time"],
                        close_time=item["close_time"],
                    )
                    for item in _full_schedule()
                ]
            )
            tx1.commit()

    def _activator() -> bool:
        lock_acquired.wait(timeout=5)
        with Session(migrated_engine) as tx2:
            owner = tx2.get(User, mgr_id)
            assert owner is not None
            updated = update_manager_court(
                tx2, court_id, owner, CourtUpdateRequest(is_active=True)
            )
            return updated.is_active

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_writer = pool.submit(_config_writer)
            f_activator = pool.submit(_activator)
            f_writer.result(timeout=10)
            activated = f_activator.result(timeout=10)
        assert activated is True
    finally:
        with Session(migrated_engine) as cleanup:
            cleanup.execute(delete(CourtPricing).where(CourtPricing.court_id == court_id))
            cleanup.execute(
                delete(CourtOperatingHours).where(CourtOperatingHours.court_id == court_id)
            )
            cleanup.execute(delete(Court).where(Court.id == court_id))
            cleanup.execute(delete(Venue).where(Venue.id == venue_id))
            cleanup.execute(delete(User).where(User.id == mgr_id))
            cleanup.commit()


def test_manager_read_endpoints_scope_and_authz(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    """Verify GET /manager/venues, /venues/{id}/courts, /courts/{id}/pricing & /operating-hours."""
    mgr1, mgr2, cust, v1, v2 = _seed_managers(db_session)
    v1_inactive_court = Court(venue_id=v1.id, name="Draft Court", is_active=False)
    v2_court = Court(venue_id=v2.id, name="Other Court", is_active=False)
    db_session.add_all([v1_inactive_court, v2_court])
    db_session.flush()

    mgr1_h = _auth_header(mgr1, test_settings)
    mgr2_h = _auth_header(mgr2, test_settings)
    cust_h = _auth_header(cust, test_settings)

    # Seed pricing & operating hours on mgr1's court
    assert (
        client.put(
            f"/api/manager/courts/{v1_inactive_court.id}/pricing",
            json=[
                {"day_type": "weekday", "hourly_rate": 210000},
                {"day_type": "weekend", "hourly_rate": 310000},
            ],
            headers=mgr1_h,
        ).status_code
        == 200
    )
    assert (
        client.put(
            f"/api/manager/courts/{v1_inactive_court.id}/operating-hours",
            json=_full_schedule("08:00", "21:00"),
            headers=mgr1_h,
        ).status_code
        == 200
    )

    # Unauthenticated -> 401
    assert client.get("/api/manager/venues").status_code == 401
    assert client.get(f"/api/manager/venues/{v1.id}/courts").status_code == 401
    assert client.get(f"/api/manager/courts/{v1_inactive_court.id}/pricing").status_code == 401
    assert (
        client.get(f"/api/manager/courts/{v1_inactive_court.id}/operating-hours").status_code == 401
    )

    # Customer -> 403
    assert client.get("/api/manager/venues", headers=cust_h).status_code == 403
    assert client.get(f"/api/manager/venues/{v1.id}/courts", headers=cust_h).status_code == 403

    # Owner reads only their own venues & includes inactive courts
    r_venues = client.get("/api/manager/venues", headers=mgr1_h)
    assert r_venues.status_code == 200
    assert [v["id"] for v in r_venues.json()] == [v1.id]

    r_courts = client.get(f"/api/manager/venues/{v1.id}/courts", headers=mgr1_h)
    assert r_courts.status_code == 200
    assert [c["id"] for c in r_courts.json()] == [v1_inactive_court.id]
    assert r_courts.json()[0]["is_active"] is False

    r_pricing = client.get(f"/api/manager/courts/{v1_inactive_court.id}/pricing", headers=mgr1_h)
    assert r_pricing.status_code == 200
    assert {p["day_type"]: p["hourly_rate"] for p in r_pricing.json()} == {
        "weekday": 210000,
        "weekend": 310000,
    }

    r_hours = client.get(
        f"/api/manager/courts/{v1_inactive_court.id}/operating-hours", headers=mgr1_h
    )
    assert r_hours.status_code == 200
    assert len(r_hours.json()) == 7

    # Cross-owner access -> 403
    assert client.get(f"/api/manager/venues/{v1.id}/courts", headers=mgr2_h).status_code == 403
    assert (
        client.get(f"/api/manager/courts/{v1_inactive_court.id}/pricing", headers=mgr2_h).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/manager/courts/{v1_inactive_court.id}/operating-hours", headers=mgr2_h
        ).status_code
        == 403
    )

    # Nonexistent IDs -> 404
    assert client.get("/api/manager/venues/999999/courts", headers=mgr1_h).status_code == 404
    assert client.get("/api/manager/courts/999999/pricing", headers=mgr1_h).status_code == 404
    assert (
        client.get("/api/manager/courts/999999/operating-hours", headers=mgr1_h).status_code == 404
    )


def test_delete_manager_court_authz_and_booking_guard(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    """DELETE /api/manager/courts/{id}: 401/403/404, 409 if bookings exist, 204 otherwise."""
    mgr1, mgr2, cust, v1, _v2 = _seed_managers(db_session)
    empty_court = Court(venue_id=v1.id, name="Removable Court", is_active=False)
    booked_court = Court(venue_id=v1.id, name="Booked Court", is_active=True)
    db_session.add_all([empty_court, booked_court])
    db_session.flush()

    db_session.add(
        CourtPricing(
            court_id=empty_court.id,
            day_type="weekday",
            hourly_rate=Decimal(200000),
        )
    )
    db_session.add(
        Booking(
            booking_code="PDL-20270120-DEL001",
            customer_id=cust.id,
            court_id=booked_court.id,
            start_at=datetime(2027, 1, 20, 2, 0, tzinfo=UTC),
            end_at=datetime(2027, 1, 20, 3, 0, tzinfo=UTC),
            duration_hours=1,
            hourly_rate_snapshot=Decimal(200000),
            total_price=Decimal(200000),
            status="cancelled",
        )
    )
    db_session.flush()

    mgr1_h = _auth_header(mgr1, test_settings)
    mgr2_h = _auth_header(mgr2, test_settings)
    cust_h = _auth_header(cust, test_settings)

    assert client.delete(f"/api/manager/courts/{empty_court.id}").status_code == 401
    assert (
        client.delete(f"/api/manager/courts/{empty_court.id}", headers=cust_h).status_code == 403
    )
    assert (
        client.delete(f"/api/manager/courts/{empty_court.id}", headers=mgr2_h).status_code == 403
    )
    assert client.delete("/api/manager/courts/999999", headers=mgr1_h).status_code == 404

    # Booking history (even cancelled) blocks deletion with 409
    r_conflict = client.delete(f"/api/manager/courts/{booked_court.id}", headers=mgr1_h)
    assert r_conflict.status_code == 409
    assert r_conflict.json()["code"] == "COURT_HAS_BOOKINGS"

    # Court without bookings deletes cleanly with 204 and cascades config cleanup
    r_del = client.delete(f"/api/manager/courts/{empty_court.id}", headers=mgr1_h)
    assert r_del.status_code == 204
    assert db_session.get(Court, empty_court.id) is None
    remaining_pricing = (
        db_session.execute(
            select(CourtPricing).where(CourtPricing.court_id == empty_court.id)
        )
        .scalars()
        .all()
    )
    assert remaining_pricing == []
