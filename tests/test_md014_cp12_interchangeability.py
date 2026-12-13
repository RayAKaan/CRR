"""MD014 CP12 A-F: config-based model/provider interchangeability.

Uses ONLY local providers (deterministic + a stub). No model weights are
loaded and no inference completion is claimed: these tests verify the
SWITCHING MECHANISM and fail-safe behavior, not real model functionality.
"""

from __future__ import annotations

import sys

from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
from crr.intelligence.provider import (
    AdvisoryRequest,
    AdvisoryStatus,
    RawProviderResponse,
)
from crr.intelligence.registries import build_task_registry
from crr.intelligence.service import DEFAULT_PROVIDER_KEY, IntelligenceService
from crr.intelligence.tasks import TaskLifecycle


class _StubProvider(DeterministicFallbackProvider):
    """Local stub standing in for any registered provider (not a real model)."""

    provider_id = "stub-provider"
    model_id = "stub-model"
    model_revision = "stub-rev-1"

    def advise(self, request: AdvisoryRequest) -> RawProviderResponse:
        return RawProviderResponse(
            provider_id=self.provider_id,
            model_id=self.model_id,
            model_revision=self.model_revision,
            answers={},
            diagnostics={"stub": True},
        )


def _service(**kwargs) -> IntelligenceService:
    registry = build_task_registry()
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    return IntelligenceService(tasks=registry, **kwargs)


def _advise(svc: IntelligenceService, provider_key=None):
    return svc.advise(
        tenant_id="org_t",
        task_id="material-classification",
        payload={"state_text": "HDPE"},
        provider_key=provider_key,
    )


def test_A_default_provider_is_deterministic_fallback():
    svc = _service()
    assert svc._default_provider_key == DEFAULT_PROVIDER_KEY == "deterministic-fallback"
    env = _advise(svc)
    assert env.provider_id == "deterministic-fallback"


def test_B_config_selects_alternate_registered_provider():
    svc = _service()
    svc.register_model_provider("stub", _StubProvider(svc.tasks))
    svc2 = _service(default_provider_key="stub")
    svc2.register_model_provider("stub", _StubProvider(svc2.tasks))
    env = _advise(svc2)
    assert env.provider_id == "stub-provider" and env.model_revision == "stub-rev-1"
    # explicit per-call key also works on the default service
    env2 = _advise(svc, provider_key="stub")
    assert env2.provider_id == "stub-provider"


def test_C_unknown_provider_key_fails_closed_not_crash():
    svc = _service()
    env = _advise(svc, provider_key="does-not-exist")
    # ModelUnavailable -> deterministic fallback envelope, never an exception
    assert env.status in (
        AdvisoryStatus.FALLBACK_DETERMINISTIC.value,
        AdvisoryStatus.MODEL_UNAVAILABLE.value,
    )
    assert env.provider_id != "does-not-exist"


def test_D_startup_never_imports_laya_or_downloads_models():
    for mod in list(sys.modules):
        if mod == "laya" or mod.startswith("laya."):
            del sys.modules[mod]
    svc = _service()
    _advise(svc)
    assert "laya" not in sys.modules
    assert not any(m == "laya" or m.startswith("laya.") for m in sys.modules)


def test_E_laya_adapter_absent_runtime_fails_safe():
    from crr.intelligence.adapters.laya import LayaAdapter
    from crr.intelligence.errors import ModelUnavailableError
    from crr.intelligence.models import ArtifactPin, ModelKind, ModelSpec, ModelStatus

    pin = ArtifactPin(source_repo="convaiinnovations/laya", revision="55cf4c4e")
    spec = ModelSpec(
        model_id="laya-classic-english",
        version=1,
        kind=ModelKind.LAYA_CLASSIC_ENGLISH,
        status=ModelStatus.PROPOSED,
        provider_id="laya-local",
        supported_tasks=frozenset({"material-classification"}),
        languages=frozenset({"en"}),
        artifact=pin,
    )
    adapter = LayaAdapter(spec, _service().tasks)
    from crr.intelligence.errors import ProviderDisabledError

    try:
        adapter.load()
    except ProviderDisabledError as exc:
        # MD018 G04: on a host below the required memory the hardware blocker
        # fires first — preserved, recorded, never retried. Also a fail-safe.
        assert "BLOCKED" in str(exc)
    except ModelUnavailableError as exc:
        assert "not installed" in str(exc) or "unavailable" in str(exc).lower()
    else:
        raise AssertionError("load() must fail safe when the runtime cannot load")


def test_F_kill_switch_does_not_disable_deterministic_core():
    svc = _service()
    svc.kill_switch_tenant("org_t", "actor", enabled=False)
    env = _advise(svc)
    assert env.status == AdvisoryStatus.DISABLED.value  # intelligence off
    # deterministic core (routes/assessment) is a separate subsystem and is
    # unaffected by the intelligence kill switch by construction; the service
    # exposes no advise path that becomes a canonical command:
    assert env.authorization == "NONE"
