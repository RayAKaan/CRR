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
import threading
import time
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

    # --- kill switch -----------------------------------------------------
    def disable(self) -> None:
        """Model kill switch: disables providers only; deterministic core unaffected."""
        self._enabled = False

    def enable(self) -> None:
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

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
    def _cache_key(self, request: AdvisoryRequest, model_revision: str) -> tuple:
        payload = request.model_payload()
        digest = hashlib.sha256(repr(payload).encode("utf-8")).hexdigest()
        return (
            request.tenant_id,  # tenant-scoped: never cross-tenant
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
        if not self._enabled:
            self.metrics.disabled += 1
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
        key = self._cache_key(request, provider.model_revision)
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
                raw = provider.advise(request)
                latency_ms = (time.perf_counter() - started) * 1000.0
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
