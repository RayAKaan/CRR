"""MD008-F security hardening tests: credential lifecycle, request limits, safe errors,
process-local rate limiting."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization

NOW = datetime.now(UTC).replace(microsecond=0)


def make_client(org_id: str = "org_a", token: str = "sec-secret", scopes=None):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"act_{org_id}",
                organization_id=org_id,
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"key_{org_id}",
                organization_id=org_id,
                actor_id=f"act_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=scopes or ["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory)), token, factory


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_key_lifecycle_create_list_revoke_rotate():
    client, token, factory = make_client()
    created = client.post(
        "/v1/api-keys",
        headers=auth(token),
        json={"actor_id": "act_org_a", "scopes": ["organizations:read"], "expires_in_days": 30},
    )
    assert created.status_code == 201, created.text
    data = created.json()["data"]
    secret = data["secret"]
    assert secret.startswith("crr_")
    assert data["expires_at"] is not None
    assert "secret_hash" not in json.dumps(created.json())

    listed = client.get("/v1/api-keys", headers=auth(token))
    assert listed.status_code == 200
    body = listed.text
    assert secret not in body  # raw secret never listed
    assert "secret_hash" not in body  # hash never listed

    # New key authenticates.
    assert client.get("/v1/organizations", headers=auth(secret)).status_code == 200

    revoked = client.post(f"/v1/api-keys/{data['id']}/revoke", headers=auth(token))
    assert revoked.status_code == 200
    assert client.get("/v1/organizations", headers=auth(secret)).status_code == 401

    rotated = client.post(
        "/v1/api-keys/key_org_a/rotate",
        headers=auth(token),
        json={"expires_in_days": 7},
    )
    assert rotated.status_code == 200, rotated.text
    new_secret = rotated.json()["data"]["secret"]
    assert rotated.json()["data"]["rotated_from"] == "key_org_a"
    assert client.get("/v1/organizations", headers=auth(token)).status_code == 401  # old revoked
    assert client.get("/v1/organizations", headers=auth(new_secret)).status_code == 200


def test_expired_key_fails_closed_everywhere():
    client, token, factory = make_client()
    expired = "expired-secret"
    with factory.begin() as session:
        session.add(
            APIKey(
                id="key_expired",
                organization_id="org_a",
                actor_id="act_org_a",
                secret_hash=sha256(expired.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
                expires_at=NOW - timedelta(minutes=1),
            )
        )
    response = client.get("/v1/organizations", headers=auth(expired))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "KEY_EXPIRED"
    # Workspace login also rejects expired keys.
    ws_login = client.post("/workspace/login", data={"api_key": expired})
    assert ws_login.status_code in (401, 403)


def test_key_endpoints_are_tenant_scoped():
    client_a, token_a, _ = make_client("org_a", token="tok-a")
    client_b, token_b, _ = make_client("org_b", token="tok-b")
    listed_b = client_b.get("/v1/api-keys", headers=auth(token_b)).json()["data"]
    assert all(item["organization_id"] == "org_b" for item in listed_b)
    assert client_b.post("/v1/api-keys/key_org_a/revoke", headers=auth(token_b)).status_code == 404
    created = client_a.post(
        "/v1/api-keys", headers=auth(token_a), json={"actor_id": "act_org_b", "scopes": ["x"]}
    )
    assert created.status_code == 404  # actor of another tenant


def test_body_size_limit_returns_safe_413(monkeypatch):
    monkeypatch.setenv("CRR_MAX_BODY_BYTES", "64")
    client, token, _ = make_client()
    big = client.post(
        "/v1/demands",
        headers={**auth(token), "Content-Length": "1000"},
        content=b"x" * 1000,
    )
    assert big.status_code == 413
    error = big.json()["error"]
    assert error["code"] == "PAYLOAD_TOO_LARGE"
    assert error["retryable"] is False
    assert "Traceback" not in big.text


def test_process_local_rate_limit_returns_429(monkeypatch):
    monkeypatch.setenv("CRR_RATE_LIMIT_PER_MINUTE", "3")
    client, token, _ = make_client()
    codes = [client.get("/v1/organizations", headers=auth(token)).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200]
    assert codes[3] == 429
    error = client.get("/v1/organizations", headers=auth(token)).json()["error"]
    assert error["code"] == "RATE_LIMITED"
    assert error["retryable"] is True


def test_login_rate_limit_is_stricter(monkeypatch):
    monkeypatch.setenv("CRR_LOGIN_RATE_LIMIT_PER_MINUTE", "2")
    client, token, _ = make_client()
    codes = [client.post("/workspace/login", data={"api_key": token}).status_code for _ in range(4)]
    assert codes[:2] == [200, 200]
    assert codes[2] == 429


def test_catch_all_handler_is_registered_and_safe():
    client, token, _ = make_client()
    app = client.app
    assert Exception in app.exception_handlers
    # The handler itself must not leak internals: invoke it directly.
    import asyncio

    class FakeState:
        request_id = "req_test"

    class FakeRequest:
        state = FakeState()
        url = type("U", (), {"path": "/v1/x"})()

    handler = app.exception_handlers[Exception]
    response = asyncio.run(handler(FakeRequest(), RuntimeError("secret internal detail")))
    payload = json.loads(response.body)
    assert response.status_code == 500
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in response.body.decode()
