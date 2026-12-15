"""Intelligence service facade (CP08-CP12): registries + runtime + providers.

This is the only entry point used by the API layer. It is provider-independent:
providers are registered by key and resolved per request; the deterministic
fallback is always registered so the system operates fully with AI disabled.
"""

from __future__ import annotations

import os
from typing import Any

from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
from crr.intelligence.errors import IntelligenceError
from crr.intelligence.inputs import build_model_input
from crr.intelligence.models import ModelRegistry
from crr.intelligence.provider import AdvisoryEnvelope
from crr.intelligence.registries import build_model_registry, build_task_registry
from crr.intelligence.runtime import IntelligenceRuntime
from crr.intelligence.tasks import TaskRegistry

DEFAULT_PROVIDER_KEY = "deterministic-fallback"


class IntelligenceService:
    """Bounded, task-driven advisory service. Never mutates canonical state."""

    def __init__(
        self,
        *,
        tasks: TaskRegistry | None = None,
        models: ModelRegistry | None = None,
        runtime: IntelligenceRuntime | None = None,
        default_provider_key: str = DEFAULT_PROVIDER_KEY,
        session_factory=None,
        allowlist=None,
        env_value: str | None = None,
    ) -> None:
        self.tasks = tasks or build_task_registry()
        self.models = models or build_model_registry()
        fallback = DeterministicFallbackProvider(self.tasks)
        self.runtime = runtime or IntelligenceRuntime(fallback_provider=fallback)
        # CP20: production-like startup fails safe when intelligence is disabled
        # by configuration; deterministic core is unaffected either way.
        if os.getenv("CRR_INTELLIGENCE_DISABLED", "").lower() in ("1", "true", "yes"):
            self.runtime.disable()
        # MD018 G04: explicit dev-mode task lifecycle — tasks may be transitioned
        # to EVALUATED (synthetic/frozen-data scope only, never production)
        # via env at startup; DRAFT remains the default everywhere else.
        if os.getenv("CRR_INTELLIGENCE_TASKS_EVALUATED", "").lower() in ("1", "true", "yes"):
            from crr.intelligence.tasks import TaskLifecycle

            for t in self.tasks.list_all():
                if t.lifecycle.value == "DRAFT":
                    self.tasks.transition(t.task_id, t.version, TaskLifecycle.EVALUATED)
        self.runtime.register_provider(DEFAULT_PROVIDER_KEY, fallback)
        self._default_provider_key = default_provider_key
        # MD018 G04: explicit adapter registry (no silent activation), durable
        # execution recorder and authorized research tools.
        from crr.intelligence.adapters.registry import (
            FALLBACK_KEY,
            AdapterRegistry,
        )
        from crr.intelligence.execution import ExecutionRecorder
        from crr.intelligence.tools import ResearchToolRegistry

        self.adapters = AdapterRegistry(
            self.tasks, self.models, allowlist=allowlist, env_value=env_value
        )
        for key in (FALLBACK_KEY,):
            self.runtime.register_provider(key, self.adapters.build(key))
        self.recorder = ExecutionRecorder(session_factory)
        self.tools = ResearchToolRegistry(session_factory)

    def register_model_provider(self, key: str, provider) -> None:
        """Attach a real provider (e.g. a Laya adapter) under a registry key."""
        self.runtime.register_provider(key, provider)

    def advise(
        self,
        *,
        tenant_id: str,
        task_id: str,
        payload: dict[str, Any],
        request_id: str = "req-local",
        provider_key: str | None = None,
        source_label: str = "DECLARED",
        task_version: int | None = None,
    ) -> AdvisoryEnvelope:
        """Run one bounded advisory request; returns an advisory-only envelope."""
        task = self.tasks.require_usable(task_id, task_version)
        request = build_model_input(
            task=task,
            request_id=request_id,
            tenant_id=tenant_id,
            payload=payload,
            source_label=source_label,
        )
        return self.runtime.advise(request, provider_key or self._default_provider_key, task)

    def advise_durable(
        self,
        *,
        tenant_id: str,
        task_id: str,
        payload: dict[str, Any],
        request_id: str = "req-local",
        source_label: str = "DECLARED",
        task_version: int | None = None,
        provider_key: str | None = None,
        db=None,
    ):
        """MD018 G04: routed, budget-checked, durably recorded advisory run.

        Order: budget check (fail closed) -> injection scan (in build_model_input)
        -> model routing (allowlist + admitted + revision pin) -> runtime advise
        -> durable run record + budget consume. Cost is recorded ONLY from an
        explicit `declared_cost` in the payload (scenario input) or provider
        diagnostics; never invented."""
        from decimal import Decimal

        from crr.intelligence.execution import BudgetExhaustedError, digest_of
        from crr.intelligence.security import provenance_stamp, scan_untrusted_text
        from crr.knowledge import knowledge_revision

        task = self.tasks.require_usable(task_id, task_version)
        run_id = f"run_{__import__('uuid').uuid4().hex[:20]}"
        cancel_event = self.recorder.register_cancel(run_id)
        if db is None:
            raise IntelligenceError("advise_durable requires a db session")
        check = self.recorder.check_budget(db, tenant_id)
        if not check.allowed:
            raise BudgetExhaustedError(check.reason)
        request = build_model_input(
            task=task,
            request_id=request_id,
            tenant_id=tenant_id,
            payload=payload,
            source_label=source_label,
        )
        route = self.adapters.route(task.task_id, task.version, prefer=provider_key)
        adapter = self.adapters.build(route.provider_key)
        self.runtime.register_provider(route.provider_key, adapter)
        envelope = self.runtime.advise(request, route.provider_key, task)
        if cancel_event.is_set():
            envelope.diagnostics["cancelled"] = True
        declared = payload.get("declared_cost")
        cost = (
            Decimal(str(declared["amount"]))
            if isinstance(declared, dict) and "amount" in declared
            else None
        )
        currency = str(declared.get("currency", "")) if isinstance(declared, dict) else ""
        cost_source = "EXPLICIT_INPUT" if cost is not None else "NONE_RECORDED"
        if cost is None and isinstance(envelope.diagnostics.get("cost"), (int, float, str)):
            cost = Decimal(str(envelope.diagnostics["cost"]))
            cost_source = "PROVIDER_REPORTED"
            currency = currency or str(envelope.diagnostics.get("cost_currency", ""))
        scan = scan_untrusted_text(request.model_input.state)
        prov = provenance_stamp(
            source_label=source_label,
            knowledge_revision=knowledge_revision(),
            scan=scan,
            extra={"route": route.reason, "budget_id": check.budget_id, "run_id": run_id},
        )
        run = self.recorder.record_run(
            db,
            org=tenant_id,
            request_id=request_id,
            task_id=task.task_id,
            task_version=task.version,
            provider_id=envelope.provider_id,
            model_id=envelope.model_id,
            model_revision=envelope.model_revision,
            status=envelope.status.value,
            input_digest=envelope.input_digest or digest_of(request.model_payload()),
            output_digest=digest_of(envelope.to_public_dict().get("answers", {})),
            latency_ms=envelope.latency_ms,
            cost=cost,
            currency=currency,
            cost_source=cost_source,
            budget_id=check.budget_id,
            cancelled=cancel_event.is_set(),
            provenance=prov,
            diagnostics={"attempted": route.attempted, **envelope.diagnostics},
            run_id=run_id,
        )
        if check.budget_id:
            self.recorder.consume_budget(db, tenant_id, check.budget_id, cost, currency)
        envelope.provenance.update(prov)
        envelope.diagnostics["run_id"] = run.id
        envelope.diagnostics["cost_source"] = cost_source
        return envelope

    def create_budget(
        self,
        db,
        *,
        org: str,
        actor: str,
        max_calls: int,
        max_cost=None,
        currency: str = "",
        label: str = "",
    ):
        return self.recorder.create_budget(
            db,
            org=org,
            actor=actor,
            max_calls=max_calls,
            max_cost=max_cost,
            currency=currency,
            label=label,
        )

    def list_runs(self, db, *, org: str, limit: int = 50):
        return self.recorder.list_runs(db, org=org, limit=limit)

    def list_tools(self, db, *, org: str, limit: int = 50):
        return self.tools.list_calls(db, org=org, limit=limit)

    def provider_inventory(self) -> list[dict[str, Any]]:
        return [
            {
                "provider_key": k,
                "allowlisted": k in self.adapters._allowlist,
                "constructed": k in self.adapters.registered_keys(),
            }
            for k in ("deterministic-fallback", "synthetic-reasoning", "laya-local")
        ]

    def list_tasks(self) -> list[dict[str, Any]]:
        return self.tasks.list_metadata()

    def list_models(self) -> list[dict[str, Any]]:
        return self.models.list_metadata()

    def metrics(self) -> dict[str, Any]:
        return self.runtime.metrics.snapshot()

    def kill_switch(self, enabled: bool) -> None:
        """Process-global switch (ops/startup scope only)."""
        if enabled:
            self.runtime.enable()
        else:
            self.runtime.disable()

    def kill_switch_tenant(self, tenant_id: str, actor: str, enabled: bool) -> None:
        """Tenant-scoped switch: affects only the named tenant."""
        if enabled:
            self.runtime.enable_tenant(tenant_id, actor)
        else:
            self.runtime.disable_tenant(tenant_id, actor)

    def audit_tail(self, n: int = 50) -> list[dict[str, Any]]:
        return self.runtime.audit_tail(n)


_default: IntelligenceService | None = None


def default_service() -> IntelligenceService:
    global _default
    if _default is None:
        _default = IntelligenceService()
    return _default
