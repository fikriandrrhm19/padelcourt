"""Authentication domain service (registration, login, JWT issuance)."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead

GENERIC_LOGIN_ERROR = "Email atau password tidak valid."


def register_customer(
    db: Session,
    payload: RegisterRequest,
    settings: Settings,
) -> TokenResponse:
    """Register a new customer account (role is always forced to `customer`)."""
    existing = db.execute(select(User.id).where(User.email == payload.email)).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="EMAIL_ALREADY_EXISTS",
            detail="Email sudah terdaftar.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=UserRole.CUSTOMER.value,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="EMAIL_ALREADY_EXISTS",
            detail="Email sudah terdaftar.",
        ) from exc

    db.refresh(user)
    token = create_access_token(user.id, settings, role=user.role)
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


def authenticate_user(
    db: Session,
    payload: LoginRequest,
    settings: Settings,
) -> TokenResponse:
    """Authenticate an active user and return a signed JWT bearer token."""
    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            detail=GENERIC_LOGIN_ERROR,
        )

    token = create_access_token(user.id, settings, role=user.role)
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))
