"""Public venue and court discovery tests (D-014, D-021, integer IDR pricing)."""

from datetime import time
from decimal import Decimal

from app.core.security import hash_password
from app.models.enums import DayType, UserRole
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue
from app.services.venue_service import is_court_config_complete
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def _seed_discovery_data(db: Session) -> dict[str, Venue | Court]:
    manager = User(
        full_name="Venue Manager",
        email="discovery_mgr@padelcourt.test",
        password_hash=hash_password("ValidPass123!"),
        role=UserRole.VENUE_MANAGER.value,
        is_active=True,
    )
    db.add(manager)
    db.flush()

    active_venue_1 = Venue(
        manager_id=manager.id,
        name="Senayan Padel Club",
        slug="senayan-padel-club",
        address="Jl. Asia Afrika No. 1",
        area="Jakarta Pusat",
        facilities=["Parkir", "Kafe"],
        is_active=True,
    )
    active_venue_2 = Venue(
        manager_id=manager.id,
        name="Kemang Padel Arena",
        slug="kemang-padel-arena",
        address="Jl. Kemang Raya No. 10",
        area="Jakarta Selatan",
        is_active=True,
    )
    inactive_venue = Venue(
        manager_id=manager.id,
        name="Closed Padel Club",
        slug="closed-padel-club",
        address="Jl. Nonaktif No. 9",
        area="Jakarta Barat",
        is_active=False,
    )
    db.add_all([active_venue_1, active_venue_2, inactive_venue])
    db.flush()

    active_court = Court(
        venue_id=active_venue_1.id,
        name="Court 1 Indoor",
        is_active=True,
    )
    inactive_court = Court(
        venue_id=active_venue_1.id,
        name="Court 2 Draft",
        is_active=False,
    )
    court_under_inactive_venue = Court(
        venue_id=inactive_venue.id,
        name="Ghost Court",
        is_active=True,
    )
    db.add_all([active_court, inactive_court, court_under_inactive_venue])
    db.flush()

    db.add_all(
        [
            CourtPricing(
                court_id=active_court.id,
                day_type=DayType.WEEKDAY.value,
                hourly_rate=Decimal(250000),
            ),
            CourtPricing(
                court_id=active_court.id,
                day_type=DayType.WEEKEND.value,
                hourly_rate=Decimal(350000),
            ),
        ]
    )
    for day in range(7):
        db.add(
            CourtOperatingHours(
                court_id=active_court.id,
                day_of_week=day,
                is_closed=False,
                open_time=time(7, 0),
                close_time=time(22, 0),
            )
        )
    db.commit()

    return {
        "active_venue_1": active_venue_1,
        "active_venue_2": active_venue_2,
        "inactive_venue": inactive_venue,
        "active_court": active_court,
        "inactive_court": inactive_court,
        "court_under_inactive_venue": court_under_inactive_venue,
    }


def test_list_venues_returns_only_active_with_filters_and_pagination(
    client: TestClient,
    db_session: Session,
) -> None:
    _seed_discovery_data(db_session)

    res = client.get("/api/venues")
    assert res.status_code == 200
    body = res.json()
    assert len(body) == 2
    assert {v["slug"] for v in body} == {"senayan-padel-club", "kemang-padel-arena"}
    # Never leak manager/internal identity
    for v in body:
        assert "manager_id" not in v

    by_area = client.get("/api/venues?area=Selatan")
    assert by_area.status_code == 200
    assert [v["slug"] for v in by_area.json()] == ["kemang-padel-arena"]

    by_search = client.get("/api/venues?search=Senayan")
    assert by_search.status_code == 200
    assert [v["slug"] for v in by_search.json()] == ["senayan-padel-club"]

    paged = client.get("/api/venues?limit=1&offset=1")
    assert paged.status_code == 200
    assert len(paged.json()) == 1


def test_venue_detail_visibility_and_404(
    client: TestClient,
    db_session: Session,
) -> None:
    data = _seed_discovery_data(db_session)
    active = data["active_venue_1"]
    inactive = data["inactive_venue"]

    ok = client.get(f"/api/venues/{active.id}")
    assert ok.status_code == 200
    assert ok.json()["name"] == "Senayan Padel Club"
    assert "manager_id" not in ok.json()

    assert client.get(f"/api/venues/{inactive.id}").status_code == 404
    assert client.get("/api/venues/999999").status_code == 404


def test_venue_courts_and_court_detail_visibility_and_integer_idr(
    client: TestClient,
    db_session: Session,
) -> None:
    data = _seed_discovery_data(db_session)
    active_venue = data["active_venue_1"]
    inactive_venue = data["inactive_venue"]
    active_court = data["active_court"]
    inactive_court = data["inactive_court"]
    ghost_court = data["court_under_inactive_venue"]

    courts_res = client.get(f"/api/venues/{active_venue.id}/courts")
    assert courts_res.status_code == 200
    courts = courts_res.json()
    assert len(courts) == 1
    assert courts[0]["id"] == active_court.id

    assert client.get(f"/api/venues/{inactive_venue.id}/courts").status_code == 404
    assert client.get("/api/venues/999999/courts").status_code == 404

    detail_res = client.get(f"/api/courts/{active_court.id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["id"] == active_court.id
    assert len(detail["operating_hours"]) == 7
    rates = {p["day_type"]: p["hourly_rate"] for p in detail["pricing"]}
    assert rates == {"weekday": 250000, "weekend": 350000}
    assert all(type(rate) is int for rate in rates.values())
    assert "bookings" not in detail
    assert "manager_id" not in detail

    assert client.get(f"/api/courts/{inactive_court.id}").status_code == 404
    assert client.get(f"/api/courts/{ghost_court.id}").status_code == 404
    assert client.get("/api/courts/999999").status_code == 404


def test_d021_court_config_completeness_helper(db_session: Session) -> None:
    data = _seed_discovery_data(db_session)
    active_court: Court = data["active_court"]  # type: ignore[assignment]
    inactive_court: Court = data["inactive_court"]  # type: ignore[assignment]

    db_session.refresh(active_court)
    db_session.refresh(inactive_court)
    assert is_court_config_complete(active_court) is True
    assert is_court_config_complete(inactive_court) is False
