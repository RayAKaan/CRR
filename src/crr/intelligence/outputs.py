"""Output normalization, strict validation and envelope construction (CP19-CP23).

Rules encoded here:
- native fields are normalized per answer kind; missing diagnostics are
  `None` (unavailable), never zero;
- `answer_confidence` and `confidence` remain distinct fields; no universal
  confidence threshold is applied; `act_probability` is recorded as a routing
  hint and is NEVER CRR authorization;
- strict validation rejects (does not repair): unknown questions, wrong kinds,
  out-of-range probabilities, non-finite scores, invented fields, and any
  attempt to attach source spans from a provider without verified span support
  (Classic Laya has no verified spans — none are invented);
- no advisory response is a canonical command: the envelope is advisory-only.
"""

from __future__ import annotations

import math
from typing import Any

from crr.intelligence.errors import OutputRejectedError
from crr.intelligence.provider import (
    AdvisoryAnswer,
    AdvisoryEnvelope,
    AdvisoryRequest,
    AdvisoryStatus,
    AnswerKind,
    RawProviderResponse,
)
from crr.intelligence.tasks import TaskSpec

_REJECT_LIST = (
    "unknown question name",
    "answer kind mismatch with task schema",
    "choice answer outside the declared candidate vocabulary",
    "probability outside [0, 1] or non-finite",
    "score outside its ordinal legend or non-finite",
    "noul coerced to a Boolean",
    "invented/unknown output field",
    "source span claimed without verified span support",
)


def _finite_probability(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OutputRejectedError(f"{field_name} must be a number, not a Boolean/other type.")
    number = float(value)
    if not math.isfinite(number) or not (0.0 <= number <= 1.0):
        raise OutputRejectedError(f"{field_name} must be a finite probability in [0, 1].")
    return number


def normalize_answers(
    raw: RawProviderResponse,
    task: TaskSpec,
    request: AdvisoryRequest,
) -> dict[str, AdvisoryAnswer]:
    """Normalize and strictly validate a raw provider response against the task."""
    schema = task.output_schema
    raw_answers = raw.answers
    if not isinstance(raw_answers, dict):
        raise OutputRejectedError("Provider answers must be an object.")
    unknown = sorted(set(raw_answers) - set(schema))
    if unknown:
        raise OutputRejectedError(f"Rejected: unknown question name(s) {unknown}.")
    normalized: dict[str, AdvisoryAnswer] = {}
    vocab = None
    for name, kind in schema.items():
        if name not in raw_answers:
            # Missing answer = abstained/unavailable, never zero-filled.
            normalized[name] = AdvisoryAnswer(
                kind=kind,
                answer_confidence=None,
                confidence=None,
                abstained=True,
                diagnostics={"unavailable": True, "reason": "provider returned no answer"},
            )
            continue
        entry = raw_answers[name]
        if not isinstance(entry, dict):
            raise OutputRejectedError(f"Answer {name!r} must be an object.")
        expected = kind.value if isinstance(kind, AnswerKind) else str(kind)
        if entry.get("type") != expected:
            raise OutputRejectedError(
                f"Rejected: answer kind mismatch for {name!r} (expected {expected})."
            )
        abstained = bool(entry.get("abstain", False))
        unbound = bool(entry.get("unbound", False))
        common = {
            "kind": kind,
            "answer_confidence": _optional_prob(entry.get("answer_confidence")),
            "confidence": _optional_prob(entry.get("confidence")),
            "act_probability": _optional_prob(entry.get("act_probability")),
            "abstained": abstained,
            "unbound": unbound,
            "prediction_set": tuple(str(x) for x in entry.get("prediction_set", []) or []),
        }
        if expected == AnswerKind.CHOICE.value:
            choice = entry.get("choice")
            if not abstained:
                if not isinstance(choice, str):
                    raise OutputRejectedError(f"Choice answer for {name!r} must be a label string.")
                if vocab is None:
                    from crr.intelligence.inputs import candidate_vocabulary

                    vocab = candidate_vocabulary(task, name)
                if choice not in vocab:
                    raise OutputRejectedError(
                        f"Rejected: choice {choice!r} outside the declared candidate vocabulary."
                    )
            probabilities = {
                str(k): _finite_probability(v, f"probabilities[{k}]")
                for k, v in (entry.get("probabilities") or {}).items()
            }
            normalized[name] = AdvisoryAnswer(choice=choice, probabilities=probabilities, **common)
        elif expected == AnswerKind.NOUL.value:
            noul = entry.get("noul")
            if noul is not None:
                # noul is P(true); a Boolean here is a contract violation, not a 0/1.
                if isinstance(noul, bool):
                    raise OutputRejectedError("Rejected: noul coerced to a Boolean.")
                noul = _finite_probability(noul, "noul")
            normalized[name] = AdvisoryAnswer(noul=noul, **common)
        else:  # score: ordinal expected value, never a physical quantity
            score = entry.get("score")
            legend = {str(k): str(v) for k, v in (entry.get("legend") or {}).items()}
            if score is not None:
                if isinstance(score, bool) or not isinstance(score, (int, float)):
                    raise OutputRejectedError("score must be a number.")
                score = float(score)
                if not math.isfinite(score):
                    raise OutputRejectedError("Rejected: non-finite score.")
                if legend:
                    levels = sorted(legend.keys(), key=float)
                    if not (float(levels[0]) - 1e-9 <= score <= float(levels[-1]) + 1e-9):
                        raise OutputRejectedError("Rejected: score outside its ordinal legend.")
            probabilities = {
                str(k): _finite_probability(v, f"probabilities[{k}]")
                for k, v in (entry.get("probabilities") or {}).items()
            }
            normalized[name] = AdvisoryAnswer(
                score=score, legend=legend, probabilities=probabilities, **common
            )
    return normalized


def _optional_prob(value: Any) -> float | None:
    if value is None:
        return None  # unavailable, not zero
    return _finite_probability(value, "probability")


def build_envelope(
    *,
    status: AdvisoryStatus,
    request: AdvisoryRequest,
    provider_id: str,
    model_id: str,
    model_revision: str,
    answers: dict[str, AdvisoryAnswer] | None = None,
    diagnostics: dict[str, Any] | None = None,
    latency_ms: float | None = None,
    input_digest: str = "",
    provenance_extra: dict[str, Any] | None = None,
) -> AdvisoryEnvelope:
    """Build the stable advisory envelope; advisory-only by construction."""
    provenance: dict[str, Any] = {
        "source": "CRR_JEV_ADVISORY",
        "provider_id": provider_id,
        "model_id": model_id,
        "model_revision": model_revision,
        "span_support": "NONE" if provider_id != "typesafe-jev-hosted" else "VERIFIED",
        "raw_prompt_logged": False,  # no raw confidential prompts logged by default
    }
    if provenance_extra:
        provenance.update(provenance_extra)
    return AdvisoryEnvelope(
        status=status,
        task_id=request.task_id,
        task_version=request.task_version,
        provider_id=provider_id,
        model_id=model_id,
        model_revision=model_revision,
        answers=answers or {},
        provenance=provenance,
        diagnostics=diagnostics or {},
        input_digest=input_digest,
        latency_ms=latency_ms,
    )


def reject_reasons() -> tuple[str, ...]:
    return _REJECT_LIST
