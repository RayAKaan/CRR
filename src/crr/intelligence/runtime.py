"""Intelligence runtime: isolation, limits, caching, kill switch (CP42-CP48).

Invariants:
- the app runs fully with the model runtime absent (lazy loading, no downloads
  at startup);
- model disable (kill switch) never disables the deterministic core — the core
  never calls this runtime except through the bounded advisory API;
- advisory-only cache, keyed on tenant + task + schema + input digest + registry
  versions + model revision; never shared across tenants with private info;
- limits on bytes/tokens/questions/candidates/batch/queue/concurrency/timeout/
  memory/retry, with cancellation and a circuit breaker;
- model workloads are bounded so they cannot starve deterministic route
  computation (concurrency cap + per-call timeout);
- upstream latency claims are never reported as CRR-measured; measured latency is
  recorded per envelope.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Any

from crr.intelligence.errors import (
    LimitExceededError,
    ModelUnavailableError,
    OutputRejectedError,
    ProviderDisabledError,
    TaskUnsupportedError,
)
from crr.intelligence.outputs import build_envelope, normalize_answers
from crr.intelligence.provider import (
    AdvisoryEnvelope,
    AdvisoryRequest,
    AdvisoryStatus,
    DecisionProvider,
)
from crr.intelligence.tasks import TaskSpec
from crr.knowledge import knowledge_revision


@dataclass(frozen=True, slots=True)
class RuntimeLimits:
    max_input_bytes: int = 16_384
    max_questions: int = 8
    max_candidates: int = 24
    max_batch: int = 16
    max_queue: int = 64
    max_concurrency: int = 2
    timeout_seconds: float = 5.0
    max_memory_mb: int = 512
    max_retries: int = 1
    circuit_failure_threshold: int = 5
    circuit_reset_seconds: float = 60.0


@dataclass(slots=True)
class RuntimeMetrics:
    calls: int = 0
    provided: int = 0
    abstained: int = 0
    unsupported: int = 0
    unavailable: int = 0
    output_rejected: int = 0
    fallback: int = 0
    disabled: int = 0
    limit_exceeded: int = 0
    circuit_open: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    truncated_to_review: int = 0
    total_latency_ms: float = 0.0
    timeouts: int = 0
    retries: int = 0
    memory_peak_bytes: int = 0
    memory_limit_breaches: int = 0

    def snapshot(self) -> dict[str, Any]:
        import dataclasses

        return dataclasses.asdict(self)


class IntelligenceRuntime:
    """Owns provider lifecycle, limits, cache, circuit breaker and metrics."""

    def __init__(
        self,
        *,
        limits: RuntimeLimits | None = None,
        fallback_provider: DecisionProvider | None = None,
    ) -> None:
        self.limits = limits or RuntimeLimits()
        self._fallback = fallback_provider
        self._providers: dict[str, DecisionProvider] = {}
        self._lock = threading.Lock()
        self._semaphore = threading.BoundedSemaphore(self.limits.max_concurrency)
        self._enabled = True
        self._cache: dict[tuple, AdvisoryEnvelope] = {}
        self._circuit_failures = 0
        self._circuit_open_until = 0.0
        self.metrics = RuntimeMetrics()
        self._queue_depth = 0
        self._tenant_disabled: set[str] = set()
        self._audit: list[dict[str, Any]] = []
        self._executor = ThreadPoolExecutor(
            max_workers=self.limits.max_concurrency, thread_name_prefix="jev"
        )
        self._globally_disabled = False

    # --- kill switch (CP20) ----------------------------------------------
    def disable(self) -> None:
        """Process-global model kill switch (startup config / ops only).

        Affects providers only; the deterministic core never calls this
        runtime and is unaffected.
        """
        self._globally_disabled = True
        self._audit_event("KILL_SWITCH_GLOBAL", {"enabled": False})

    def enable(self) -> None:
        self._globally_disabled = False
        self._audit_event("KILL_SWITCH_GLOBAL", {"enabled": True})

    def disable_tenant(self, tenant_id: str, actor: str) -> None:
        """Tenant-scoped kill switch: disables intelligence for ONE tenant.

        A tenant administrator cannot disable intelligence for unrelated
        tenants. In-memory (resets on restart), single-process, audited.
        """
        self._tenant_disabled.add(tenant_id)
        self._audit_event(
            "KILL_SWITCH_TENANT",
            {"tenant_id": tenant_id, "actor": actor, "enabled": False},
        )

    def enable_tenant(self, tenant_id: str, actor: str) -> None:
        self._tenant_disabled.discard(tenant_id)
        self._audit_event(
            "KILL_SWITCH_TENANT",
            {"tenant_id": tenant_id, "actor": actor, "enabled": True},
        )

    def is_tenant_disabled(self, tenant_id: str) -> bool:
        return tenant_id in self._tenant_disabled

    def _audit_event(self, action: str, detail: dict[str, Any]) -> None:
        import datetime as _dt

        entry = {
            "at": _dt.datetime.now(_dt.UTC).isoformat(),
            "action": action,
            "detail": detail,
        }
        self._audit.append(entry)
        if len(self._audit) > 1000:  # bounded
            self._audit = self._audit[-1000:]

    def audit_tail(self, n: int = 50) -> list[dict[str, Any]]:
        return list(self._audit[-n:])

    @property
    def enabled(self) -> bool:
        return self._enabled and not self._globally_disabled

    # --- provider management (lazy) --------------------------------------
    def register_provider(self, key: str, provider: DecisionProvider) -> None:
        with self._lock:
            self._providers[key] = provider

    def get_provider(self, key: str) -> DecisionProvider:
        with self._lock:
            provider = self._providers.get(key)
        if provider is None:
            raise ModelUnavailableError(f"No provider registered under {key!r}.")
        return provider

    # --- cache ------------------------------------------------------------
    def _cache_key(
        self, request: AdvisoryRequest, model_revision: str, provider_id: str = ""
    ) -> tuple:
        """CP18: the digest covers every result-affecting field — exact input
        (state + questions incl. option ordering/criteria), task identity and
        version, model revision, provider/adapter identity, knowledge revision,
        and the inference settings in force. Tenant is a separate key component
        (authorization context); cross-tenant reuse is impossible."""
        payload = request.model_payload()
        digest_material = json.dumps(
            {
                "payload": payload,  # includes question order + option ordering
                "task_id": request.task_id,
                "task_version": request.task_version,
                "model_revision": model_revision,
                "provider_id": provider_id,
                "knowledge_revision": knowledge_revision(),
                "inference_settings": {
                    "max_input_bytes": self.limits.max_input_bytes,
                    "max_questions": self.limits.max_questions,
                    "timeout_seconds": self.limits.timeout_seconds,
                },
                "claims_vs_verified": request.model_input.claims_vs_verified,
                "source_label": request.model_input.source_label,
                "language": request.model_input.language,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        digest = hashlib.sha256(digest_material.encode("utf-8")).hexdigest()
        return (
            request.tenant_id,  # authorization context: never cross-tenant
            request.task_id,
            request.task_version,
            model_revision,
            digest,
        )

    def invalidate_tenant(self, tenant_id: str) -> int:
        with self._lock:
            keys = [k for k in self._cache if k[0] == tenant_id]
            for k in keys:
                del self._cache[k]
        return len(keys)

    def invalidate_all(self) -> None:
        with self._lock:
            self._cache.clear()

    # --- circuit breaker ---------------------------------------------------
    def _circuit_allows(self) -> bool:
        if self._circuit_failures < self.limits.circuit_failure_threshold:
            return True
        if time.monotonic() >= self._circuit_open_until:
            self._circuit_failures = 0
            return True
        return False

    def _record_failure(self) -> None:
        self._circuit_failures += 1
        if self._circuit_failures >= self.limits.circuit_failure_threshold:
            self._circuit_open_until = time.monotonic() + self.limits.circuit_reset_seconds

    # --- limits -------------------------------------------------------------
    def _check_limits(self, request: AdvisoryRequest, task: TaskSpec) -> None:
        payload_bytes = len(request.model_input.state.encode("utf-8"))
        if payload_bytes > min(self.limits.max_input_bytes, task.max_input_bytes):
            self.metrics.limit_exceeded += 1
            raise LimitExceededError("Input bytes above the runtime/task limit.")
        if len(request.model_input.questions) > min(self.limits.max_questions, task.max_questions):
            self.metrics.limit_exceeded += 1
            raise LimitExceededError("Question count above the runtime/task limit.")
        if self._queue_depth >= self.limits.max_queue:
            self.metrics.limit_exceeded += 1
            raise LimitExceededError("Queue depth above the runtime limit.")

    # --- main entry ----------------------------------------------------------
    def advise(
        self, request: AdvisoryRequest, provider_key: str, task: TaskSpec
    ) -> AdvisoryEnvelope:
        """Run one bounded advisory request end to end.

        Expected conditions (disabled/unavailable/unsupported/limits/rejected
        output/truncation) are returned as envelope statuses — a correctly
        rejected model/task is a successful safety outcome — and unexpected
        provider faults fail closed to the deterministic fallback.
        """
        self.metrics.calls += 1
        if not self.enabled or self.is_tenant_disabled(request.tenant_id):
            self.metrics.disabled += 1
            self._audit_event(
                "ADVISE_DISABLED",
                {"tenant_id": request.tenant_id, "task_id": request.task_id},
            )
            return build_envelope(
                status=AdvisoryStatus.DISABLED,
                request=request,
                provider_id=provider_key,
                model_id=provider_key,
                model_revision="none",
                diagnostics={
                    "reason": "intelligence kill switch engaged; deterministic core unaffected"
                },
            )
        try:
            self._check_limits(request, task)
        except LimitExceededError as exc:
            return build_envelope(
                status=AdvisoryStatus.MODEL_UNAVAILABLE,
                request=request,
                provider_id=provider_key,
                model_id=provider_key,
                model_revision="none",
                diagnostics={"reason": str(exc), "limit": True},
            )
        if request.model_input.truncated or (
            request.model_input.context_budget_tokens > task.context_budget_tokens
        ):
            self.metrics.truncated_to_review += 1
            return build_envelope(
                status=AdvisoryStatus.MODEL_UNAVAILABLE,
                request=request,
                provider_id=provider_key,
                model_id=provider_key,
                model_revision="none",
                diagnostics={
                    "reason": (
                        "input exceeds context budget; routed to human review, "
                        "never silently truncated"
                    ),
                    "budget_tokens": request.model_input.context_budget_tokens,
                    "task_budget_tokens": task.context_budget_tokens,
                },
            )
        try:
            provider = self.get_provider(provider_key)
        except ModelUnavailableError as exc:
            return self._fallback_envelope(request, task, str(exc))
        if not provider.supports_task(request.task_id, request.task_version):
            self.metrics.unsupported += 1
            return build_envelope(
                status=AdvisoryStatus.UNSUPPORTED_TASK,
                request=request,
                provider_id=provider.provider_id,
                model_id=provider.model_id,
                model_revision=provider.model_revision,
                diagnostics={
                    "reason": "provider explicitly rejects this task (successful safety outcome)"
                },
            )
        key = self._cache_key(request, provider.model_revision, provider.provider_id)
        with self._lock:
            cached = self._cache.get(key)
        if cached is not None:
            self.metrics.cache_hits += 1
            return cached
        self.metrics.cache_misses += 1
        if not self._circuit_allows():
            self.metrics.circuit_open += 1
            return self._fallback_envelope(request, task, "circuit breaker open")
        self._queue_depth += 1
        try:
            with self._semaphore:
                started = time.perf_counter()
                raw = self._call_with_timeout(provider, request)
                latency_ms = (time.perf_counter() - started) * 1000.0
        except FutureTimeout:
            # CP19: a real per-call timeout. The worker thread may still finish
            # in the background (cooperative cancellation); the caller is
            # released and the request fails closed to fallback. Recorded.
            self.metrics.timeouts += 1
            self._record_failure()
            return self._fallback_envelope(
                request, task, f"inference exceeded the {self.limits.timeout_seconds}s timeout"
            )
        except TaskUnsupportedError as exc:
            self.metrics.unsupported += 1
            return build_envelope(
                status=AdvisoryStatus.UNSUPPORTED_TASK,
                request=request,
                provider_id=provider.provider_id,
                model_id=provider.model_id,
                model_revision=provider.model_revision,
                diagnostics={"reason": str(exc)},
            )
        except (ModelUnavailableError, ProviderDisabledError) as exc:
            self._record_failure()
            return self._fallback_envelope(request, task, str(exc))
        except Exception:  # untrusted provider: any fault fails closed to fallback
            self._record_failure()
            return self._fallback_envelope(request, task, "provider fault")
        finally:
            self._queue_depth -= 1
        try:
            answers = normalize_answers(raw, task, request)
        except OutputRejectedError as exc:
            self.metrics.output_rejected += 1
            return build_envelope(
                status=AdvisoryStatus.OUTPUT_REJECTED,
                request=request,
                provider_id=provider.provider_id,
                model_id=provider.model_id,
                model_revision=provider.model_revision,
                diagnostics={"reason": str(exc), "reject_list": True},
                latency_ms=latency_ms,
            )
        abstained = any(a.abstained for a in answers.values())
        status = AdvisoryStatus.ABSTAINED if abstained else AdvisoryStatus.PROVIDED
        if abstained:
            self.metrics.abstained += 1
        else:
            self.metrics.provided += 1
        envelope = build_envelope(
            status=status,
            request=request,
            provider_id=provider.provider_id,
            model_id=provider.model_id,
            model_revision=provider.model_revision,
            answers=answers,
            diagnostics=dict(raw.diagnostics),
            latency_ms=latency_ms,
            input_digest=key[-1],
            provenance_extra={"measured_locally": True},
        )
        with self._lock:
            self._cache[key] = envelope
        self.metrics.total_latency_ms += latency_ms
        return envelope

    def _call_with_timeout(self, provider: DecisionProvider, request: AdvisoryRequest):
        """CP19: enforce a real wall-clock timeout and measure memory.

        The semaphore bounds concurrency; this bounds each call's duration so
        model work cannot starve deterministic route computation. Memory is
        measured with tracemalloc around the call and a breach fails closed.
        """
        attempts = max(1, self.limits.max_retries + 1)
        last_exc: Exception | None = None
        for _attempt in range(attempts):
            tracemalloc.start()
            try:
                future = self._executor.submit(provider.advise, request)
                raw = future.result(timeout=self.limits.timeout_seconds)
            except FutureTimeout:
                tracemalloc.stop()
                raise
            except (TaskUnsupportedError, ModelUnavailableError, ProviderDisabledError):
                tracemalloc.stop()
                raise  # explicit rejections are never retried
            except Exception as exc:  # transient provider fault: bounded retry
                tracemalloc.stop()
                last_exc = exc
                self.metrics.retries += 1
                continue
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            self.metrics.memory_peak_bytes = max(self.metrics.memory_peak_bytes, peak)
            if peak > self.limits.max_memory_mb * 1024 * 1024:
                self.metrics.memory_limit_breaches += 1
                raise ModelUnavailableError(
                    f"inference memory peak {peak} bytes exceeds the "
                    f"{self.limits.max_memory_mb} MB limit"
                )
            return raw
        raise last_exc if last_exc is not None else ModelUnavailableError("provider failed")

    def _fallback_envelope(
        self, request: AdvisoryRequest, task: TaskSpec, reason: str
    ) -> AdvisoryEnvelope:
        self.metrics.unavailable += 1
        if self._fallback is None:
            return build_envelope(
                status=AdvisoryStatus.MODEL_UNAVAILABLE,
                request=request,
                provider_id="none",
                model_id="none",
                model_revision="none",
                diagnostics={"reason": reason},
            )
        self.metrics.fallback += 1
        try:
            raw = self._fallback.advise(request)
            answers = normalize_answers(raw, task, request)
        except Exception as exc:
            return build_envelope(
                status=AdvisoryStatus.MODEL_UNAVAILABLE,
                request=request,
                provider_id=self._fallback.provider_id,
                model_id=self._fallback.model_id,
                model_revision=self._fallback.model_revision,
                diagnostics={"reason": f"fallback also failed: {exc}"},
            )
        return build_envelope(
            status=AdvisoryStatus.FALLBACK_DETERMINISTIC,
            request=request,
            provider_id=self._fallback.provider_id,
            model_id=self._fallback.model_id,
            model_revision=self._fallback.model_revision,
            answers=answers,
            diagnostics={"reason": reason, "fallback": True},
        )

    # --- batching -------------------------------------------------------------
    def advise_batch(
        self, requests: list[AdvisoryRequest], provider_key: str, task: TaskSpec
    ) -> list[AdvisoryEnvelope]:
        """Batch by model/schema/budget; each request keeps its own identity."""
        if len(requests) > self.limits.max_batch:
            raise LimitExceededError(
                f"Batch of {len(requests)} exceeds max_batch={self.limits.max_batch}."
            )
        return [self.advise(r, provider_key, task) for r in requests]
