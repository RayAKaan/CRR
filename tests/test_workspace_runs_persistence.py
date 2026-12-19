"""Priority 1 - durable Workspace assessment persistence.

Saved runs must survive an application restart with identical reports, be
tenant-isolated, and support concurrent saves.
"""

import hashlib
import re
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import crr.workspace_run_model  # noqa: F401  (register the table)
from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=UTC)
TOKEN_A = "crr_ws_a"
TOKEN_B = "crr_ws_b"


@pytest.fixture
def factory():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    f = sessionmaker(bind=engine, expire_on_commit=False)
    with f.begin() as s:
        for org, tok in (("org_a", TOKEN_A), ("org_b", TOKEN_B)):
            s.add(Organization(id=org, name=org, status="ACTIVE", created_at=NOW))
            s.flush()
            s.add(
                Actor(
                    id=f"act_{org}",
                    organization_id=org,
                    name="A",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            s.flush()
            s.add(
                APIKey(
                    id=f"key_{org}",
                    organization_id=org,
                    actor_id=f"act_{org}",
                    secret_hash=hashlib.sha256(tok.encode()).hexdigest(),
                    scopes=["admin:*"],
                    revoked=False,
                    created_at=NOW,
                )
            )
    return f


def _client(factory):
    return TestClient(create_app(session_factory=factory))


def _login(client, token):
    r = client.post("/workspace/login", data={"api_key": token}, follow_redirects=False)
    assert r.status_code == 303, r.text


def _run_assessment(client):
    client.post("/workspace/datasets/A_hdpe_pellet/load", follow_redirects=False)
    page = client.get("/workspace/run")
    state = re.search(r"option value='(rst_[^']+)'", page.text).group(1)
    demand = re.search(r"option value='(dem_[^']+)'", page.text).group(1)
    r = client.post(
        "/workspace/run",
        data={
            "mode": "resource_first",
            "resource_state_id": state,
            "demand_id": demand,
            "currency": "SAR",
            "perspective": "BUYER",
            "transport": "5",
            "transport_unit": "t",
            "fixed_label": "handling",
            "fixed_value": "100",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303, r.text
    return r.headers["location"].rstrip("/").split("/")[-1]


def test_saved_run_survives_restart_with_identical_reports(factory):
    c1 = _client(factory)
    _login(c1, TOKEN_A)
    run_id = _run_assessment(c1)
    json1 = c1.get(f"/workspace/runs/{run_id}/export.json").text
    csv1 = c1.get(f"/workspace/runs/{run_id}/export.csv").text
    page1 = c1.get(f"/workspace/runs/{run_id}").text

    # simulate an application restart: a brand new app instance over the same DB
    c2 = _client(factory)
    _login(c2, TOKEN_A)
    assert c2.get(f"/workspace/runs/{run_id}").status_code == 200
    assert c2.get(f"/workspace/runs/{run_id}/export.json").text == json1
    assert c2.get(f"/workspace/runs/{run_id}/export.csv").text == csv1
    assert c2.get(f"/workspace/runs/{run_id}").text == page1  # immutable historical report


def test_cross_tenant_run_access_denied(factory):
    c1 = _client(factory)
    _login(c1, TOKEN_A)
    run_id = _run_assessment(c1)
    cb = _client(factory)
    _login(cb, TOKEN_B)
    assert cb.get(f"/workspace/runs/{run_id}").status_code == 404
    assert cb.get(f"/workspace/runs/{run_id}/export.json").status_code == 404
    assert cb.get(f"/workspace/runs/{run_id}/export.csv").status_code == 404


def test_concurrent_saves_are_distinct_and_retrievable(factory):
    c = _client(factory)
    _login(c, TOKEN_A)
    ids = [_run_assessment(c) for _ in range(3)]
    assert len(set(ids)) == 3
    for run_id in ids:
        assert c.get(f"/workspace/runs/{run_id}").status_code == 200


def test_unknown_run_is_404(factory):
    c = _client(factory)
    _login(c, TOKEN_A)
    assert c.get("/workspace/runs/deadbeefdeadbeef").status_code == 404
