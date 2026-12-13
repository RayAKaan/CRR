"""Provider-independent DecisionProvider contract and the advisory envelope (CP08, CP19-CP23).

Normative boundary (preserved from CRR_NORMATIVE_AMENDMENT_0.1.1 §8 and
CRR_DECISION_AND_ROUTING_SPEC §§19-23): every external intelligence provider sits
behind this bounded interface; provider input is limited to the minimum necessary
context; provider output is parsed, schema-validated, checked against
authoritative facts and hard constraints, recorded with provider/model/version
metadata, and rejected or escalated when inconsistent. No advisory produced here
is a canonical command, and no model output may override a mandatory constraint.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable

from crr.domain.errors import DomainError
from crr.intelligence.errors import (
    OutputRejectedError,
    TaskUnsupportedError,
)


class AdvisoryStatus(StrEnum):
    """Stable status categories of an advisory envelope."""

    PROVIDED = "PROVIDED"  # a model produced a validated advisory
    ABSTAINED = "ABSTAINED"  # the model declined to commit
    UNSUPPORTED_TASK = "UNSUPPORTED_TASK"  # task not supported by provider/model
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"  # runtime absent/disabled/failed
    OUTPUT_REJECTED = "OUTPUT_REJECTED"  # output failed strict validation
    FALLBACK_DETERMINISTIC = "FALLBACK_DETERMINISTIC"  # deterministic path answered
    DISABLED = "DISABLED"  # intelligence subsystem switched off (kill switch)


class AnswerKind(StrEnum):
    """Model-native answer types (Laya semantics preserved, never emulated blindly)."""

    CHOICE = "choice"
    NOUL = "noul"
    SCORE = "score"


@dataclass(frozen=True, slots=True)
class AdvisoryAnswer:
    """One normalized answer.

    Semantics (CP19-CP22): a `noul` answer is the probability of true, never a
    Boolean; a `score` answer is an expected value over an ordinal legend, never a
    physical quantity; `answer_confidence` is the probability of the returned answer
    and is NOT the same field as `confidence`; `act_probability` is a provider-side
    routing hint and is NEVER CRR authorization.
    """

    kind: AnswerKind
    answer_confidence: float | None  # P(returned answer); None = unavailable (not zero)
    confidence: float | None  # provider-reported confidence, distinct field
    choice: str | None = None
    probabilities: dict[str, float] = field(default_factory=dict)
    noul: float | None = None  # P(true) in [0,1]; never coerced to bool
    score: float | None = None  # expected ordinal level; never a quantity
    legend: dict[str, str] = field(default_factory=dict)
    act_probability: float | None = None  # routing hint only; never authorization
    abstained: bool = False
    unbound: bool = False
    prediction_set: tuple[str, ...] = ()
    diagnostics: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.kind is AnswerKind.CHOICE and self.choice is None and not self.abstained:
            raise OutputRejectedError("A non-abstaining choice answer requires a choice value.")
        if self.kind is AnswerKind.NOUL and self.noul is not None:
            if isinstance(self.noul, bool) or not (0.0 <= self.noul <= 1.0):
                raise OutputRejectedError("noul must be a probability in [0, 1], not a Boolean.")
        if self.kind is AnswerKind.SCORE and self.score is not None and self.legend:
            levels = sorted(self.legend.keys())
            lo = float(levels[0])
            hi = float(levels[-1])
            if not (lo - 1e-9 <= self.score <= hi + 1e-9):
                raise OutputRejectedError("score lies outside its ordinal legend.")
        for name, value in self.probabilities.items():
            if not (0.0 <= value <= 1.0):
                raise OutputRejectedError(f"Probability for {name!r} is outside [0, 1].")
        for name in ("answer_confidence", "confidence", "act_probability"):
            value = getattr(self, name)
            if value is not None and not (0.0 <= value <= 1.0):
                raise OutputRejectedError(f"{name} must be a probability in [0, 1].")


@dataclass(frozen=True, slots=True)
class ModelInput:
    """Sanitized, model-native input (CP13-CP18).

    Carries only the minimal task-specific state and typed questions. Must never
    contain tenant IDs, prices, credentials, locations, PII, or the whole database.
    `original_text` is preserved alongside the normalized `state`; source labels,
    claims-vs-verified distinctions, missing fields, conflicts, and language are
    carried explicitly.
    """

    state: str  # normalized minimal state text sent to the model
    original_text: str  # original as received (kept locally for provenance, not sent)
    questions: dict[str, dict[str, Any]]  # model-native typed questions
    language: str = "en"
    source_label: str = "DECLARED"  # DECLARED | REPORTED | ESTIMATE | SYNTHETIC | ...
    claims_vs_verified: str = "UNVERIFIED"  # model must not treat claims as verified
    missing: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    context_budget_tokens: int = 0  # measured real context usage of state+questions
    truncated: bool = False  # True routes the request to review, never silent repair
    injection_scan: dict[str, Any] = field(default_factory=dict)  # G04 provenance

    def __post_init__(self) -> None:
        if not isinstance(self.state, str) or not isinstance(self.questions, dict):
            raise DomainError("Model input requires a string state and question mapping.")
        if self.truncated and not self.diagnostics_truncation_note():
            pass  # truncation is recorded via diagnostics on the envelope, not repaired

    def diagnostics_truncation_note(self) -> bool:
        return True


@dataclass(frozen=True, slots=True)
class AdvisoryRequest:
    """One bounded advisory request.

    `tenant_id` is used ONLY locally for cache keying and audit scoping; it is
    never placed into the model payload (CP13-CP18 minimization).
    """

    request_id: str
    task_id: str
    task_version: int
    model_input: ModelInput
    tenant_id: str  # local-only; stripped before any provider call
    timeout_seconds: float = 5.0

    def model_payload(self) -> dict[str, Any]:
        """The only data a provider may ever receive."""
        return {
            "state": self.model_input.state,
            "questions": self.model_input.questions,
            "language": self.model_input.language,
        }


@dataclass(frozen=True, slots=True)
class RawProviderResponse:
    """Untrusted, provider-native response before normalization."""

    provider_id: str
    model_id: str
    model_revision: str
    answers: dict[str, Any]
    diagnostics: dict[str, Any] = field(default_factory=dict)
    latency_ms: float | None = None


@dataclass(frozen=True, slots=True)
class AdvisoryEnvelope:
    """The stable advisory envelope returned to callers (CP19-CP23).

    Invariants enforced in __post_init__:
    - advisory only: `authorization` is always NONE and human review is always
      required;
    - no invented citations: `source_spans` may only be populated by a provider
      that verifiably returns them (Classic Laya does not);
    - missing diagnostics are `None` (unavailable), never zero;
    - the envelope carries full identity: task, model, provider, revisions, and
      input digest for cache/audit.
    """

    status: AdvisoryStatus
    task_id: str
    task_version: int
    provider_id: str
    model_id: str
    model_revision: str
    answers: dict[str, AdvisoryAnswer]
    authorization: str = "NONE"
    human_review_required: bool = True
    synthetic_labeled: bool = True
    provenance: dict[str, Any] = field(default_factory=dict)
    diagnostics: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    input_digest: str = ""
    latency_ms: float | None = None

    def __post_init__(self) -> None:
        if self.authorization != "NONE":
            raise DomainError("An advisory envelope can never carry authorization.")
        if not self.human_review_required:
            raise DomainError("An advisory envelope must always require human review.")
        if not self.task_id or self.task_version < 1:
            raise DomainError("Advisory envelope requires a task identity and version.")
        spans = self.provenance.get("source_spans")
        if spans is not None and self.provenance.get("span_support") != "VERIFIED":
            raise DomainError("Source spans require a provider with verified span support.")
        for answer in self.answers.values():
            if answer.act_probability is not None and self.authorization != "NONE":
                raise DomainError("act_probability is never an authorization signal.")

    def to_public_dict(self) -> dict[str, Any]:
        """Serializable form; contains no raw prompt text by default."""
        return {
            "status": self.status.value,
            "task_id": self.task_id,
            "task_version": self.task_version,
            "provider_id": self.provider_id,
            "model_id": self.model_id,
            "model_revision": self.model_revision,
            "answers": {
                name: {
                    "kind": a.kind.value,
                    "choice": a.choice,
                    "noul": a.noul,
                    "score": a.score,
                    "legend": dict(a.legend),
                    "probabilities": dict(a.probabilities),
                    "answer_confidence": a.answer_confidence,
                    "confidence": a.confidence,
                    "act_probability": a.act_probability,
                    "abstained": a.abstained,
                    "unbound": a.unbound,
                    "prediction_set": list(a.prediction_set),
                }
                for name, a in self.answers.items()
            },
            "authorization": self.authorization,
            "human_review_required": self.human_review_required,
            "synthetic_labeled": self.synthetic_labeled,
            "provenance": dict(self.provenance),
            "diagnostics": dict(self.diagnostics),
            "input_digest": self.input_digest,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at.isoformat(),
        }


@runtime_checkable
class DecisionProvider(Protocol):
    """The normative bounded provider interface (amendment 0.1.1 §8).

    Implementations MUST explicitly reject unsupported tasks by raising
    TaskUnsupportedError — never emulate absent capabilities. Implementations MUST
    NOT mutate canonical state and MUST treat all inputs as untrusted text.
    """

    provider_id: str
    model_id: str
    model_revision: str

    def supports_task(self, task_id: str, task_version: int) -> bool: ...

    def advise(self, request: AdvisoryRequest) -> RawProviderResponse: ...


def require_supported(provider: DecisionProvider, task_id: str, task_version: int) -> None:
    """Explicit rejection helper: a correctly rejected model/task is a successful
    safety outcome, not a failure to hide."""
    if not provider.supports_task(task_id, task_version):
        raise TaskUnsupportedError(
            f"Provider {provider.provider_id!r} explicitly does not support task "
            f"{task_id!r} v{task_version}."
        )
