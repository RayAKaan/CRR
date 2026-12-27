"""R06 - Durable Cloud API surface tests (/v1/cloud/durable/*)."""

import hashlib
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
TOKEN = "crr_durable_api_token"


@pytest.fixture
def client():
    import crr.cloud_durable  # noqa: F401
    import crr.genesis_model  # noqa: F401
    import crr.intelligence_model  # noqa: F401

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as s:
        s.add(Organization(id="org_d", name="D", status="ACTIVE", created_at=NOW))
        s.add(
            Actor(
                id="act_d",
                organization_id="org_d",
                name="D",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        s.add(
            APIKey(
                id="key_d",
                organization_id="org_d",
                actor_id="act_d",
                secret_hash=hashlib.sha256(TOKEN.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    app = create_app(session_factory=factory)
    return TestClient(app)


OTHER_TOKEN = "crr_durable_other_tenant"


@pytest.fixture
def two_tenant_client(client):
    """The base client plus a second tenant key added to the same database."""
    # reach the app's session factory through the running client
    factory = client.app.state.session_factory
    with factory.begin() as s:
        s.add(Organization(id="org_e", name="E", status="ACTIVE", created_at=NOW))
        s.add(
            Actor(
                id="act_e",
                organization_id="org_e",
                name="E",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        s.add(
            APIKey(
                id="key_e",
                organization_id="org_e",
                actor_id="act_e",
                secret_hash=hashlib.sha256(OTHER_TOKEN.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    return client


def _h():
    return {"Authorization": f"Bearer {TOKEN}"}


EVSI = {
    "prior": {"good": "0.5", "bad": "0.5"},
    "payoffs": {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}},
    "observations": ["z1"],
    "likelihood": {"z1": {"good": "0.8", "bad": "0.3"}},
}


def test_full_durable_lifecycle(client):
    # submit
    r = client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": "k1"},
        json={"id": "j1", "kind": "EVSI", "payload": EVSI},
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["status"] == "QUEUED"

    # idempotent replay
    r2 = client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": "k1"},
        json={"id": "j2", "kind": "EVSI", "payload": EVSI},
    )
    assert r2.json()["data"]["id"] == "j1"

    # claim
    r = client.post("/v1/cloud/durable/claim?worker_id=w1&kinds=EVSI", headers=_h())
    claimed = r.json()["data"]["claimed"]
    assert claimed["id"] == "j1" and claimed["fencing_token"] == 1

    # execute (actual dispatch under fencing)
    r = client.post("/v1/cloud/durable/jobs/j1/execute", headers=_h())
    assert r.status_code == 200, r.text
    assert r.json()["data"]["result"]["evsi"] == "4"

    # result persisted
    r = client.get("/v1/cloud/durable/jobs/j1", headers=_h())
    assert r.json()["data"]["status"] == "SUCCEEDED"
    assert r.json()["data"]["result"]["evsi"] == "4"


def test_cancel_queued(client):
    client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": "k2"},
        json={"id": "jc", "kind": "EVSI", "payload": EVSI},
    )
    r = client.post("/v1/cloud/durable/jobs/jc/cancel", headers=_h())
    assert r.json()["data"]["status"] == "CANCELLED"
    # cannot be claimed
    r = client.post("/v1/cloud/durable/claim?worker_id=w1&kinds=EVSI", headers=_h())
    assert r.json()["data"]["claimed"] is None


def test_requires_auth(client):
    r = client.post("/v1/cloud/durable/jobs", json={"id": "x", "kind": "EVSI"})
    assert r.status_code == 401


def test_unknown_kind_rejected(client):
    r = client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": "k3"},
        json={"id": "jx", "kind": "ARBITRARY_COMMAND", "payload": {}},
    )
    assert r.status_code == 422


def test_stale_completion_rejected(client):
    client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": "k4"},
        json={"id": "js", "kind": "EVSI", "payload": EVSI},
    )
    client.post("/v1/cloud/durable/claim?worker_id=w1&kinds=EVSI", headers=_h())
    r = client.post(
        "/v1/cloud/durable/jobs/js/complete",
        headers=_h(),
        json={"fencing_token": 99, "result": {"x": 1}},
    )
    assert r.status_code == 409


def test_cross_tenant_isolation(two_tenant_client):
    """A job of one tenant is invisible and uncontrollable from another tenant."""
    client = two_tenant_client
    other = {"Authorization": f"Bearer {OTHER_TOKEN}"}
    # org_d submits a job
    r = client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": "kx"},
        json={"id": "j_iso", "kind": "EVSI", "payload": EVSI},
    )
    assert r.status_code == 200, r.text
    # org_e cannot see it (list is tenant-scoped, get is 404)
    listing = client.get("/v1/cloud/durable/jobs", headers=other).json()["data"]
    assert all(j["id"] != "j_iso" for j in listing)
    assert client.get("/v1/cloud/durable/jobs/j_iso", headers=other).status_code == 404
    # org_e cannot cancel it
    assert client.post("/v1/cloud/durable/jobs/j_iso/cancel", headers=other).status_code == 404
    # org_e claim (its own tenant) finds nothing
    claimed = client.post("/v1/cloud/durable/claim?worker_id=we&kinds=EVSI", headers=other).json()[
        "data"
    ]["claimed"]
    assert claimed is None
