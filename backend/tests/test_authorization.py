"""Authorization, role-guard, and D-014 ownership helper tests."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

import pytest
from app.api.deps import DbSession, require_customer, require_manager
from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password
from app.models.booking import Booking
from app.models.enums import UserRole
from app.models.user import User
from app.models.venue import Court, Venue
from app.services.ownership import (
    get_customer_booking,
    get_manager_booking,
    get_owned_court,
    get_owned_venue,
)
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def _create_user(db: Session, email: str, role: str) -> User:
    user = User(
        full_name=email.split("@")[0].title(),
        email=email,
        password_hash=hash_password("ValidPass123!"),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def _seed_ownership_graph(db: Session) -> dict[str, object]:
    manager_a = _create_user(db, "mgr_a@padelcourt.test", UserRole.VENUE_MANAGER.value)
    manager_b = _create_user(db, "mgr_b@padelcourt.test", UserRole.VENUE_MANAGER.value)
    customer_a = _create_user(db, "cust_a@padelcourt.test", UserRole.CUSTOMER.value)
    customer_b = _create_user(db, "cust_b@padelcourt.test", UserRole.CUSTOMER.value)

    venue_a = Venue(
        manager_id=manager_a.id,
        name="Arena A",
        slug="arena-a-authz",
        address="Jl. A No. 1",
        area="Jakarta Selatan",
    )
    venue_b = Venue(
        manager_id=manager_b.id,
        name="Arena B",
        slug="arena-b-authz",
        address="Jl. B No. 2",
        area="Jakarta Pusat",
    )
    db.add_all([venue_a, venue_b])
    db.flush()

    court_a = Court(venue_id=venue_a.id, name="Court A1", is_active=True)
    court_b = Court(venue_id=venue_b.id, name="Court B1", is_active=True)
    db.add_all([court_a, court_b])
    db.flush()

    booking_a = Booking(
        booking_code="PDL-20270110-AAAA01",
        customer_id=customer_a.id,
        court_id=court_a.id,
        start_at=datetime(2027, 1, 10, 2, 0, tzinfo=UTC),
        end_at=datetime(2027, 1, 10, 3, 0, tzinfo=UTC),
        duration_hours=1,
        hourly_rate_snapshot=Decimal(200000),
        total_price=Decimal(200000),
        status="pending",
    )
    booking_b = Booking(
        booking_code="PDL-20270110-BBBB02",
        customer_id=customer_b.id,
        court_id=court_b.id,
        start_at=datetime(2027, 1, 10, 4, 0, tzinfo=UTC),
        end_at=datetime(2027, 1, 10, 5, 0, tzinfo=UTC),
        duration_hours=1,
        hourly_rate_snapshot=Decimal(250000),
        total_price=Decimal(250000),
        status="pending",
    )
    db.add_all([booking_a, booking_b])
    db.commit()

    return {
        "manager_a": manager_a,
        "manager_b": manager_b,
        "customer_a": customer_a,
        "customer_b": customer_b,
        "venue_a": venue_a,
        "venue_b": venue_b,
        "court_a": court_a,
        "court_b": court_b,
        "booking_a": booking_a,
        "booking_b": booking_b,
    }


def test_manager_venue_and_court_ownership(db_session: Session) -> None:
    data = _seed_ownership_graph(db_session)
    mgr_a: User = data["manager_a"]  # type: ignore[assignment]
    venue_a: Venue = data["venue_a"]  # type: ignore[assignment]
    venue_b: Venue = data["venue_b"]  # type: ignore[assignment]
    court_a: Court = data["court_a"]  # type: ignore[assignment]
    court_b: Court = data["court_b"]  # type: ignore[assignment]

    # Valid ownership access allowed
    assert get_owned_venue(db_session, venue_a.id, mgr_a).id == venue_a.id
    assert get_owned_court(db_session, court_a.id, mgr_a).id == court_a.id

    # Cross-owner access -> 403
    with pytest.raises(AppError) as venue_err:
        get_owned_venue(db_session, venue_b.id, mgr_a)
    assert venue_err.value.status_code == 403

    with pytest.raises(AppError) as court_err:
        get_owned_court(db_session, court_b.id, mgr_a)
    assert court_err.value.status_code == 403

    # Nonexistent resources -> 404
    with pytest.raises(AppError) as missing_venue:
        get_owned_venue(db_session, 999999, mgr_a)
    assert missing_venue.value.status_code == 404

    with pytest.raises(AppError) as missing_court:
        get_owned_court(db_session, 999999, mgr_a)
    assert missing_court.value.status_code == 404


def test_customer_and_manager_booking_ownership(db_session: Session) -> None:
    data = _seed_ownership_graph(db_session)
    mgr_a: User = data["manager_a"]  # type: ignore[assignment]
    cust_a: User = data["customer_a"]  # type: ignore[assignment]
    booking_a: Booking = data["booking_a"]  # type: ignore[assignment]
    booking_b: Booking = data["booking_b"]  # type: ignore[assignment]

    # Valid ownership access allowed
    assert get_customer_booking(db_session, booking_a.id, cust_a).id == booking_a.id
    assert get_manager_booking(db_session, booking_a.id, mgr_a).id == booking_a.id

    # Cross-owner access -> 403
    with pytest.raises(AppError) as cust_err:
        get_customer_booking(db_session, booking_b.id, cust_a)
    assert cust_err.value.status_code == 403

    with pytest.raises(AppError) as mgr_err:
        get_manager_booking(db_session, booking_b.id, mgr_a)
    assert mgr_err.value.status_code == 403

    # Nonexistent bookings -> 404
    with pytest.raises(AppError) as missing_cust:
        get_customer_booking(db_session, 999999, cust_a)
    assert missing_cust.value.status_code == 404

    with pytest.raises(AppError) as missing_mgr:
        get_manager_booking(db_session, 999999, mgr_a)
    assert missing_mgr.value.status_code == 404


def test_role_guards_and_unauthenticated_http_responses(
    client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    data = _seed_ownership_graph(db_session)
    mgr_a: User = data["manager_a"]  # type: ignore[assignment]
    cust_a: User = data["customer_a"]  # type: ignore[assignment]
    venue_a: Venue = data["venue_a"]  # type: ignore[assignment]
    venue_b: Venue = data["venue_b"]  # type: ignore[assignment]

    @client.app.get("/_test/manager-only/venues/{venue_id}")
    def _mgr_venue(
        venue_id: int,
        db: DbSession,
        manager: Annotated[User, Depends(require_manager)],
    ) -> dict[str, int]:
        venue = get_owned_venue(db, venue_id, manager)
        return {"venue_id": venue.id}

    @client.app.get("/_test/customer-only")
    def _cust_only(
        customer: Annotated[User, Depends(require_customer)],
    ) -> dict[str, int]:
        return {"customer_id": customer.id}

    mgr_token = create_access_token(mgr_a.id, test_settings, role=mgr_a.role)
    cust_token = create_access_token(cust_a.id, test_settings, role=cust_a.role)

    # Unauthenticated -> 401
    assert client.get(f"/_test/manager-only/venues/{venue_a.id}").status_code == 401
    assert client.get("/_test/customer-only").status_code == 401

    # Role mismatches -> 403
    assert (
        client.get(
            f"/_test/manager-only/venues/{venue_a.id}",
            headers={"Authorization": f"Bearer {cust_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/_test/customer-only",
            headers={"Authorization": f"Bearer {mgr_token}"},
        ).status_code
        == 403
    )

    # Ownership enforcement over HTTP -> 200 / 403 / 404
    assert (
        client.get(
            f"/_test/manager-only/venues/{venue_a.id}",
            headers={"Authorization": f"Bearer {mgr_token}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/_test/manager-only/venues/{venue_b.id}",
            headers={"Authorization": f"Bearer {mgr_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/_test/manager-only/venues/999999",
            headers={"Authorization": f"Bearer {mgr_token}"},
        ).status_code
        == 404
    )
