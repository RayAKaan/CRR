"""Default registries: synthetic tasks (CP24-CP29) and pinned models (CP06, CP10).

Model IDs are PROPOSED registrations with artifact pins recorded on 2026-12-10
from anonymous public reads (GitHub repo + Hugging Face API). A pin is evidence
of identity, not admission: admission additionally requires the CP06 checks
(weights format, executable-code review, per-artifact license review). The
deterministic fallback is the only model ADMITTED for dev use out of the box.
"""

from __future__ import annotations

from crr.intelligence.models import (
    ArtifactPin,
    ModelKind,
    ModelRegistry,
    ModelSpec,
    ModelStatus,
)
from crr.intelligence.provider import AnswerKind
from crr.intelligence.tasks import RiskClass, TaskLifecycle, TaskRegistry, TaskSpec

ACCESSED_ON = "2026-12-10"

HF = "huggingface.co/convaiinnovations"
GH_REPO = "github.com/NandhaKishorM/laya"
GH_HEAD = "a3f64e75e727179cb1ea330ccc73d1ce7325c174"
GH_NOTE = f"{GH_REPO} @ {GH_HEAD} (main HEAD on {ACCESSED_ON}, release v0.6.0)"

ALL_TASKS = (
    "material-classification",
    "origin-classification",
    "condition-classification",
    "demand-intent",
    "capability-intent",
    "evidence-triage",
    "exception-priority",
    "compatibility-advisory",
    # MD018 G05 generative discovery tasks (declared on model specs so routing
    # can admit them; they are advisory-only and always synthetic-labeled)
    "discovery-focus",
    "inverse-discovery",
    "blocker-diagnosis",
)


def _hf_pin(repo: str, revision: str, license_id: str = "apache-2.0") -> ArtifactPin:
    return ArtifactPin(
        source_repo=f"{HF}/{repo}",
        revision=revision,
        license_id=license_id,
        license_evidence=(
            f"HF model card license field, observed {ACCESSED_ON}; Apache-2.0 is "
            "evidence, not a substitute for per-artifact rights review"
        ),
        backend="unverified-local",
        precision="unverified",
        weight_format="safetensors",
        executable_code_reviewed=False,
        accessed_on=ACCESSED_ON,
    )


def build_task_registry() -> TaskRegistry:
    """The initial synthetic task families (CP24-CP29), registered as DRAFT.

    Boundaries: exact quantities/prices are deterministic-only; no machinery/
    permits/readiness inference; evidence triage never makes verification
    determinations; exceptions are never auto-resolved; compatibility stays a
    high-risk advisory with deterministic calculation authoritative.
    """
    registry = TaskRegistry()
    specs = [
        TaskSpec(
            task_id="material-classification",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "Classify declared material text into polymer/metal/paper-cardboard "
                "(synthetic dev task)."
            ),
            risk_class=RiskClass.LOW,
            language="en",
            input_fields=("state_text",),
            output_schema={"material_class": AnswerKind.CHOICE},
            candidate_vocabulary="material_classification",
            deterministic_authority=(
                "canonical material classification remains the recorded registry "
                "value; unknown blocks"
            ),
        ),
        TaskSpec(
            task_id="origin-classification",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description="Classify declared origin (industrial/post-consumer/mixed) from text only.",
            risk_class=RiskClass.LOW,
            language="en",
            input_fields=("state_text",),
            output_schema={"origin": AnswerKind.CHOICE},
            candidate_vocabulary="origin_classification",
            deterministic_authority=("declared origin field; unknown mandatory info still blocks"),
        ),
        TaskSpec(
            task_id="condition-classification",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description="Classify declared condition; never a verification determination.",
            risk_class=RiskClass.LOW,
            language="en",
            input_fields=("state_text",),
            output_schema={"condition": AnswerKind.CHOICE},
            candidate_vocabulary="condition_classification",
            deterministic_authority="verification records only via the verification workflow",
        ),
        TaskSpec(
            task_id="demand-intent",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "Interpret demand intent (buy/sell/transform/unclear); exact "
                "quantities and prices are parsed deterministically only."
            ),
            risk_class=RiskClass.LOW,
            language="en",
            input_fields=("state_text",),
            output_schema={"intent": AnswerKind.CHOICE},
            candidate_vocabulary="demand_intent",
            deterministic_authority=(
                "exact quantities/tolerances/prices come from deterministic parsing"
            ),
        ),
        TaskSpec(
            task_id="capability-intent",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "Interpret stated capability text; never infer machinery, capacity, "
                "permits or readiness."
            ),
            risk_class=RiskClass.LOW,
            language="en",
            input_fields=("state_text",),
            output_schema={"intent": AnswerKind.CHOICE},
            candidate_vocabulary="capability_intent",
            deterministic_authority="capability registry and deterministic feasibility checks",
        ),
        TaskSpec(
            task_id="evidence-triage",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "Triage evidence text for a reviewer queue; NEVER a verification determination."
            ),
            risk_class=RiskClass.HIGH,
            language="en",
            input_fields=("state_text", "claim_text"),
            output_schema={"triage": AnswerKind.CHOICE, "needs_human": AnswerKind.NOUL},
            candidate_vocabulary="evidence_triage",
            deterministic_authority=(
                "verification determinations only through the verification workflow"
            ),
        ),
        TaskSpec(
            task_id="exception-priority",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description="Prioritize exceptions for human review; NEVER auto-resolve.",
            risk_class=RiskClass.HIGH,
            language="en",
            input_fields=("state_text",),
            output_schema={"priority": AnswerKind.CHOICE},
            candidate_vocabulary="exception_priority",
            deterministic_authority="exception resolution remains a human/founder decision",
        ),
        TaskSpec(
            task_id="compatibility-advisory",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "High-risk qualitative compatibility advisory only; deterministic "
                "compatibility calculation remains authoritative."
            ),
            risk_class=RiskClass.HIGH,
            language="en",
            input_fields=("state_text",),
            output_schema={"compatibility": AnswerKind.CHOICE},
            candidate_vocabulary="compatibility_advisory",
            deterministic_authority=(
                "deterministic compatibility calculation (archived Classic-EN "
                "accuracy on this task: 25%)"
            ),
        ),
        TaskSpec(
            task_id="discovery-focus",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "MD018 G05: propose a discovery focus for an objective text. Advisory "
                "only; the deterministic loop's coverage disclosure stays authoritative."
            ),
            risk_class=RiskClass.LOW,
            language="en",
            input_fields=("state_text",),
            output_schema={"focus": AnswerKind.CHOICE},
            candidate_vocabulary="discovery_focus",
            deterministic_authority=(
                "deterministic bounded search and its coverage disclosure; "
                "speculative never marked feasible"
            ),
        ),
        TaskSpec(
            task_id="inverse-discovery",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "MD018 G05: given a desired output, name feedstock families that could "
                "produce it. Advisory only; deterministic transformation matching is "
                "authoritative and unknown blocks."
            ),
            risk_class=RiskClass.HIGH,
            language="en",
            input_fields=("state_text",),
            output_schema={"feedstock": AnswerKind.CHOICE},
            candidate_vocabulary="inverse_material",
            deterministic_authority=(
                "deterministic transformation feasibility; missing mandatory "
                "information still blocks"
            ),
        ),
        TaskSpec(
            task_id="blocker-diagnosis",
            version=1,
            lifecycle=TaskLifecycle.DRAFT,
            description=(
                "MD018 G05: classify an unresolved blocker for the investigation plan. "
                "Advisory only; gap assessments (G03) remain authoritative."
            ),
            risk_class=RiskClass.HIGH,
            language="en",
            input_fields=("state_text",),
            output_schema={"blocker": AnswerKind.CHOICE},
            candidate_vocabulary="blocker_type",
            deterministic_authority=(
                "G03 gap assessment and deterministic blocker classification"
            ),
        ),
    ]
    for spec in specs:
        registry.register(spec)
    return registry


def build_model_registry() -> ModelRegistry:
    """Proposed model IDs with CP06 pins recorded 2026-12-10 (access date)."""
    registry = ModelRegistry()
    all_tasks = frozenset(ALL_TASKS)
    registry.register(
        ModelSpec(
            model_id="deterministic-fallback",
            version=1,
            kind=ModelKind.DETERMINISTIC_FALLBACK,
            status=ModelStatus.ADMITTED_DEV,
            provider_id="deterministic-fallback",
            supported_tasks=all_tasks,
            languages=frozenset({"en", "ar", "multi"}),
            artifact=ArtifactPin(
                source_repo="crr:intelligence/adapters/deterministic.py",
                revision="crr-intelligence-0.1",
                license_id="CRR-internal",
                license_evidence="CRR repository license",
                weight_format="safetensors",
                executable_code_reviewed=True,
                accessed_on=ACCESSED_ON,
            ),
            calibration_status="NOT_APPLICABLE_DETERMINISTIC",
            notes="Rule-based; no model runtime; always available; advisory only.",
        )
    )
    registry.register(
        ModelSpec(
            model_id="laya-classic-english",
            version=1,
            kind=ModelKind.LAYA_CLASSIC_ENGLISH,
            status=ModelStatus.PROPOSED,  # initial dev candidate only; not irrevocable
            provider_id="laya-local",
            supported_tasks=all_tasks,
            languages=frozenset({"en"}),
            artifact=_hf_pin("laya", "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5"),
            notes=(
                f"Initial dev candidate. HF main revision recorded {ACCESSED_ON}; "
                f"upstream {GH_NOTE} moves and must NOT be assumed to match the "
                "archived benchmarked checkpoint."
            ),
        )
    )
    registry.register(
        ModelSpec(
            model_id="laya-classic-multilingual",
            version=1,
            kind=ModelKind.LAYA_CLASSIC_MULTILINGUAL,
            status=ModelStatus.PROPOSED,
            provider_id="laya-local",
            supported_tasks=all_tasks,
            languages=frozenset({"multi"}),
            artifact=_hf_pin("laya-multilingual", "d271d5625fc09acfb6e28398584275fdbec9134f"),
            notes=f"Multilingual Classic. HF revision recorded {ACCESSED_ON}; Arabic unverified.",
        )
    )
    registry.register(
        ModelSpec(
            model_id="laya-typed-decisions",
            version=1,
            kind=ModelKind.LAYA_TYPED_DECISIONS,
            status=ModelStatus.PROPOSED,
            provider_id="laya-local",
            supported_tasks=all_tasks,
            languages=frozenset({"multi"}),
            artifact=_hf_pin("laya-typed-decisions", "4d97aac55f30519d9a992818523e81cd33eedc94"),
            notes=f"Typed-decisions checkpoint. HF revision recorded {ACCESSED_ON}.",
        )
    )
    registry.register(
        ModelSpec(
            model_id="laya-vega-0.8b",
            version=1,
            kind=ModelKind.LAYA_VEGA_0_8B,
            status=ModelStatus.PROPOSED,
            provider_id="laya-local",
            supported_tasks=all_tasks,
            languages=frozenset({"multi"}),
            artifact=ArtifactPin(
                source_repo=f"{HF} (vega 0.8B reader config; pin per-artifact before use)",
                revision="UNPINNED",
                license_id="apache-2.0",
                license_evidence=f"Upstream declaration observed {ACCESSED_ON}; review outstanding",
                accessed_on=ACCESSED_ON,
            ),
            notes=(
                "Vega capabilities are NOT attributed to Classic checkpoints; archived "
                "0.8B accuracy 27.1252% is weak — dev only."
            ),
        )
    )
    registry.register(
        ModelSpec(
            model_id="laya-vega-4b",
            version=1,
            kind=ModelKind.LAYA_VEGA_4B,
            status=ModelStatus.PROPOSED,
            provider_id="laya-local",
            supported_tasks=all_tasks,
            languages=frozenset({"multi"}),
            artifact=ArtifactPin(
                source_repo=f"{HF} (vega 4B reader config; pin per-artifact before use)",
                revision="UNPINNED",
                license_id="apache-2.0",
                license_evidence=f"Upstream declaration observed {ACCESSED_ON}; review outstanding",
                accessed_on=ACCESSED_ON,
            ),
            notes="Archived 4B accuracy 46.3067% — dev only; Vega ≠ Classic.",
        )
    )
    registry.register(
        ModelSpec(
            model_id="typesafe-jev-hosted",
            version=1,
            kind=ModelKind.TYPESAFE_JEV_HOSTED,
            status=ModelStatus.PROPOSED,
            provider_id="typesafe-jev-hosted",
            # hosted Jev requires a separately qualified adapter; unapproved hosted
            # inference is out of scope (GOV-013-SF-01)
            supported_tasks=frozenset(),
            languages=frozenset({"multi"}),
            artifact=None,
            notes=(
                "Hosted TypeSafe Jev is out of scope for this phase; would need a "
                "separately qualified adapter, rights and data-processing review."
            ),
        )
    )
    registry.register(
        ModelSpec(
            model_id="custom-finetuned",
            version=1,
            kind=ModelKind.CUSTOM_FINETUNED,
            status=ModelStatus.PROPOSED,
            provider_id="laya-local",
            supported_tasks=all_tasks,
            languages=frozenset({"en"}),
            artifact=None,  # admitted only via CP37-CP41 champion/challenger checks
            notes=(
                "Placeholder for a future CRR fine-tuned checkpoint admitted through "
                "the same adapter with compatibility checks."
            ),
        )
    )
    return registry
