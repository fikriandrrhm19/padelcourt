"""Shared FastAPI dependencies (auth & ownership helpers for Phase 3+)."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
    settings: AppSettings,
) -> User:
    """Resolve and validate the authenticated user from a Bearer JWT."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token autentikasi diperlukan.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token tidak valid atau sudah kedaluwarsa.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Akun tidak ditemukan atau tidak aktif.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_customer(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Restrict access to authenticated `customer` accounts (`403` otherwise)."""
    if current_user.role != UserRole.CUSTOMER.value:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="CUSTOMER_ROLE_REQUIRED",
            detail="Endpoint ini hanya dapat diakses oleh pelanggan.",
        )
    return current_user


def require_manager(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Restrict access to authenticated `venue_manager` accounts (`403` otherwise)."""
    if current_user.role != UserRole.VENUE_MANAGER.value:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="MANAGER_ROLE_REQUIRED",
            detail="Endpoint ini hanya dapat diakses oleh pengelola venue.",
        )
    return current_user
