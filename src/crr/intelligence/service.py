"""Intelligence service facade (CP08-CP12): registries + runtime + providers.

This is the only entry point used by the API layer. It is provider-independent:
providers are registered by key and resolved per request; the deterministic
fallback is always registered so the system operates fully with AI disabled.
"""

from __future__ import annotations

import os
from typing import Any

from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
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
    ) -> None:
        self.tasks = tasks or build_task_registry()
        self.models = models or build_model_registry()
        fallback = DeterministicFallbackProvider(self.tasks)
        self.runtime = runtime or IntelligenceRuntime(fallback_provider=fallback)
        # CP20: production-like startup fails safe when intelligence is disabled
        # by configuration; deterministic core is unaffected either way.
        if os.getenv("CRR_INTELLIGENCE_DISABLED", "").lower() in ("1", "true", "yes"):
            self.runtime.disable()
        self.runtime.register_provider(DEFAULT_PROVIDER_KEY, fallback)
        self._default_provider_key = default_provider_key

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
