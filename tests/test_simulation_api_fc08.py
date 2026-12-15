"""MD018-FINAL-CLOSURE FC08: simulation + benchmarks through application services."""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import crr.genesis_model  # noqa: F401
from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)
SCOPES = ["simulation:read", "simulation:run"]


def _client(org="org_fc08", scopes=None, token="tok-fc08"):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id=org, name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"a_{org}",
                organization_id=org,
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"k_{org}",
                organization_id=org,
                actor_id=f"a_{org}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=scopes if scopes is not None else SCOPES,
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory)), token


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_simulation_run_through_api():
    client, token = _client()
    r = client.post("/v1/simulation/run", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["frozen"]["all_passed"] is True and d["frozen"]["cases"] == 200
    assert d["leak_scan"]["leak_free"] is True
    assert d["synthetic"] is True
    assert d["scaling"]["scaling_items"] == 152  # full opportunity set of the frozen population
    assert d["scaling"]["oracle_beats_greedy_same_set"] is True
    pop = client.get("/v1/simulation/population", headers=auth(token))
    pop = client.get("/v1/simulation/population", headers=auth(token))
    assert pop.status_code == 200
    assert pop.json()["data"]["organizations"] == 100


def test_benchmarks_through_api_with_honest_classifications():
    client, token = _client()
    r = client.post("/v1/benchmarks/run", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    by_arm = {x["arm"]: x for x in d["results"]}
    assert by_arm["A"]["status"] == "EXECUTED"
    assert by_arm["C"]["status"] == "BLOCKED" and "BLOCKED" in by_arm["C"]["classification"]
    assert by_arm["D"]["status"] == "PARTIAL"
    assert "deterministic variant" in by_arm["D"]["classification"]
    assert "never counted as a full arm" in by_arm["D"]["classification"]
    assert d["suite_digest"]


def test_repeat_run_byte_stable():
    client, token = _client()
    r = client.post("/v1/benchmarks/repeat", headers=auth(token))
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["byte_stable"] is True and d["status"] == "PASS"
    assert d["run_a"] == d["run_b"]


def test_scope_gating_fail_closed():
    client, token = _client("org_fc08b", ["simulation:read"], "tok-fc08b")
    assert client.post("/v1/simulation/run", headers=auth(token)).status_code == 403
    client2, token2 = _client("org_fc08c", [], "tok-fc08c")
    assert client2.post("/v1/benchmarks/run", headers=auth(token2)).status_code == 403
    assert client2.get("/v1/simulation/population", headers=auth(token2)).status_code == 403
