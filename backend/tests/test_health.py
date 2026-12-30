"""Health endpoint and D-020 error envelope tests."""

from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError


def test_health_endpoint_returns_ok(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["timezone"] == "Asia/Jakarta"


def test_health_endpoint_returns_503_when_db_unavailable(
    monkeypatch, test_settings: Settings
) -> None:
    def _boom(_session):
        raise OperationalError("SELECT 1", {}, Exception("down"))

    monkeypatch.setattr("app.api.routes.health.ping_database", _boom)
    app = create_app(test_settings)
    with TestClient(app) as local_client:
        response = local_client.get("/api/health")
    assert response.status_code == 503
    assert response.json()["code"] == "DATABASE_UNAVAILABLE"


def test_error_envelope_for_app_error_and_validation_error(test_settings: Settings) -> None:
    app = create_app(test_settings)
    probe = APIRouter()

    class ProbePayload(BaseModel):
        count: int

    @probe.get("/probe-app-error")
    def _app_err():
        raise AppError(409, "BOOKING_SLOT_UNAVAILABLE", "Slot tidak tersedia.")

    @probe.post("/probe-validation")
    def _val_err(payload: ProbePayload):
        return payload

    app.include_router(probe)
    with TestClient(app) as local_client:
        r1 = local_client.get("/probe-app-error")
        assert r1.status_code == 409
        assert r1.json() == {"detail": "Slot tidak tersedia.", "code": "BOOKING_SLOT_UNAVAILABLE"}

        r2 = local_client.post("/probe-validation", json={"count": "not-an-int"})
        assert r2.status_code == 422
        body = r2.json()
        assert body["code"] == "VALIDATION_ERROR"
        assert isinstance(body["errors"], list) and len(body["errors"]) == 1
