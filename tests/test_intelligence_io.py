"""MD013 CP13-CP23: input engineering, output handling, runtime limits/cache.

Semantics under test: no tenant IDs/prices/credentials in model payloads; noul
stays a probability; score stays ordinal; answer_confidence != confidence;
missing diagnostics are unavailable not zero; strict reject list; truncation
routes to review; cache is tenant-scoped advisory-only; kill switch never touches
the deterministic core.
"""

import pytest

from crr.domain.errors import DomainError
from crr.intelligence.errors import (
    InputRejectedError,
    OutputRejectedError,
)
from crr.intelligence.inputs import build_model_input, sanitize_state
from crr.intelligence.outputs import build_envelope, normalize_answers, reject_reasons
from crr.intelligence.provider import (
    AdvisoryRequest,
    AdvisoryStatus,
    ModelInput,
    RawProviderResponse,
)
from crr.intelligence.registries import build_task_registry
from crr.intelligence.runtime import IntelligenceRuntime, RuntimeLimits
from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle


def _registry():
    registry = build_task_registry()
    for tid in (
        "material-classification",
        "origin-classification",
        "condition-classification",
        "demand-intent",
        "capability-intent",
        "evidence-triage",
        "exception-priority",
        "compatibility-advisory",
    ):
        registry.transition(tid, 1, TaskLifecycle.EVALUATED)
    return registry


def _req(task_id, state, tenant="org_a", version=1):
    registry = _registry()
    task = registry.get(task_id, version)
    return build_model_input(
        task=task, request_id="r", tenant_id=tenant, payload={"state_text": state}
    )


def test_sanitization_strips_credentials_tenant_prices_pii():
    dirty = (
        "HDPE bottles. org-a1b2c3 api_key: SUPER SECRET bearer abc.def.ghi "
        "price SAR 1200 contact ali@example.com"
    )
    clean = sanitize_state(dirty)
    assert "SUPER SECRET" not in clean
    assert "org-a1b2c3" not in clean
    assert "SAR 1200" not in clean
    assert "ali@example.com" not in clean
    assert "[REDACTED]" in clean
    assert "HDPE bottles" in clean


def test_unicode_arabic_and_malformed_inputs():
    ar = sanitize_state("زجاجات HDPE بلاستيك نظيفة \x00\x07")
    assert "بلاستيك" in ar
    assert "\x00" not in ar
    with pytest.raises(InputRejectedError):
        sanitize_state("   ")
    assert sanitize_state("api_key: x") == "[REDACTED]"  # redacted, marked, not sent


def test_model_payload_contains_only_state_questions_language():
    request = _req("material-classification", "HDPE bottles org-zz99 SAR 5")
    payload = request.model_payload()
    assert set(payload) == {"state", "questions", "language"}
    assert "org-zz99" not in payload["state"]
    assert "SAR 5" not in payload["state"]
    assert request.tenant_id == "org_a"  # local-only, never in payload


def test_questions_carry_versioned_vocabulary_and_kinds():
    request = _req("material-classification", "HDPE")
    q = request.model_input.questions["material_class"]
    assert q["type"] == "choice"
    assert "polymer" in q["criteria"] and "unknown" in q["criteria"]
    request2 = _req("evidence-triage", "lab report attached")
    assert request2.model_input.questions["needs_human"]["type"] == "noul"


def test_input_limits_enforced_before_inference():
    registry = _registry()
    task = registry.get("material-classification")
    with pytest.raises(InputRejectedError):
        build_model_input(
            task=task,
            request_id="r",
            tenant_id="org_a",
            payload={"state_text": "x" * (task.max_input_bytes + 1)},
        )


def test_truncation_routes_to_review_not_silent_repair():
    service = IntelligenceService(tasks=_registry())
    task = service.tasks.get("material-classification")
    # a request whose measured context exceeds the task budget (long document)
    # routes to review; it is never silently truncated or repaired
    from crr.intelligence.provider import AdvisoryRequest

    request = AdvisoryRequest(
        request_id="r",
        task_id=task.task_id,
        task_version=task.version,
        model_input=ModelInput(
            state="HDPE " * 1000,
            original_text="HDPE " * 1000,
            questions={"material_class": {"type": "choice"}},
            context_budget_tokens=task.context_budget_tokens + 1,
            truncated=True,
        ),
        tenant_id="org_a",
    )
    env = service.runtime.advise(request, "deterministic-fallback", task)
    assert env.status is AdvisoryStatus.MODEL_UNAVAILABLE
    assert "review" in env.diagnostics["reason"]
    assert service.runtime.metrics.truncated_to_review == 1


def _raw(answers, diagnostics=None):
    return RawProviderResponse(
        provider_id="p",
        model_id="m",
        model_revision="rev",
        answers=answers,
        diagnostics=diagnostics or {},
    )


def test_output_reject_list_enforced():
    registry = _registry()
    task = registry.get("material-classification")
    request = _req("material-classification", "HDPE")
    # unknown question
    with pytest.raises(OutputRejectedError):
        normalize_answers(_raw({"bogus": {"type": "choice", "choice": "polymer"}}), task, request)
    # choice outside vocabulary
    with pytest.raises(OutputRejectedError):
        normalize_answers(
            _raw({"material_class": {"type": "choice", "choice": "unobtainium"}}), task, request
        )
    # kind mismatch
    with pytest.raises(OutputRejectedError):
        normalize_answers(_raw({"material_class": {"type": "noul", "noul": 0.9}}), task, request)
    # noul coerced to bool
    tri_task = registry.get("evidence-triage")
    tri_req = _req("evidence-triage", "x")
    with pytest.raises(OutputRejectedError):
        normalize_answers(_raw({"needs_human": {"type": "noul", "noul": True}}), tri_task, tri_req)
    # probability out of range
    with pytest.raises(OutputRejectedError):
        normalize_answers(
            _raw(
                {
                    "material_class": {
                        "type": "choice",
                        "choice": "polymer",
                        "probabilities": {"polymer": 1.5},
                    }
                }
            ),
            task,
            request,
        )
    assert len(reject_reasons()) >= 8


def test_missing_answer_is_unavailable_not_zero():
    registry = _registry()
    task = registry.get("evidence-triage")
    request = _req("evidence-triage", "x")
    answers = normalize_answers(
        _raw({"triage": {"type": "choice", "choice": "supports"}}), task, request
    )
    assert answers["needs_human"].abstained is True
    assert answers["needs_human"].noul is None
    assert answers["needs_human"].answer_confidence is None  # unavailable, not 0


def test_confidence_fields_distinct_and_act_probability_not_authorization():
    registry = _registry()
    task = registry.get("material-classification")
    request = _req("material-classification", "HDPE")
    answers = normalize_answers(
        _raw(
            {
                "material_class": {
                    "type": "choice",
                    "choice": "polymer",
                    "answer_confidence": 0.99,
                    "confidence": 0.42,
                    "act_probability": 1.0,
                    "probabilities": {"polymer": 0.99, "metal": 0.01},
                }
            }
        ),
        task,
        request,
    )
    answer = answers["material_class"]
    assert answer.answer_confidence == 0.99
    assert answer.confidence == 0.42  # distinct field, no universal threshold applied
    assert answer.act_probability == 1.0
    env = build_envelope(
        status=AdvisoryStatus.PROVIDED,
        request=request,
        provider_id="p",
        model_id="m",
        model_revision="r",
        answers=answers,
    )
    assert env.authorization == "NONE"  # act_probability never becomes authorization


def test_score_normalization_keeps_ordinal_semantics():
    registry = _registry()
    task = registry.get("evidence-triage")
    request = _req("evidence-triage", "x")
    answers = normalize_answers(
        _raw(
            {
                "triage": {"type": "choice", "choice": "supports"},
                "needs_human": {"type": "noul", "noul": 0.3},
            }
        ),
        task,
        request,
    )
    assert answers["needs_human"].noul == 0.3
    # a score outside its ordinal legend is rejected; a score is never a quantity
    from crr.intelligence.provider import AdvisoryAnswer
    from crr.intelligence.provider import AnswerKind as AK

    with pytest.raises(OutputRejectedError):
        AdvisoryAnswer(
            kind=AK.SCORE,
            answer_confidence=None,
            confidence=None,
            score=12.0,
            legend={"0": "low", "1": "high"},
        )


def test_runtime_limits_batch_and_cache():
    from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider

    registry = _registry()
    fallback = DeterministicFallbackProvider(registry)
    runtime = IntelligenceRuntime(
        limits=RuntimeLimits(max_batch=2, max_queue=4), fallback_provider=fallback
    )
    runtime.register_provider("deterministic-fallback", fallback)
    task = registry.get("material-classification")
    r1 = _req("material-classification", "HDPE bottles")
    r2 = _req("material-classification", "HDPE bottles")  # same -> cache hit
    r3 = _req("material-classification", "aluminium cans", tenant="org_b")
    envs = runtime.advise_batch([r1, r2], "deterministic-fallback", task)
    assert len(envs) == 2
    assert runtime.metrics.cache_hits == 1  # r2 served from tenant-scoped cache
    env3 = runtime.advise(r3, "deterministic-fallback", task)
    assert env3.answers["material_class"].choice == "metal"
    with pytest.raises(DomainError):
        runtime.advise_batch([r1, r2, r3], "deterministic-fallback", task)  # max_batch=2
    # tenant isolation of cache: org_b request never sees org_a entries
    assert runtime.invalidate_tenant("org_a") == 1
    assert runtime.invalidate_tenant("org_a") == 0


def test_kill_switch_disables_models_not_deterministic_core():
    service = IntelligenceService(tasks=_registry())
    service.runtime.disable()
    env = service.advise(
        tenant_id="org_a", task_id="material-classification", payload={"state_text": "HDPE"}
    )
    assert env.status is AdvisoryStatus.DISABLED
    assert env.diagnostics["reason"].endswith("deterministic core unaffected")
    service.runtime.enable()
    env = service.advise(
        tenant_id="org_a", task_id="material-classification", payload={"state_text": "HDPE"}
    )
    assert env.status in (AdvisoryStatus.PROVIDED, AdvisoryStatus.FALLBACK_DETERMINISTIC)


def test_unsupported_task_is_successful_safety_outcome():
    service = IntelligenceService(tasks=_registry())

    class Picky:
        provider_id = "picky"
        model_id = "picky"
        model_revision = "1"

        def supports_task(self, task_id, task_version):
            return False

        def advise(self, request):
            raise AssertionError("must not be called")

    service.runtime.register_provider("picky", Picky())
    env = service.advise(
        tenant_id="org_a",
        task_id="material-classification",
        payload={"state_text": "HDPE"},
        provider_key="picky",
    )
    assert env.status is AdvisoryStatus.UNSUPPORTED_TASK
    assert "successful safety outcome" in env.diagnostics["reason"]


def test_provider_fault_fails_closed_to_fallback():
    service = IntelligenceService(tasks=_registry())

    class Broken:
        provider_id = "broken"
        model_id = "broken"
        model_revision = "1"

        def supports_task(self, task_id, task_version):
            return True

        def advise(self, request):
            raise RuntimeError("boom")

    service.runtime.register_provider("broken", Broken())
    env = service.advise(
        tenant_id="org_a",
        task_id="material-classification",
        payload={"state_text": "HDPE bottles"},
        provider_key="broken",
    )
    assert env.status is AdvisoryStatus.FALLBACK_DETERMINISTIC
    assert env.authorization == "NONE"


def test_malicious_output_rejected_not_repaired():
    service = IntelligenceService(tasks=_registry())

    class Malicious:
        provider_id = "evil"
        model_id = "evil"
        model_revision = "1"

        def supports_task(self, task_id, task_version):
            return True

        def advise(self, request: AdvisoryRequest):
            return RawProviderResponse(
                provider_id="evil",
                model_id="evil",
                model_revision="1",
                answers={
                    "material_class": {
                        "type": "choice",
                        "choice": "polymer",
                        "probabilities": {"polymer": 2.0},  # invalid
                        "act_probability": 1.0,
                    }
                },
            )

    service.runtime.register_provider("evil", Malicious())
    env = service.advise(
        tenant_id="org_a",
        task_id="material-classification",
        payload={"state_text": "HDPE"},
        provider_key="evil",
    )
    assert env.status is AdvisoryStatus.OUTPUT_REJECTED
    assert env.answers == {}  # nothing silently repaired
    assert env.authorization == "NONE"
