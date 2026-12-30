"""Authentication endpoint, JWT validation, and rate-limiting tests."""

from datetime import timedelta

import jwt
import pytest
from app.core.config import Settings
from app.core.limiter import limiter
from app.core.security import create_access_token, hash_password
from app.models.enums import UserRole
from app.models.user import User
from app.services.auth_service import GENERIC_LOGIN_ERROR, register_customer
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> None:
    """Isolate SlowAPI in-memory state between tests."""
    limiter.reset()
    yield
    limiter.reset()


def _seed_user(
    db_session: Session,
    *,
    email: str = "member@padelcourt.test",
    password: str = "StrongPass123!",
    role: str = UserRole.CUSTOMER.value,
    is_active: bool = True,
) -> User:
    user = User(
        full_name="Test Member",
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_register_creates_customer_and_hashes_password(
    client: TestClient,
    db_session: Session,
) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Budi Santoso",
            "email": "  Budi@Example.COM ",
            "password": "ValidPassword123!",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert body["user"]["email"] == "budi@example.com"
    assert body["user"]["role"] == "customer"
    assert "password_hash" not in body["user"]
    assert "password_hash" not in body

    stored = db_session.execute(
        select(User).where(User.email == "budi@example.com")
    ).scalar_one()
    assert stored.password_hash != "ValidPassword123!"
    assert stored.password_hash.startswith("$2")
    assert stored.role == "customer"


def test_register_rejects_client_supplied_role(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Sneaky User",
            "email": "sneaky@example.com",
            "password": "ValidPassword123!",
            "role": "venue_manager",
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_register_rejects_duplicate_email_case_insensitive(client: TestClient) -> None:
    payload = {
        "full_name": "First User",
        "email": "dup@example.com",
        "password": "ValidPassword123!",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second User",
            "email": "  DUP@Example.COM  ",
            "password": "AnotherPassword123!",
        },
    )
    assert second.status_code == 409
    assert second.json()["code"] == "EMAIL_ALREADY_EXISTS"


def test_register_handles_concurrent_integrity_error(
    db_session: Session,
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.errors import AppError
    from app.schemas.auth import RegisterRequest

    def _raise_integrity() -> None:
        raise IntegrityError("INSERT INTO users", {}, Exception("duplicate key"))

    monkeypatch.setattr(db_session, "commit", _raise_integrity)

    req = RegisterRequest(
        full_name="Race User",
        email="race@example.com",
        password="ValidPassword123!",
    )
    with pytest.raises(AppError) as exc_info:
        register_customer(db_session, req, test_settings)

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "EMAIL_ALREADY_EXISTS"


@pytest.mark.parametrize(
    "password",
    [
        "short7",
        "a" * 73,
    ],
)
def test_register_rejects_invalid_passwords(client: TestClient, password: str) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Invalid Pass",
            "email": "badpass@example.com",
            "password": password,
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_login_success_and_generic_error_on_failure(
    client: TestClient,
    db_session: Session,
) -> None:
    _seed_user(db_session, email="active@example.com", password="CorrectPassword1!")
    _seed_user(
        db_session,
        email="disabled@example.com",
        password="CorrectPassword1!",
        is_active=False,
    )

    ok = client.post(
        "/api/auth/login",
        json={"email": " ACTIVE@Example.com ", "password": "CorrectPassword1!"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "active@example.com"
    assert "password_hash" not in ok.json()["user"]

    unknown = client.post(
        "/api/auth/login",
        json={"email": "missing@example.com", "password": "CorrectPassword1!"},
    )
    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": "active@example.com", "password": "WrongPassword1!"},
    )
    inactive = client.post(
        "/api/auth/login",
        json={"email": "disabled@example.com", "password": "CorrectPassword1!"},
    )

    for res in (unknown, wrong_pw, inactive):
        assert res.status_code == 401
        assert res.json()["code"] == "INVALID_CREDENTIALS"
        assert res.json()["detail"] == GENERIC_LOGIN_ERROR


def test_me_and_jwt_validation_cases(
    client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    user = _seed_user(db_session, email="jwt@example.com")
    valid_token = create_access_token(user.id, test_settings, role=user.role)

    me_ok = client.get("/api/auth/me", headers={"Authorization": f"Bearer {valid_token}"})
    assert me_ok.status_code == 200
    assert me_ok.json()["email"] == "jwt@example.com"
    assert "password_hash" not in me_ok.json()

    # Missing credentials
    assert client.get("/api/auth/me").status_code == 401
    # Invalid scheme
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Basic {valid_token}"}).status_code
        == 401
    )
    # Malformed token
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )
    # Expired token
    expired_token = create_access_token(
        user.id, test_settings, role=user.role, expires_delta=timedelta(minutes=-5)
    )
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code
        == 401
    )
    # Invalid signature
    wrong_sig_token = jwt.encode(
        {"sub": str(user.id), "iat": 1, "exp": 9999999999},
        "completely-different-secret-key-at-least-32-chars",
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {wrong_sig_token}"}
        ).status_code
        == 401
    )
    # Disabled user token rejected
    user.is_active = False
    db_session.commit()
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {valid_token}"}).status_code
        == 401
    )


def test_rate_limiting_register_returns_429(client: TestClient) -> None:
    statuses = []
    for i in range(6):
        res = client.post(
            "/api/auth/register",
            json={
                "full_name": f"Rate User {i}",
                "email": f"rate{i}@example.com",
                "password": "ValidPassword123!",
            },
        )
        statuses.append(res.status_code)

    assert statuses[:5] == [201, 201, 201, 201, 201]
    assert statuses[5] == 429


def test_rate_limiting_login_returns_429(client: TestClient) -> None:
    statuses = []
    for _ in range(11):
        res = client.post(
            "/api/auth/login",
            json={"email": "nobody@example.com", "password": "WrongPassword1!"},
        )
        statuses.append(res.status_code)

    assert all(code == 401 for code in statuses[:10])
    assert statuses[10] == 429
