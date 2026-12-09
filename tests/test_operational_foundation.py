"""Compatibility and safe telemetry checks for the operational probes."""

import logging

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from crr.api import create_app


def test_readiness_executes_a_database_probe():
    engine = create_engine("sqlite://")
    with TestClient(create_app(sessionmaker(bind=engine))) as client:
        response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_failure_is_opaque_and_liveness_stays_available(caplog):
    def unavailable_session():
        raise SQLAlchemyError("synthetic-private-connection-details")

    with (
        caplog.at_level(logging.INFO, logger="crr.requests"),
        TestClient(create_app(unavailable_session)) as client,
    ):
        health = client.get("/health")
        readiness = client.get("/ready")
    assert (health.status_code, health.json()) == (200, {"status": "ok"})
    assert (readiness.status_code, readiness.json()) == (503, {"status": "unavailable"})
    assert "synthetic-private-connection-details" not in str(caplog.records)
    assert any(record.crr_status == 503 for record in caplog.records)


def test_request_log_uses_route_template_and_server_generated_trace(caplog):
    with caplog.at_level(logging.INFO, logger="crr.requests"), TestClient(create_app()) as client:
        response = client.get(
            "/v1/organizations/private-org?item=private-query",
            headers={"X-Request-ID": "external-reference"},
        )
    (record,) = caplog.records
    assert response.status_code == 401
    assert response.headers["X-Request-ID"] == "external-reference"
    assert record.crr_trace_id.startswith("req_")
    assert record.crr_trace_id != "external-reference"
    assert record.crr_route == "/v1/organizations/{organization_id}"
    assert record.crr_status == 401
    assert record.crr_duration_ms >= 0
    assert "private-" not in repr(record.__dict__)
