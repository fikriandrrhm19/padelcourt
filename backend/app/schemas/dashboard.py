"""Manager dashboard KPI & occupancy response schemas (Decision D-015)."""

from datetime import date

from pydantic import BaseModel


class OccupancyMetrics(BaseModel):
    """Reusable occupancy metric block (`occupancy_pct` is null when available_hours == 0)."""

    booked_hours: int
    available_hours: int
    occupancy_pct: float | None = None


class DailyOccupancyItem(OccupancyMetrics):
    date: date


class CourtOccupancyItem(OccupancyMetrics):
    court_id: int
    court_name: str


class DashboardSummaryResponse(OccupancyMetrics):
    """KPI summary payload for manager dashboard overview."""

    start_date: date
    end_date: date
    timezone: str = "Asia/Jakarta"
    pending_count: int
    confirmed_count: int
    completed_count: int
    rejected_count: int
    cancelled_count: int
    total_confirmed_value: int
    total_amount_paid: int


class DashboardOccupancyResponse(BaseModel):
    """Detailed occupancy series payload."""

    start_date: date
    end_date: date
    timezone: str = "Asia/Jakarta"
    formula: str = "confirmed_and_completed_hours / active_court_open_hours * 100"
    overall: OccupancyMetrics
    by_date: list[DailyOccupancyItem]
    by_court: list[CourtOccupancyItem]
