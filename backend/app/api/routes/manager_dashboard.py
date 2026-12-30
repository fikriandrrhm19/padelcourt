"""Manager dashboard KPI & occupancy analytics endpoints (Phase 5 – Batch 3)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import DbSession, require_manager
from app.models.user import User
from app.schemas.dashboard import DashboardOccupancyResponse, DashboardSummaryResponse
from app.services.dashboard_service import (
    get_dashboard_occupancy,
    get_dashboard_summary,
)

router = APIRouter(prefix="/manager/dashboard", tags=["Manager"])


@router.get("/summary", response_model=DashboardSummaryResponse, status_code=status.HTTP_200_OK)
def read_dashboard_summary(
    db: DbSession,
    manager: Annotated[User, Depends(require_manager)],
    venue_id: Annotated[int | None, Query(gt=0)] = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> DashboardSummaryResponse:
    """Return KPI counts, monetary totals, and weighted occupancy for owned venues."""
    return get_dashboard_summary(
        db,
        manager,
        venue_id=venue_id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/occupancy",
    response_model=DashboardOccupancyResponse,
    status_code=status.HTTP_200_OK,
)
def read_dashboard_occupancy(
    db: DbSession,
    manager: Annotated[User, Depends(require_manager)],
    venue_id: Annotated[int | None, Query(gt=0)] = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> DashboardOccupancyResponse:
    """Return weighted overall, daily, and per-court occupancy series (Decision D-015)."""
    return get_dashboard_occupancy(
        db,
        manager,
        venue_id=venue_id,
        start_date=start_date,
        end_date=end_date,
    )
