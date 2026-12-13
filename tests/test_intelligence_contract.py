"""MD013 CP08-CP12: provider-independent contract, registries, replaceability.

The core must never import Laya/PyTorch/Transformers/Vega/hosted SDKs; providers
must reject unsupported tasks explicitly; the system must operate fully with AI
disabled; the deterministic advisory implementation is preserved, not replaced.
"""

import ast
from pathlib import Path

import pytest

from crr.domain.errors import DomainError
from crr.intelligence import (
    AdvisoryEnvelope,
    AdvisoryRequest,
    AdvisoryStatus,
    AnswerKind,
    DecisionProvider,
    ModelInput,
)
from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
from crr.intelligence.errors import TaskUnsupportedError
from crr.intelligence.models import ModelStatus
from crr.intelligence.provider import AdvisoryAnswer
from crr.intelligence.registries import build_model_registry, build_task_registry
from crr.intelligence.runtime import IntelligenceRuntime
from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle

SRC = Path(__file__).resolve().parents[1] / "src" / "crr"
FORBIDDEN = ("laya", "torch", "transformers", "vegaml", "vega")


def _imports_of(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    return found


def test_core_never_imports_model_sdks():
    """Only the laya adapter (lazily, inside a function) may reference laya."""
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(SRC).as_posix()
        if str(rel).startswith("intelligence/adapters/laya.py"):
            continue
        for module in _imports_of(path):
            if module in FORBIDDEN:
                offenders.append(f"{rel}: {module}")
    assert offenders == [], f"core imports model SDKs: {offenders}"


def test_laya_adapter_imports_sdk_lazily_only():
    """The laya adapter module itself must import cleanly without laya installed."""
    import importlib

    module = importlib.import_module("crr.intelligence.adapters.laya")
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    top_level = {
        (node.module or "").split(".")[0]
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module
    } | {
        alias.name.split(".")[0]
        for node in tree.body
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    assert not (top_level & set(FORBIDDEN)), "laya SDK import must be lazy (inside load())"


def _request(task_id="material-classification", state="HDPE bottles clean", version=1):
    model_input = ModelInput(state=state, original_text=state, questions={})
    return AdvisoryRequest(
        request_id="r1",
        task_id=task_id,
        task_version=version,
        model_input=model_input,
        tenant_id="org_a",
    )


def test_envelope_is_always_advisory_only():
    env = AdvisoryEnvelope(
        status=AdvisoryStatus.PROVIDED,
        task_id="t",
        task_version=1,
        provider_id="p",
        model_id="m",
        model_revision="r",
        answers={},
    )
    assert env.authorization == "NONE"
    assert env.human_review_required is True
    with pytest.raises(DomainError):
        AdvisoryEnvelope(
            status=AdvisoryStatus.PROVIDED,
            task_id="t",
            task_version=1,
            provider_id="p",
            model_id="m",
            model_revision="r",
            answers={},
            authorization="GRANTED",
        )
    with pytest.raises(DomainError):
        AdvisoryEnvelope(
            status=AdvisoryStatus.PROVIDED,
            task_id="t",
            task_version=1,
            provider_id="p",
            model_id="m",
            model_revision="r",
            answers={},
            human_review_required=False,
        )


def test_envelope_rejects_unverified_source_spans():
    """Classic Laya has no verified spans; none may be invented."""
    with pytest.raises(DomainError):
        AdvisoryEnvelope(
            status=AdvisoryStatus.PROVIDED,
            task_id="t",
            task_version=1,
            provider_id="laya-local",
            model_id="m",
            model_revision="r",
            answers={},
            provenance={"source_spans": [{"start": 0, "end": 5}], "span_support": "NONE"},
        )


def test_answer_semantics_noul_not_boolean_score_not_quantity():
    with pytest.raises(DomainError):
        AdvisoryAnswer(kind=AnswerKind.NOUL, answer_confidence=None, confidence=None, noul=True)  # type: ignore[arg-type]
    ok = AdvisoryAnswer(kind=AnswerKind.NOUL, answer_confidence=0.87, confidence=0.87, noul=0.8727)
    assert ok.noul == 0.8727
    with pytest.raises(DomainError):
        AdvisoryAnswer(
            kind=AnswerKind.SCORE,
            answer_confidence=None,
            confidence=None,
            score=99.0,
            legend={"0": "low", "1": "medium", "2": "high"},
        )


def test_provider_explicitly_rejects_unsupported_task():
    registry = build_task_registry()
    provider = DeterministicFallbackProvider(registry)
    assert provider.supports_task("material-classification", 1) is True
    assert provider.supports_task("no-such-task", 1) is False
    with pytest.raises(TaskUnsupportedError):
        provider.advise(_request(task_id="no-such-task"))


def test_decision_provider_protocol_runtime_checkable():
    registry = build_task_registry()
    provider = DeterministicFallbackProvider(registry)
    assert isinstance(provider, DecisionProvider)


def test_task_registry_lifecycle_and_versions():
    registry = build_task_registry()
    spec = registry.get("material-classification")
    assert spec.version == 1 and spec.lifecycle is TaskLifecycle.DRAFT
    with pytest.raises(DomainError):
        registry.require_usable("material-classification")  # DRAFT not usable
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    assert registry.require_usable("material-classification").lifecycle is TaskLifecycle.EVALUATED
    registry.transition("material-classification", 1, TaskLifecycle.QUALIFIED)
    qualified = registry.require_usable("material-classification")
    assert "synthetic/dev qualification only" in qualified.description
    with pytest.raises(DomainError):
        registry.transition("material-classification", 1, TaskLifecycle.DRAFT)  # illegal
    meta = registry.list_metadata()
    assert all(m["task_id"] for m in meta)
    assert not any("state_text" in str(m.get("description", "")) and "HDPE" in str(m) for m in meta)


def test_model_registry_proposed_ids_and_pins():
    registry = build_model_registry()
    ids = {m["model_id"] for m in registry.list_metadata()}
    assert {
        "deterministic-fallback",
        "laya-classic-english",
        "laya-classic-multilingual",
        "laya-typed-decisions",
        "laya-vega-0.8b",
        "laya-vega-4b",
        "typesafe-jev-hosted",
        "custom-finetuned",
    } <= ids
    english = registry.get("laya-classic-english")
    assert english.status is ModelStatus.PROPOSED
    assert english.artifact is not None
    assert english.artifact.revision == "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5"
    assert english.artifact.accessed_on == "2026-12-10"
    assert english.artifact.weight_format == "safetensors"
    # hosted Jev supports nothing yet (separately qualified adapter required)
    hosted = registry.get("typesafe-jev-hosted")
    assert hosted.supported_tasks == frozenset()
    with pytest.raises(TaskUnsupportedError):
        registry.require_usable("typesafe-jev-hosted", "material-classification")


def test_full_ai_disabled_operation_and_replaceability():
    """CP11: deterministic provider serves every registered task with no model."""
    service = IntelligenceService()
    service.runtime.disable()  # kill switch on: only fallback path remains
    for task_id in (
        "material-classification",
        "origin-classification",
        "condition-classification",
        "demand-intent",
        "capability-intent",
    ):
        service.tasks.transition(task_id, 1, TaskLifecycle.EVALUATED)
        env = service.advise(
            tenant_id="org_a", task_id=task_id, payload={"state_text": "HDPE bottles clean"}
        )
        assert env.status in (AdvisoryStatus.DISABLED, AdvisoryStatus.FALLBACK_DETERMINISTIC)
        assert env.authorization == "NONE"
    service.runtime.enable()
    env = service.advise(
        tenant_id="org_a",
        task_id="material-classification",
        payload={"state_text": "HDPE plastic bottles, clean"},
    )
    assert env.status in (AdvisoryStatus.PROVIDED, AdvisoryStatus.FALLBACK_DETERMINISTIC)
    assert env.answers["material_class"].choice == "polymer"


def test_custom_checkpoint_via_same_adapter_and_incompatible_rejection():
    """CP11: a custom checkpoint uses the same adapter contract; an incompatible
    checkpoint for the declared task is rejected (successful safety outcome)."""
    from crr.intelligence.models import ModelKind, ModelSpec

    registry = build_model_registry()
    custom = ModelSpec(
        model_id="custom-finetuned",
        version=2,
        kind=ModelKind.CUSTOM_FINETUNED,
        status=ModelStatus.PROPOSED,
        provider_id="laya-local",
        supported_tasks=frozenset({"material-classification"}),
        languages=frozenset({"en"}),
        artifact=None,
    )
    registry.register(custom)
    assert registry.get("custom-finetuned").version == 2
    # a model that does not declare the task must be rejected, not emulated
    with pytest.raises(TaskUnsupportedError):
        registry.require_usable("custom-finetuned", "evidence-triage")


def test_runtime_without_any_model_provider():
    """CP42: the app operates with the model runtime absent (no provider registered)."""
    registry = build_task_registry()
    fallback = DeterministicFallbackProvider(registry)
    runtime = IntelligenceRuntime(fallback_provider=fallback)
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    task = registry.require_usable("material-classification")
    env = runtime.advise(_request(), "missing-provider", task)
    assert env.status is AdvisoryStatus.FALLBACK_DETERMINISTIC
    assert env.provider_id == "deterministic-fallback"
