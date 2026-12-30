"""Health and PostgreSQL readiness endpoint."""

from fastapi import APIRouter, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import AppSettings, DbSession
from app.core.errors import AppError
from app.db.session import ping_database

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    database: str
    environment: str
    timezone: str


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check API liveness and PostgreSQL connectivity",
)
def health_check(db: DbSession, settings: AppSettings) -> HealthResponse:
    """Return `200` when the API and PostgreSQL respond, otherwise `503`."""
    try:
        ping_database(db)
    except SQLAlchemyError as exc:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="DATABASE_UNAVAILABLE",
            detail="Koneksi database PostgreSQL tidak tersedia.",
        ) from exc

    return HealthResponse(
        status="ok",
        database="ok",
        environment=settings.app_env,
        timezone=settings.app_timezone,
    )
