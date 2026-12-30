"""PostgreSQL tests for booking management, status lifecycle, and simulated payments (Batch 2)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import create_access_token, hash_password
from app.core.time import BUSINESS_TZ, to_business_tz, utc_now
from app.models.booking import Booking, Payment
from app.models.enums import BookingStatus, DayType, PaymentStatus, UserRole
from app.models.schedule import CourtOperatingHours, CourtPricing
from app.models.user import User
from app.models.venue import Court, Venue
from app.schemas.booking import BookingStatusUpdateRequest
from app.services.booking_service import cancel_customer_booking
from app.services.manager_booking_service import update_booking_status


def _auth_header(user: User, test_settings) -> dict[str, str]:
    token = create_access_token(user.id, test_settings, role=user.role)
    return {"Authorization": f"Bearer {token}"}


def _next_weekday(weekday: int) -> date:
    today = to_business_tz(utc_now(), BUSINESS_TZ).date()
    days_ahead = (weekday - today.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return today + timedelta(days=days_ahead)


def _seed_booking(
    db: Session,
    *,
    customer: User,
    court: Court,
    start_at: datetime,
    duration_hours: int = 2,
    hourly_rate: int = 250_000,
    deposit_amount: int = 150_000,
    status: str = BookingStatus.PENDING.value,
) -> tuple[Booking, Payment]:
    total = hourly_rate * duration_hours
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
        deposit_amount=Decimal(deposit_amount),
        amount_paid=Decimal(0),
        status=PaymentStatus.UNPAID.value,
    )
    db.add_all([booking, payment])
    db.flush()
    return booking, payment


def _seed_world(db: Session) -> tuple[User, User, User, User, Venue, Venue, Court, Court]:
    suffix = uuid4().hex[:6]
    cust_a = User(
        full_name="Customer A",
        email=f"ca-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.CUSTOMER.value,
    )
    cust_b = User(
        full_name="Customer B",
        email=f"cb-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.CUSTOMER.value,
    )
    mgr_a = User(
        full_name="Manager A",
        email=f"ma-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.VENUE_MANAGER.value,
    )
    mgr_b = User(
        full_name="Manager B",
        email=f"mb-{suffix}@example.com",
        password_hash=hash_password("StrongPass123!"),
        role=UserRole.VENUE_MANAGER.value,
    )
    db.add_all([cust_a, cust_b, mgr_a, mgr_b])
    db.flush()

    venue_a = Venue(
        manager_id=mgr_a.id,
        name=f"Arena A {suffix}",
        slug=f"arena-a-{suffix}",
        address="Jl. A No. 1",
        area="Jakarta Selatan",
        is_active=True,
    )
    venue_b = Venue(
        manager_id=mgr_b.id,
        name=f"Arena B {suffix}",
        slug=f"arena-b-{suffix}",
        address="Jl. B No. 1",
        area="Jakarta Pusat",
        is_active=True,
    )
    db.add_all([venue_a, venue_b])
    db.flush()

    court_a = Court(venue_id=venue_a.id, name="Court A1", is_active=True)
    court_b = Court(venue_id=venue_b.id, name="Court B1", is_active=True)
    db.add_all([court_a, court_b])
    db.flush()

    for court in (court_a, court_b):
        db.add_all(
            [
                CourtPricing(
                    court_id=court.id,
                    day_type=DayType.WEEKDAY.value,
                    hourly_rate=Decimal(250_000),
                ),
                CourtPricing(
                    court_id=court.id,
                    day_type=DayType.WEEKEND.value,
                    hourly_rate=Decimal(350_000),
                ),
            ]
        )
        for day in range(7):
            db.add(
                CourtOperatingHours(
                    court_id=court.id,
                    day_of_week=day,
                    is_closed=False,
                    open_time=time(8, 0),
                    close_time=time(22, 0),
                )
            )
    db.flush()
    return cust_a, cust_b, mgr_a, mgr_b, venue_a, venue_b, court_a, court_b


def test_customer_list_detail_and_cancel_ownership(
    client: TestClient, db_session: Session, test_settings
) -> None:
    cust_a, cust_b, mgr_a, mgr_b, _va, _vb, court_a, court_b = _seed_world(db_session)
    target = _next_weekday(2)
    s1 = datetime.combine(target, time(9, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    s2 = datetime.combine(target, time(12, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)

    b1, _p1 = _seed_booking(db_session, customer=cust_a, court=court_a, start_at=s1)
    b2, _p2 = _seed_booking(db_session, customer=cust_b, court=court_b, start_at=s2)

    # Customer A lists only own bookings
    r_list = client.get("/api/bookings/me", headers=_auth_header(cust_a, test_settings))
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 1
    assert r_list.json()["items"][0]["id"] == b1.id

    # Manager rejected on customer endpoint
    assert (
        client.get("/api/bookings/me", headers=_auth_header(mgr_a, test_settings)).status_code
        == 403
    )

    # Detail access matrix: owner 200, assigned mgr 200, others 403, missing 404
    assert (
        client.get(f"/api/bookings/{b1.id}", headers=_auth_header(cust_a, test_settings)).status_code
        == 200
    )
    assert (
        client.get(f"/api/bookings/{b1.id}", headers=_auth_header(mgr_a, test_settings)).status_code
        == 200
    )
    assert (
        client.get(f"/api/bookings/{b1.id}", headers=_auth_header(cust_b, test_settings)).status_code
        == 403
    )
    assert (
        client.get(f"/api/bookings/{b1.id}", headers=_auth_header(mgr_b, test_settings)).status_code
        == 403
    )
    assert (
        client.get(
            "/api/bookings/99999999", headers=_auth_header(cust_a, test_settings)
        ).status_code
        == 404
    )

    # Customer B cannot cancel A's booking
    assert (
        client.patch(
            f"/api/bookings/{b1.id}/cancel",
            headers=_auth_header(cust_b, test_settings),
        ).status_code
        == 403
    )

    # Customer A cancels pending booking
    r_cancel = client.patch(
        f"/api/bookings/{b1.id}/cancel",
        headers=_auth_header(cust_a, test_settings),
        json={"cancellation_note": "Berhalangan hadir"},
    )
    assert r_cancel.status_code == 200
    assert r_cancel.json()["status"] == "cancelled"
    assert r_cancel.json()["cancellation_note"] == "Berhalangan hadir"

    # Second cancel fails with 409
    r_again = client.patch(
        f"/api/bookings/{b1.id}/cancel",
        headers=_auth_header(cust_a, test_settings),
    )
    assert r_again.status_code == 409
    assert r_again.json()["code"] == "INVALID_STATUS_TRANSITION"

    # Customer cannot cancel a confirmed booking
    b2.status = BookingStatus.CONFIRMED.value
    db_session.flush()
    r_conf_cancel = client.patch(
        f"/api/bookings/{b2.id}/cancel",
        headers=_auth_header(cust_b, test_settings),
    )
    assert r_conf_cancel.status_code == 409
    assert r_conf_cancel.json()["code"] == "INVALID_STATUS_TRANSITION"


def test_manager_list_filters_and_status_transitions(
    client: TestClient, db_session: Session, test_settings
) -> None:
    cust_a, _cb, mgr_a, mgr_b, venue_a, venue_b, court_a, court_b = _seed_world(db_session)
    target = _next_weekday(3)
    s_future = datetime.combine(target, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    s_past = datetime.combine(
        to_business_tz(utc_now(), BUSINESS_TZ).date() - timedelta(days=2),
        time(10, 0),
        tzinfo=BUSINESS_TZ,
    ).astimezone(UTC)

    b_a, _pa = _seed_booking(db_session, customer=cust_a, court=court_a, start_at=s_future)
    b_past, _pp = _seed_booking(
        db_session,
        customer=cust_a,
        court=court_a,
        start_at=s_past,
        status=BookingStatus.CONFIRMED.value,
    )
    _b_b, _pb = _seed_booking(db_session, customer=cust_a, court=court_b, start_at=s_future)

    mgr_a_hdr = _auth_header(mgr_a, test_settings)
    mgr_b_hdr = _auth_header(mgr_b, test_settings)

    # Customer rejected on manager list
    assert (
        client.get("/api/manager/bookings", headers=_auth_header(cust_a, test_settings)).status_code
        == 403
    )
    # Foreign venue filter rejected
    assert (
        client.get(
            "/api/manager/bookings", headers=mgr_a_hdr, params={"venue_id": venue_b.id}
        ).status_code
        == 403
    )
    # Manager A sees only Venue A's 2 bookings
    r_list = client.get(
        "/api/manager/bookings",
        headers=mgr_a_hdr,
        params={"venue_id": venue_a.id, "status": "pending"},
    )
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 1
    assert r_list.json()["items"][0]["id"] == b_a.id

    # Manager B cannot mutate Manager A's booking
    assert (
        client.patch(
            f"/api/manager/bookings/{b_a.id}/status",
            headers=mgr_b_hdr,
            json={"status": "confirmed"},
        ).status_code
        == 403
    )

    # pending -> confirmed allowed even while unpaid (D-022)
    r_conf = client.patch(
        f"/api/manager/bookings/{b_a.id}/status",
        headers=mgr_a_hdr,
        json={"status": "confirmed"},
    )
    assert r_conf.status_code == 200
    assert r_conf.json()["status"] == "confirmed"
    assert r_conf.json()["payment"]["status"] == "unpaid"

    # confirmed -> completed before end_at fails with 409
    r_early = client.patch(
        f"/api/manager/bookings/{b_a.id}/status",
        headers=mgr_a_hdr,
        json={"status": "completed"},
    )
    assert r_early.status_code == 409
    assert r_early.json()["code"] == "INVALID_STATUS_TRANSITION"

    # confirmed -> cancelled by manager allowed
    r_mgr_cancel = client.patch(
        f"/api/manager/bookings/{b_a.id}/status",
        headers=mgr_a_hdr,
        json={"status": "cancelled", "cancellation_note": "Maintenance"},
    )
    assert r_mgr_cancel.status_code == 200
    assert r_mgr_cancel.json()["status"] == "cancelled"

    # cancelled -> confirmed rejected (terminal)
    assert (
        client.patch(
            f"/api/manager/bookings/{b_a.id}/status",
            headers=mgr_a_hdr,
            json={"status": "confirmed"},
        ).status_code
        == 409
    )

    # Past confirmed -> completed succeeds, then cannot be cancelled
    r_done = client.patch(
        f"/api/manager/bookings/{b_past.id}/status",
        headers=mgr_a_hdr,
        json={"status": "completed"},
    )
    assert r_done.status_code == 200
    assert r_done.json()["status"] == "completed"
    assert (
        client.patch(
            f"/api/manager/bookings/{b_past.id}/status",
            headers=mgr_a_hdr,
            json={"status": "cancelled"},
        ).status_code
        == 409
    )


def test_simulated_payment_d022_and_zero_deposit(
    client: TestClient, db_session: Session, test_settings
) -> None:
    cust_a, _cb, mgr_a, mgr_b, _va, _vb, court_a, _cb_court = _seed_world(db_session)
    target = _next_weekday(4)
    s1 = datetime.combine(target, time(9, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
    s2 = datetime.combine(target, time(13, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)

    b1, _p1 = _seed_booking(
        db_session,
        customer=cust_a,
        court=court_a,
        start_at=s1,
        duration_hours=2,
        hourly_rate=250_000,
        deposit_amount=150_000,
    )
    b_zero, _pz = _seed_booking(
        db_session,
        customer=cust_a,
        court=court_a,
        start_at=s2,
        duration_hours=1,
        hourly_rate=200_000,
        deposit_amount=0,
    )
    mgr_a_hdr = _auth_header(mgr_a, test_settings)

    # Foreign manager rejected
    assert (
        client.patch(
            f"/api/manager/bookings/{b1.id}/payment",
            headers=_auth_header(mgr_b, test_settings),
            json={"amount_paid": 150_000},
        ).status_code
        == 403
    )

    # 0 -> deposit_paid (150_000), booking status remains pending
    r_dep = client.patch(
        f"/api/manager/bookings/{b1.id}/payment",
        headers=mgr_a_hdr,
        json={"amount_paid": 150_000, "payment_note": "Transfer DP"},
    )
    assert r_dep.status_code == 200
    assert r_dep.json()["status"] == "pending"
    assert r_dep.json()["payment"]["status"] == "deposit_paid"

    # Decreasing amount_paid WITHOUT payment_note rejected (D-022)
    r_no_note = client.patch(
        f"/api/manager/bookings/{b1.id}/payment",
        headers=mgr_a_hdr,
        json={"amount_paid": 100_000},
    )
    assert r_no_note.status_code == 422
    assert r_no_note.json()["code"] == "PAYMENT_NOTE_REQUIRED"

    # Decreasing amount_paid WITH payment_note succeeds
    r_corr = client.patch(
        f"/api/manager/bookings/{b1.id}/payment",
        headers=mgr_a_hdr,
        json={"amount_paid": 100_000, "payment_note": "Koreksi nominal"},
    )
    assert r_corr.status_code == 200
    assert r_corr.json()["payment"]["amount_paid"] == 100_000
    assert r_corr.json()["payment"]["status"] == "unpaid"

    # Overpayment rejected
    assert (
        client.patch(
            f"/api/manager/bookings/{b1.id}/payment",
            headers=mgr_a_hdr,
            json={"amount_paid": 500_001},
        ).status_code
        == 422
    )

    # Zero-deposit booking: 100_000 -> deposit_paid, 200_000 -> paid
    r_z1 = client.patch(
        f"/api/manager/bookings/{b_zero.id}/payment",
        headers=mgr_a_hdr,
        json={"amount_paid": 100_000},
    )
    assert r_z1.status_code == 200
    assert r_z1.json()["payment"]["status"] == "deposit_paid"

    r_z2 = client.patch(
        f"/api/manager/bookings/{b_zero.id}/payment",
        headers=mgr_a_hdr,
        json={"amount_paid": 200_000},
    )
    assert r_z2.status_code == 200
    assert r_z2.json()["payment"]["status"] == "paid"

    # Payment edit blocked on cancelled booking
    client.patch(
        f"/api/manager/bookings/{b1.id}/status",
        headers=mgr_a_hdr,
        json={"status": "cancelled"},
    )
    r_locked = client.patch(
        f"/api/manager/bookings/{b1.id}/payment",
        headers=mgr_a_hdr,
        json={"amount_paid": 500_000},
    )
    assert r_locked.status_code == 409
    assert r_locked.json()["code"] == "PAYMENT_EDIT_FORBIDDEN"


def test_concurrent_customer_cancel_vs_manager_confirm(migrated_engine: Engine) -> None:
    with Session(migrated_engine) as setup_db:
        cust_a, cust_b, mgr_a, mgr_b, va, vb, ca, cb = _seed_world(setup_db)
        target = _next_weekday(5)
        start_at = datetime.combine(target, time(10, 0), tzinfo=BUSINESS_TZ).astimezone(UTC)
        booking, _payment = _seed_booking(setup_db, customer=cust_a, court=ca, start_at=start_at)
        setup_db.commit()

        booking_id = booking.id
        cust_ids = [cust_a.id, cust_b.id, mgr_a.id, mgr_b.id]
        venue_ids = [va.id, vb.id]
        court_ids = [ca.id, cb.id]
        cust_a_id, mgr_a_id = cust_a.id, mgr_a.id

    barrier = Barrier(2)

    def _cancel() -> str:
        with Session(migrated_engine) as db:
            user = db.get(User, cust_a_id)
            assert user is not None
            barrier.wait()
            try:
                cancel_customer_booking(db, booking_id, user)
                return "cancelled"
            except AppError as exc:
                return f"error:{exc.status_code}:{exc.code}"

    def _confirm() -> str:
        with Session(migrated_engine) as db:
            mgr = db.get(User, mgr_a_id)
            assert mgr is not None
            barrier.wait()
            try:
                update_booking_status(
                    db, booking_id, mgr, BookingStatusUpdateRequest(status=BookingStatus.CONFIRMED)
                )
                return "confirmed"
            except AppError as exc:
                return f"error:{exc.status_code}:{exc.code}"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_cancel = pool.submit(_cancel)
            f_confirm = pool.submit(_confirm)
            results = sorted([f_cancel.result(timeout=10), f_confirm.result(timeout=10)])

        assert results in (
            ["cancelled", "error:409:INVALID_STATUS_TRANSITION"],
            ["confirmed", "error:409:INVALID_STATUS_TRANSITION"],
        )
    finally:
        with Session(migrated_engine) as cleanup:
            cleanup.execute(delete(Payment).where(Payment.booking_id == booking_id))
            cleanup.execute(delete(Booking).where(Booking.id == booking_id))
            cleanup.execute(delete(CourtPricing).where(CourtPricing.court_id.in_(court_ids)))
            cleanup.execute(
                delete(CourtOperatingHours).where(CourtOperatingHours.court_id.in_(court_ids))
            )
            cleanup.execute(delete(Court).where(Court.id.in_(court_ids)))
            cleanup.execute(delete(Venue).where(Venue.id.in_(venue_ids)))
            cleanup.execute(delete(User).where(User.id.in_(cust_ids)))
            cleanup.commit()
