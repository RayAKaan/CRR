"""P20-02 - API-key creation cannot escalate beyond the caller's scopes."""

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
DEV_TOKEN = "crr_dev_keyswrite"
ADMIN_TOKEN = "crr_admin_token"


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as s:
        s.add(Organization(id="org_k", name="K", status="ACTIVE", created_at=NOW))
        s.add(
            Actor(
                id="act_dev",
                organization_id="org_k",
                name="Dev",
                role="DEVELOPER",
                active=True,
                created_at=NOW,
            )
        )
        s.add(
            APIKey(
                id="key_dev",
                organization_id="org_k",
                actor_id="act_dev",
                secret_hash=hashlib.sha256(DEV_TOKEN.encode()).hexdigest(),
                scopes=["keys:write"],
                revoked=False,
                created_at=NOW,
            )
        )
        s.add(
            APIKey(
                id="key_admin",
                organization_id="org_k",
                actor_id="act_dev",
                secret_hash=hashlib.sha256(ADMIN_TOKEN.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(session_factory=factory))


def _h(token):
    return {"Authorization": f"Bearer {token}"}


def test_developer_cannot_grant_privileged_scopes(client):
    r = client.post(
        "/v1/api-keys",
        headers=_h(DEV_TOKEN),
        json={"actor_id": "act_dev", "scopes": ["cloud:work"]},
    )
    assert r.status_code == 403, r.text
    assert r.json()["error"]["code"] == "SCOPE_ESCALATION"


def test_developer_can_grant_own_subset(client):
    r = client.post(
        "/v1/api-keys",
        headers=_h(DEV_TOKEN),
        json={"actor_id": "act_dev", "scopes": ["keys:write"]},
    )
    assert r.status_code == 201, r.text


def test_admin_can_grant_privileged_scopes(client):
    r = client.post(
        "/v1/api-keys",
        headers=_h(ADMIN_TOKEN),
        json={"actor_id": "act_dev", "scopes": ["cloud:work", "admin:*"]},
    )
    assert r.status_code == 201, r.text
