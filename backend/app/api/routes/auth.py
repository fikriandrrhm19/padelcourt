"""Authentication endpoints: register, login, and current user profile."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import AppSettings, DbSession, get_current_user
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead
from app.services.auth_service import authenticate_user, register_customer

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(
    request: Request,
    payload: RegisterRequest,
    db: DbSession,
    settings: AppSettings,
) -> TokenResponse:
    """Register a new customer account and return an access token."""
    _ = request
    return register_customer(db, payload, settings)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
def login(
    request: Request,
    payload: LoginRequest,
    db: DbSession,
    settings: AppSettings,
) -> TokenResponse:
    """Authenticate a user and return a signed JWT bearer token."""
    _ = request
    return authenticate_user(db, payload, settings)


@router.get("/me", response_model=UserRead, status_code=status.HTTP_200_OK)
def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> UserRead:
    """Return the currently authenticated user's profile."""
    return UserRead.model_validate(current_user)
