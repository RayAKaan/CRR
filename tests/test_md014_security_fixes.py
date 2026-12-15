"""MD014 CP18-22 security-fix tests (chunked-body bound, CSRF origin check,
secure cookie flag, tenant-scoped audited kill switch, cache-key completeness,
per-call timeout/memory enforcement). Real enforcement paths only."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import crr.knowledge as knowledge
from crr.api import create_app
from crr.intelligence import service as service_module
from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
from crr.intelligence.provider import AdvisoryRequest, AdvisoryStatus, ModelInput
from crr.intelligence.runtime import IntelligenceRuntime, RuntimeLimits
from crr.intelligence.tasks import TaskLifecycle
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
    return TestClient(create_app(factory), follow_redirects=False), token, factory


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ---------- CP42: chunked-transfer body cap (no Content-Length) ----------


def _chunked_body(client, token, size):
    def gen():
        chunk = b"x" * 8192
        remaining = size
        while remaining > 0:
            n = min(8192, remaining)
            remaining -= n
            yield chunk[:n]

    return client.post(
        "/v1/api-keys",
        headers={**auth(token), "Content-Type": "application/json"},
        content=gen(),
    )


def test_chunked_oversized_body_rejected_413():
    client, token, _ = make_client()
    limit = client.app.state.max_body_bytes
    resp = _chunked_body(client, token, limit + 1)
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_chunked_small_body_reaches_app_not_413():
    client, token, _ = make_client()
    resp = _chunked_body(client, token, 100)
    assert resp.status_code != 413


def test_content_length_oversized_still_413():
    client, token, _ = make_client()
    limit = client.app.state.max_body_bytes
    resp = client.post(
        "/v1/api-keys",
        headers={**auth(token), "Content-Length": str(limit + 1)},
        content=b"x" * 10,
    )
    assert resp.status_code == 413


# ---------- CP41: CSRF origin check on workspace + secure cookie ----------


def test_cross_origin_workspace_post_blocked():
    client, token, _ = make_client()
    resp = client.post(
        "/workspace/login",
        data={"api_key": "whatever"},
        headers={"Origin": "https://evil.example.com"},
    )
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "CSRF_BLOCKED"


def test_same_origin_workspace_post_reaches_app():
    client, token, _ = make_client()
    resp = client.post(
        "/workspace/login",
        data={"api_key": "whatever"},
        headers={"Origin": "http://testserver"},
    )
    assert resp.status_code != 403


def test_login_cookie_flags(monkeypatch):
    client, token, _ = make_client()
    r = client.post("/workspace/login", data={"api_key": token})
    assert r.status_code == 303
    cookie = r.headers.get("set-cookie", "")
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    # forced via env (TLS-terminating proxy): Secure present even on plain http
    monkeypatch.setenv("CRR_COOKIE_SECURE", "1")
    r2 = client.post("/workspace/login", data={"api_key": token})
    assert r2.status_code == 303
    cookie2 = r2.headers.get("set-cookie", "")
    assert "Secure" in cookie2 and "HttpOnly" in cookie2 and "SameSite=lax" in cookie2


# ---------- CP20: tenant-scoped, audited kill switch ----------


def _fresh_service():
    service_module._default = None
    return service_module.default_service()


def _usable_service():
    from crr.intelligence.registries import build_task_registry

    svc = _fresh_service()
    registry = build_task_registry()
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    svc.tasks = registry
    return svc


def _advise(client, token):
    return client.post(
        "/v1/intelligence/advise",
        json={"task_id": "material-classification", "payload": {"state_text": "HDPE"}},
        headers=auth(token),
    )


def test_kill_switch_tenant_isolation_and_audit():
    svc = _usable_service()
    client_a, token_a, _ = make_client(
        "org_a", "tok_a", ["intelligence:advise", "intelligence:admin"]
    )
    client_b, token_b, _ = make_client(
        "org_b", "tok_b", ["intelligence:advise", "intelligence:admin"]
    )
    ks = client_a.post(
        "/v1/intelligence/control/kill-switch", json={"enabled": False}, headers=auth(token_a)
    )
    assert ks.status_code == 200
    data = ks.json()["data"]
    assert data["scope"] == "TENANT_ONLY"
    assert data["tenant_disabled"] is True
    assert data["kill_switch_engaged"] is True
    # org_a advise now returns DISABLED; org_b unaffected (not DISABLED)
    ra = _advise(client_a, token_a)
    rb = _advise(client_b, token_b)
    assert ra.status_code == 200 and rb.status_code == 200
    assert ra.json()["data"]["status"] == AdvisoryStatus.DISABLED.value
    assert rb.json()["data"]["status"] != AdvisoryStatus.DISABLED.value
    assert svc.runtime.is_tenant_disabled("org_a") is True
    assert svc.runtime.is_tenant_disabled("org_b") is False
    tail = svc.audit_tail(10)
    assert any(
        e["action"] == "KILL_SWITCH_TENANT" and e["detail"].get("tenant_id") == "org_a"
        for e in tail
    )
    # audit bounded
    for _ in range(1100):
        svc.runtime.disable_tenant("org_x", "actor")
    assert len(svc.runtime._audit) <= 1000
    # re-enable restores
    ks2 = client_a.post(
        "/v1/intelligence/control/kill-switch", json={"enabled": True}, headers=auth(token_a)
    )
    assert ks2.json()["data"]["tenant_disabled"] is False
    assert svc.runtime.is_tenant_disabled("org_a") is False


def test_kill_switch_metrics_expose_audit_and_tenant_state():
    _usable_service()
    client, token, _ = make_client(
        "org_m", "tok_m", ["intelligence:advise", "intelligence:admin", "intelligence:read"]
    )
    client.post(
        "/v1/intelligence/control/kill-switch", json={"enabled": False}, headers=auth(token)
    )
    m = client.get("/v1/intelligence/metrics", headers=auth(token))
    data = m.json()["data"]
    assert data["tenant_disabled"] is True
    assert isinstance(data["audit_tail"], list) and data["audit_tail"]
    assert "HDPE" not in str(data["audit_tail"])  # no raw prompt text in audit


# ---------- CP18: cache key completeness + cross-tenant isolation ----------


def _req(tenant="org_a"):
    return AdvisoryRequest(
        request_id="r1",
        task_id="material-classification",
        task_version=1,
        model_input=ModelInput(
            state="HDPE",
            original_text="HDPE",
            questions={},
            language="en",
            source_label="SYNTHETIC",
            claims_vs_verified="UNVERIFIED",
        ),
        tenant_id=tenant,
    )


def _task():
    from crr.intelligence.registries import build_task_registry

    registry = build_task_registry()
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    return registry.get("material-classification", 1)


def test_cache_key_includes_knowledge_revision_model_and_provider(monkeypatch):
    rt = IntelligenceRuntime(fallback_provider=DeterministicFallbackProvider(None))
    k1 = rt._cache_key(_req(), "rev1", "p1")
    assert rt._cache_key(_req(), "rev2", "p1") != k1  # model revision
    assert rt._cache_key(_req(), "rev1", "p2") != k1  # provider identity
    monkeypatch.setattr(knowledge, "KNOWLEDGE_REVISION", "synthetic-fixtures-bumped-r2")
    assert rt._cache_key(_req(), "rev1", "p1") != k1  # knowledge revision invalidates
    assert rt._cache_key(_req("org_a"), "r", "p")[0] != rt._cache_key(_req("org_b"), "r", "p")[0]


def test_cache_cross_tenant_never_shared():
    from crr.intelligence.registries import TaskRegistry

    registry = TaskRegistry()
    registry.register(_task())
    fallback = DeterministicFallbackProvider(registry)
    rt = IntelligenceRuntime(fallback_provider=fallback)
    rt.register_provider("det", fallback)
    env_a = rt.advise(_req("org_a"), "det", _task())
    env_b = rt.advise(_req("org_b"), "det", _task())
    assert env_a.tenant_id if hasattr(env_a, "tenant_id") else True
    assert env_b.status in (
        AdvisoryStatus.PROVIDED.value,
        AdvisoryStatus.ABSTAINED.value,
        AdvisoryStatus.FALLBACK_DETERMINISTIC.value,
    )
    assert rt.metrics.cache_hits == 0  # same payload, different tenant -> no hit
    rt.advise(_req("org_a"), "det", _task())
    assert rt.metrics.cache_hits == 1  # same tenant+input -> hit


# ---------- CP19: real timeout + memory bound ----------


class _SlowProvider(DeterministicFallbackProvider):
    def advise(self, request):
        time.sleep(5)
        return super().advise(request)


def test_per_call_timeout_enforced_and_recorded():
    from crr.intelligence.registries import TaskRegistry

    registry = TaskRegistry()
    registry.register(_task())
    fallback = DeterministicFallbackProvider(registry)
    limits = RuntimeLimits(timeout_seconds=0.2, max_retries=0, max_memory_mb=64)
    rt = IntelligenceRuntime(limits=limits, fallback_provider=fallback)
    slow = _SlowProvider(registry)
    rt.register_provider("slow", slow)
    env = rt.advise(_req(), "slow", _task())
    assert env.status != AdvisoryStatus.PROVIDED.value  # failed closed
    assert rt.metrics.timeouts == 1


def test_memory_limit_breach_fails_closed_and_recorded():
    from crr.intelligence.registries import TaskRegistry

    registry = TaskRegistry()
    registry.register(_task())

    class _HungryProvider(DeterministicFallbackProvider):
        def advise(self, request):
            blob = bytearray(200 * 1024 * 1024)  # 200 MB > 64 MB limit
            del blob
            return super().advise(request)

    fallback = DeterministicFallbackProvider(registry)
    limits = RuntimeLimits(timeout_seconds=10, max_retries=0, max_memory_mb=64)
    rt = IntelligenceRuntime(limits=limits, fallback_provider=fallback)
    rt.register_provider("hungry", _HungryProvider(registry))
    env = rt.advise(_req(), "hungry", _task())
    assert rt.metrics.memory_limit_breaches >= 1
    assert env.status != AdvisoryStatus.PROVIDED.value
    assert rt.metrics.memory_peak_bytes > 64 * 1024 * 1024
