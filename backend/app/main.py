"""FastAPI application factory for PadelCourt."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.api.routes import (
    auth,
    bookings,
    health,
    manager_bookings,
    manager_dashboard,
    manager_venues,
    venues,
)
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.limiter import limiter

OPENAPI_TAGS = [
    {"name": "Health", "description": "API liveness and PostgreSQL readiness."},
    {"name": "Authentication", "description": "Planned for Phase 3."},
    {"name": "Venues", "description": "Planned for Phase 4."},
    {"name": "Courts", "description": "Planned for Phase 4."},
    {"name": "Availability", "description": "Planned for Phase 4."},
    {"name": "Bookings", "description": "Planned for Phase 5."},
    {"name": "Manager", "description": "Planned for Phases 4–5."},
    {"name": "Payments", "description": "Planned for Phase 5."},
]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description="REST API pemesanan dan manajemen venue padel (PadelCourt).",
        openapi_tags=OPENAPI_TAGS,
    )

    application.state.limiter = limiter
    application.add_middleware(SlowAPIMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    register_exception_handlers(application)
    application.include_router(health.router, prefix="/api")
    application.include_router(auth.router, prefix="/api")
    application.include_router(venues.router, prefix="/api")
    application.include_router(manager_venues.router, prefix="/api")
    application.include_router(bookings.router, prefix="/api")
    application.include_router(manager_bookings.router, prefix="/api")
    application.include_router(manager_dashboard.router, prefix="/api")
    return application


app = create_app()
