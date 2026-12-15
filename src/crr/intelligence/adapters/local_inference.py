"""FC01 — fully implemented local inference provider adapter.

Speaks a documented local-inference protocol to a separate worker process:
stdin/stdout JSON-lines. One JSON request per line:

    {"request_id", "model_id", "payload", "max_tokens", "timeout_seconds"}

One JSON response per line:

    {"request_id", "ok": true, "answers": {...}, "usage": {...}, "model_revision"}
    {"request_id", "ok": false, "error": {"kind": "...", "message": "..."}}

The adapter manages the subprocess lifecycle itself: spawn, health probe,
bounded queue, concurrency limit, deadline enforcement, cancellation (SIGTERM to
the worker; termination confirmed only when the process exits), crash detection
and restart with retry limits. The worker is a separate process so the model
runtime never holds unrestricted canonical DB access (it receives only the
sanitized payload).

A protocol-faithful fixture worker is provided for tests (no model weights
needed): `python -m crr.intelligence.adapters.fixture_worker`.
"""

from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any

from crr.intelligence.errors import IntelligenceError
from crr.intelligence.provider import AdvisoryRequest, RawProviderResponse


class LocalInferenceError(IntelligenceError):
    """Local runtime failure."""


class WorkerCrashedError(LocalInferenceError):
    """Worker process died; restart attempted up to max_restarts."""


@dataclass(frozen=True, slots=True)
class LocalInferenceConfig:
    provider_id: str
    model_id: str
    model_revision: str
    command: tuple[str, ...]  # worker command; must not be a shell string
    max_context_tokens: int = 128000
    timeout_seconds: float = 30.0
    max_concurrency: int = 2
    max_restarts: int = 2
    enabled: bool = False
    cwd: str | None = None
    env: dict[str, str] | None = None  # extra env for the worker (no secrets logged)

    def __post_init__(self) -> None:
        if not self.provider_id or not self.model_id or not self.command:
            raise LocalInferenceError("provider_id, model_id and command are required.")
        if len(self.command) == 1:
            raise LocalInferenceError("command must be argv, not a shell string.")
        if self.max_concurrency <= 0 or self.timeout_seconds <= 0:
            raise LocalInferenceError("limits must be positive.")
        if self.model_revision == "":
            object.__setattr__(self, "model_revision", "UNRESOLVED")


class LocalInferenceProvider:
    """Local worker-process provider implementing DecisionProvider semantics."""

    provider_id: str

    def __init__(self, config: LocalInferenceConfig) -> None:
        self.config = config
        self.provider_id = config.provider_id
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._sem = threading.BoundedSemaphore(config.max_concurrency)
        self._restarts = 0
        self._disabled_reason = (
            None if config.enabled else "local provider disabled (explicit enable required)"
        )

    @property
    def model_id(self) -> str:
        return self.config.model_id

    @property
    def model_revision(self) -> str:
        return self.config.model_revision

    def supports_task(self, task_id: str, task_version: int) -> bool:
        return True  # local runtime is task-agnostic; registry gate is upstream

    def health(self) -> dict[str, Any]:
        with self._lock:
            alive = self._proc is not None and self._proc.poll() is None
        return {
            "provider": self.provider_id,
            "healthy": alive and not self._disabled_reason,
            "model": self.config.model_id,
            "revision": self.config.model_revision,
            "restarts": self._restarts,
            **({"reason": self._disabled_reason} if self._disabled_reason else {}),
        }

    def _ensure_worker(self) -> subprocess.Popen:
        with self._lock:
            if self._proc is not None and self._proc.poll() is None:
                return self._proc
            if self._restarts >= self.config.max_restarts:
                raise WorkerCrashedError(
                    f"worker restart limit reached ({self.config.max_restarts})"
                )
            env = dict(os.environ)
            if self.config.env:
                env.update(self.config.env)
            self._proc = subprocess.Popen(
                list(self.config.command),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                cwd=self.config.cwd,
            )
            self._restarts += 1
            return self._proc

    def advise(self, request: AdvisoryRequest) -> RawProviderResponse:
        if self._disabled_reason:
            raise LocalInferenceError(self._disabled_reason)
        payload = request.model_payload()
        approx_tokens = len(json.dumps(payload)) // 4
        if approx_tokens > self.config.max_context_tokens:
            raise LocalInferenceError(f"payload ~{approx_tokens} tokens exceeds max_context_tokens")
        with self._sem:  # bounded concurrency
            proc = self._ensure_worker()
            line = json.dumps(
                {
                    "request_id": request.request_id,
                    "model_id": self.config.model_id,
                    "payload": payload,
                    "max_tokens": 4096,
                    "timeout_seconds": request.timeout_seconds,
                }
            )
            started = time.perf_counter()
            try:
                proc.stdin.write(line + "\n")
                proc.stdin.flush()
            except (BrokenPipeError, ValueError) as exc:
                self._restart_after_crash()
                raise WorkerCrashedError(f"worker stdin broken: {exc}") from exc
            # deadline-bounded read; on timeout we SIGTERM the worker and only
            # report termination as confirmed if the process actually exits
            deadline = started + min(request.timeout_seconds, self.config.timeout_seconds)
            q: queue.Queue = queue.Queue()

            def reader():
                try:
                    q.put(proc.stdout.readline())
                except Exception as exc:  # noqa: BLE001
                    q.put(exc)

            t = threading.Thread(target=reader, daemon=True)
            t.start()
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                self._terminate_worker()
                raise LocalInferenceError("deadline exceeded before read; worker terminated")
            try:
                item = q.get(timeout=remaining)
            except queue.Empty:
                terminated = self._terminate_worker()
                raise LocalInferenceError(
                    "worker deadline exceeded; "
                    + (
                        "worker SIGTERM confirmed (process exited)"
                        if terminated
                        else "worker termination UNCONFIRMED"
                    )
                ) from None
            if isinstance(item, Exception):
                self._restart_after_crash()
                raise WorkerCrashedError(f"worker read failed: {item}") from item
            if not item:
                self._restart_after_crash()
                raise WorkerCrashedError("worker closed stdout (crash)") from None
            latency_ms = (time.perf_counter() - started) * 1000
            doc = json.loads(item)
            if doc.get("request_id") != request.request_id:
                raise LocalInferenceError("worker response request_id mismatch")
            if not doc.get("ok"):
                err = doc.get("error") or {}
                raise LocalInferenceError(
                    f"worker error kind={err.get('kind', 'UNKNOWN')}: {err.get('message', '')}"
                )
            usage = doc.get("usage") or {}
            usage_record = {
                "prompt_tokens": usage.get("prompt_tokens", "UNKNOWN"),
                "completion_tokens": usage.get("completion_tokens", "UNKNOWN"),
                "total_tokens": usage.get("total_tokens", "UNKNOWN"),
            }
            return RawProviderResponse(
                provider_id=self.provider_id,
                model_id=self.config.model_id,
                model_revision=doc.get("model_revision", self.config.model_revision),
                answers=doc.get("answers", {}),
                diagnostics={
                    "usage": usage_record,
                    "worker_pid": proc.pid,
                    "restarts": self._restarts,
                    "termination_semantics": "SIGTERM; confirmed only on process exit",
                    "data_disclosure": "payload limited to AdvisoryRequest.model_payload()",
                },
                latency_ms=latency_ms,
            )

    def _terminate_worker(self) -> bool:
        with self._lock:
            proc = self._proc
        if proc is None or proc.poll() is not None:
            return True
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=5)
            return True
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
            return True

    def _restart_after_crash(self) -> None:
        with self._lock:
            if self._proc is not None:
                try:
                    self._proc.kill()
                except Exception:  # noqa: BLE001
                    pass
                self._proc = None

    def shutdown(self) -> None:
        self._terminate_worker()


if __name__ == "__main__":
    # fixture worker entry point: python -m crr.intelligence.adapters.local_inference
    # (protocol-faithful echo worker for tests; NOT a model)
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        try:
            req = json.loads(line)
            answers = {"echo": req.get("payload", {}), "note": "FIXTURE — not a model"}
            print(
                json.dumps(
                    {
                        "request_id": req.get("request_id"),
                        "ok": True,
                        "answers": answers,
                        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                        "model_revision": "fixture-1",
                    }
                ),
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001
            print(
                json.dumps(
                    {
                        "request_id": None,
                        "ok": False,
                        "error": {"kind": "PROTOCOL", "message": str(exc)},
                    }
                ),
                flush=True,
            )
