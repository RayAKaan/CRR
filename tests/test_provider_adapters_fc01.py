"""FC01 — real provider adapter contract tests.

The HTTP generative and embedding adapters are exercised against a controlled
local fixture HTTP server (protocol-faithful, loopback, explicitly configured).
The local-inference adapter is exercised against the protocol-faithful fixture
worker subprocess — no model weights involved, and the fixture is labeled as
such. These test the ADAPTER production path, not model quality.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from crr.intelligence.adapters.embedding import EmbeddingConfig, EmbeddingProvider
from crr.intelligence.adapters.http_generative import (
    HTTPGenerativeConfig,
    HTTPGenerativeProvider,
    ProviderConfigError,
    ProviderProtocolError,
    ProviderUnavailableError,
)
from crr.intelligence.adapters.local_inference import (
    LocalInferenceConfig,
    LocalInferenceProvider,
)
from crr.intelligence.provider import AdvisoryRequest, ModelInput


def _request(rid: str = "req-1") -> AdvisoryRequest:
    return AdvisoryRequest(
        request_id=rid,
        task_id="discovery-focus",
        task_version=1,
        model_input=ModelInput(
            state="synthetic state",
            original_text="synthetic state",
            questions={"q1": {"type": "choice"}},
        ),
        tenant_id="tenant-local-only",
    )


class _FixtureHandler(BaseHTTPRequestHandler):
    """Protocol-faithful fixture server. Records what it received."""

    received: list[dict] = []

    def log_message(self, *a):  # silence
        pass

    def _body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

    def do_POST(self):
        body = json.loads(self._body())
        _FixtureHandler.received.append(
            {"path": self.path, "body": body, "auth": self.headers.get("Authorization")}
        )
        if self.path == "/v1/chat/completions":
            if self.headers.get("Authorization") != "Bearer test-key":
                self.send_response(401)
                self.end_headers()
                return
            resp = {
                "model": body["model"],
                "choices": [{"message": {"content": json.dumps({"answer": "ok", "q1": "A"})}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18},
            }
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode())
        elif self.path == "/v1/embeddings":
            n = len(body["input"])
            resp = {
                "data": [{"embedding": [0.1] * 8} for _ in range(n)],
                "usage": {"total_tokens": n * 3},
            }
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode())
        elif self.path == "/v1/slow":
            time.sleep(5)
            self.send_response(200)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()


@pytest.fixture(scope="module")
def fixture_server():
    srv = HTTPServer(("127.0.0.1", 0), _FixtureHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def _cfg(base: str, **kw) -> HTTPGenerativeConfig:
    kw.setdefault("enabled", True)
    return HTTPGenerativeConfig(
        provider_id="ext-gen-test",
        model_id="fixture-model",
        model_revision="rev-1",
        base_url=base,
        api_key_env="CRR_TEST_GEN_KEY",
        allow_insecure_loopback=True,
        **kw,
    )


def test_config_validation_fails_closed():
    with pytest.raises(ProviderConfigError):
        HTTPGenerativeConfig(
            provider_id="x",
            model_id="m",
            model_revision="r",
            base_url="http://evil.example.com",
            api_key_env="K",
        )
    with pytest.raises(ProviderConfigError):
        HTTPGenerativeConfig(
            provider_id="x",
            model_id="m",
            model_revision="r",
            base_url="https://ok.example.com",
            api_key_env="lower",
        )
    c = _cfg("http://127.0.0.1:1")
    assert c.model_revision == "rev-1"


def test_disabled_provider_never_calls(fixture_server):
    p = HTTPGenerativeProvider(_cfg(fixture_server, enabled=False))
    assert p.health()["healthy"] is False
    with pytest.raises(ProviderUnavailableError):
        p.advise(_request())
    assert _FixtureHandler.received == []  # no request was made


def test_missing_credential_blocked(fixture_server, monkeypatch):
    monkeypatch.delenv("CRR_TEST_GEN_KEY", raising=False)
    p = HTTPGenerativeProvider(_cfg(fixture_server))
    with pytest.raises(ProviderUnavailableError, match="BLOCKED_PROVIDER_ACCESS"):
        p.advise(_request())


def test_full_protocol_roundtrip(fixture_server, monkeypatch):
    monkeypatch.setenv("CRR_TEST_GEN_KEY", "test-key")
    _FixtureHandler.received.clear()
    p = HTTPGenerativeProvider(_cfg(fixture_server))
    resp = p.advise(_request())
    assert resp.answers == {"answer": "ok", "q1": "A"}
    assert resp.model_revision == "rev-1"
    assert resp.diagnostics["usage"]["total_tokens"] == 18
    assert "remote termination" in resp.diagnostics["timeout_semantics"]
    # data minimization: tenant id must NOT be in the payload sent
    sent = _FixtureHandler.received[-1]["body"]
    blob = json.dumps(sent)
    assert "tenant-local-only" not in blob
    assert sent["response_format"] == {"type": "json_object"}
    assert sent["temperature"] == 0


def test_auth_rejection_classified(fixture_server, monkeypatch):
    monkeypatch.setenv("CRR_TEST_GEN_KEY", "wrong")
    p = HTTPGenerativeProvider(_cfg(fixture_server))
    with pytest.raises(ProviderUnavailableError, match="BLOCKED_PROVIDER_ACCESS"):
        p.advise(_request())


def test_protocol_violation_detected(fixture_server, monkeypatch):
    monkeypatch.setenv("CRR_TEST_GEN_KEY", "test-key")

    class BadHandler(_FixtureHandler):
        def do_POST(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"unexpected": True}).encode())

    srv = HTTPServer(("127.0.0.1", 0), BadHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    p = HTTPGenerativeProvider(_cfg(f"http://127.0.0.1:{srv.server_port}"))
    with pytest.raises(ProviderProtocolError):
        p.advise(_request())
    srv.shutdown()


def test_context_limit_enforced(fixture_server, monkeypatch):
    monkeypatch.setenv("CRR_TEST_GEN_KEY", "test-key")
    p = HTTPGenerativeProvider(_cfg(fixture_server, max_context_tokens=2))
    with pytest.raises(ProviderConfigError, match="exceeds max_context_tokens"):
        p.advise(_request())


def test_embedding_adapter(fixture_server, monkeypatch):
    monkeypatch.setenv("CRR_TEST_EMBED_KEY", "test-key")
    cfg = EmbeddingConfig(
        provider_id="emb-test",
        model_id="emb-model",
        model_revision="r1",
        base_url=fixture_server,
        api_key_env="CRR_TEST_EMBED_KEY",
        dimensions=8,
        allow_insecure_loopback=True,
        enabled=True,
    )
    prov = EmbeddingProvider(cfg)
    out = prov.embed(["alpha", "beta"])
    assert len(out["vectors"]) == 2 and len(out["vectors"][0]) == 8
    assert out["usage"]["total_tokens"] == 6
    assert prov.health()["healthy"] is True
    from crr.intelligence.adapters.embedding import EmbeddingProviderError

    with pytest.raises(EmbeddingProviderError):
        prov.embed([])  # empty rejected
    dis = EmbeddingProvider(
        EmbeddingConfig(
            provider_id="e",
            model_id="m",
            model_revision="r",
            base_url=fixture_server,
            api_key_env="CRR_TEST_EMBED_KEY",
            dimensions=8,
            allow_insecure_loopback=True,
            enabled=False,
        )
    )
    with pytest.raises(EmbeddingProviderError, match="disabled"):
        dis.embed(["x"])


def _local_cfg() -> LocalInferenceConfig:
    return LocalInferenceConfig(
        provider_id="local-test",
        model_id="fixture-worker",
        model_revision="fixture-1",
        command=(sys.executable, "-m", "crr.intelligence.adapters.local_inference"),
        enabled=True,
        timeout_seconds=10,
        max_concurrency=2,
    )


def test_local_worker_roundtrip_and_minimization():
    p = LocalInferenceProvider(_local_cfg())
    try:
        resp = p.advise(_request("req-local-1"))
        assert resp.answers["note"] == "FIXTURE — not a model"
        assert resp.diagnostics["usage"]["total_tokens"] == 15
        assert resp.diagnostics["worker_pid"] > 0
        assert "tenant-local-only" not in json.dumps(resp.answers["echo"])
        h = p.health()
        assert h["healthy"] and h["restarts"] >= 1
    finally:
        p.shutdown()


def test_local_worker_crash_detected_and_restarted():
    cfg = _local_cfg()
    p = LocalInferenceProvider(cfg)
    try:
        p.advise(_request("r1"))
        # kill the worker behind its back -> crash detection + restart
        with p._lock:
            p._proc.kill()
            p._proc.wait()
        resp = p.advise(_request("r2"))  # should restart and succeed
        assert resp.answers["note"].startswith("FIXTURE")
        assert p.health()["restarts"] >= 2
    finally:
        p.shutdown()


def test_local_worker_timeout_terminates_worker():
    # a worker that never answers: use a python -c that sleeps
    cfg = LocalInferenceConfig(
        provider_id="slow",
        model_id="m",
        model_revision="r",
        command=(sys.executable, "-c", "import time,sys\nsys.stdin.readline()\ntime.sleep(30)\n"),
        enabled=True,
        timeout_seconds=1.0,
    )
    p = LocalInferenceProvider(cfg)
    try:
        from crr.intelligence.adapters.local_inference import LocalInferenceError

        with pytest.raises(LocalInferenceError, match="deadline|terminated|SIGTERM"):
            p.advise(
                AdvisoryRequest(
                    request_id="slow-1",
                    task_id="t",
                    task_version=1,
                    model_input=ModelInput(state="s", original_text="s", questions={}),
                    tenant_id="t",
                    timeout_seconds=1.0,
                )
            )
        with p._lock:
            proc = p._proc
        assert proc is None or proc.poll() is not None  # worker was terminated
    finally:
        p.shutdown()
