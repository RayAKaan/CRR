"""MD018 Genesis deterministic domain service.

Config A (deterministic) implementation of the discovery loop and the
economically directed investigation policy:

1. compile a validated objective (perspective, scope, horizon, currency,
   baseline, hard constraints, search bounds, budgets, knowledge revision);
2. establish the supported deterministic baseline via CRR Core assessment;
3. generate bounded hypotheses from the tenant capability graph (no model
   claims; Jev generative steps slot in only through the existing advise
   contract when actually qualified);
4. evaluate every hypothesis through CRR Core and classify SUPPORTED /
   REJECTED / UNRESOLVED with attributable blockers;
5. emit an OpportunityProgramme, a DecisionReceipt slot and a LearningEpisode;
6. rank investigation actions by a *declared* lower bound on net
   value-of-information minus cost — probabilities are never invented; where
   no scenario bound is supplied the policy abstains (STOP).

Budget reservations are atomic (row-locked), idempotent per key, and
fail-closed: reserved + consumed may never exceed total.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from crr.capability_model import Capability
from crr.demand_model import Demand
from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    assess_resource_first,
)
from crr.domain.errors import DomainError
from crr.genesis_model import (
    BudgetReservation,
    DiscoverySession,
    InvestigationAction,
    InvestigationBudget,
    LearningEpisode,
    OpportunityHypothesis,
    OpportunityProgramme,
    ValueRecord,
)
from crr.knowledge import knowledge_revision
from crr.models import ResourceState
from crr.reservation_api import _domain as _domain_reservation
from crr.reservation_model import Reservation as ReservationRecord
from crr.routing_api import (
    _domain_capability,
    _domain_demand,
    _domain_state,
    _domain_transformation,
)
from crr.transformation_model import Transformation

GENESIS_PROVENANCE = {
    "source_type": "CRR_GENESIS_DETERMINISTIC",
    "config": "A_DETERMINISTIC",
    "note": "deterministic discovery loop; no model inference claimed",
}

# MD018-FINAL-CLOSURE FC02: the eight user-facing discovery modes. A session is
# created in exactly one mode; the mode governs which operations are permitted
# and how results are labeled. Modes are validated fail-closed.
SESSION_MODES = (
    "EXPLORE",      # forward discovery: hypotheses from resources/capabilities
    "EXPLOIT",      # forward + inverse discovery with routing/optimization emphasis
    "INVESTIGATE",  # economically directed investigation (EVSI/VOI, justified stop)
    "COMPARE",      # Genesis vs declared fixed policy on the SAME declared model
    "PLAN",         # investigation/portfolio planning only; explicit STOP allowed
    "SIMULATE",     # synthetic-labeled scenario simulation; never labeled EVSI
    "REVIEW",       # read-only review of hypotheses/episodes; never mutates
    "LEARN",        # permission-gated learning episode emission
)

# Persistent resumable lifecycle: ACTIVE <-> PAUSED, terminal COMPLETED/STOPPED.
SESSION_STATUSES = ("ACTIVE", "PAUSED", "COMPLETED", "STOPPED")

MODE_REQUIRES_LEARNING_PERMISSION = {"LEARN"}
MODE_READ_ONLY = {"REVIEW"}
MODE_SYNTHETIC_LABELED = {"SIMULATE", "COMPARE"}

# FC-L04: Mode aliases — user-facing mode names mapped to canonical internal modes.
# ASK → EXPLORE, DISCOVER → EXPLORE, DEEP → EXPLOIT, INVESTIGATE → INVESTIGATE,
# SIMULATE → SIMULATE, OPTIMIZE → COMPARE, MONITOR → PLAN, LEARN → LEARN.
MODE_ALIASES = {
    "ASK": "EXPLORE",
    "DISCOVER": "EXPLORE",
    "DEEP": "EXPLOIT",
    "EXPLOIT": "EXPLOIT",
    "INVESTIGATE": "INVESTIGATE",
    "SIMULATE": "SIMULATE",
    "OPTIMIZE": "COMPARE",
    "COMPARE": "COMPARE",
    "MONITOR": "PLAN",
    "PLAN": "PLAN",
    "REVIEW": "REVIEW",
    "LEARN": "LEARN",
}

MODE_DISPLAY_NAMES = {
    "ASK": "Ask (bounded industrial question using available evidence)",
    "DISCOVER": "Discover (generate and evaluate new industrial possibilities)",
    "DEEP": "Deep (additional bounded refinement and investigation planning)",
    "INVESTIGATE": "Investigate (evaluate and advance a specific unresolved opportunity)",
    "SIMULATE": "Simulate (compare explicitly hypothetical scenarios)",
    "OPTIMIZE": "Optimize (defined objective subject to applicable constraints)",
    "MONITOR": "Monitor (establish/evaluate a permitted standing objective)",
    "LEARN": "Learn (inspect or execute authorized learning workflows)",
}


def normalize_session_mode(mode: Any) -> str:
    """Normalize a user-facing mode to its canonical internal mode.

    Accepts both canonical names (EXPLORE, etc.) and user-facing aliases
    (ASK, DISCOVER, DEEP, INVESTIGATE, SIMULATE, OPTIMIZE, MONITOR, LEARN).
    Fail-closed: anything else is rejected.
    """
    if not isinstance(mode, str):
        raise GenesisError(
            f"Unknown session mode {mode!r}; allowed modes: {sorted(SESSION_MODES)}."
        )
    normalized = MODE_ALIASES.get(mode.upper(), mode.upper())
    if normalized not in SESSION_MODES:
        raise GenesisError(
            f"Unknown session mode {mode!r}; allowed modes: {sorted(SESSION_MODES)}."
        )
    return normalized


def validate_session_mode(mode: Any) -> str:
    """Fail-closed validation of a user mode; anything else is rejected.

    Accepts both canonical names and user-facing aliases (see MODE_ALIASES).
    Returns the canonical internal mode name.
    """
    return normalize_session_mode(mode)


def validate_session_status_transition(old: str, new: str) -> None:
    """Resumable state machine: ACTIVE<->PAUSED; STOPPED/COMPLETED are terminal."""
    allowed = {
        ("ACTIVE", "PAUSED"),
        ("PAUSED", "ACTIVE"),
        ("ACTIVE", "STOPPED"),
        ("PAUSED", "STOPPED"),
        ("ACTIVE", "COMPLETED"),
        ("PAUSED", "COMPLETED"),
    }
    if (old, new) not in allowed:
        raise GenesisError(f"Illegal session status transition {old} -> {new}.")

MAX_DEFAULT_SOURCES = 25
MAX_DEFAULT_HYPOTHESES = 200


class GenesisError(DomainError):
    """Fail-closed Genesis domain error."""


@dataclass(frozen=True)
class DiscoveryBounds:
    max_sources: int = MAX_DEFAULT_SOURCES
    max_demands: int = 50
    max_capabilities: int = 50
    max_transformations: int = 50
    max_depth: int = 2
    max_hypotheses: int = MAX_DEFAULT_HYPOTHESES
    max_returned: int = 50

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> DiscoveryBounds:
        def _int(key: str, default: int, lo: int, hi: int) -> int:
            try:
                value = int(raw.get(key, default))
            except (TypeError, ValueError):
                raise GenesisError(f"bounds.{key} must be an integer.") from None
            if not lo <= value <= hi:
                raise GenesisError(f"bounds.{key} must be within [{lo}, {hi}].")
            return value

        return cls(
            max_sources=_int("max_sources", MAX_DEFAULT_SOURCES, 1, 500),
            max_demands=_int("max_demands", 50, 1, 500),
            max_capabilities=_int("max_capabilities", 50, 1, 500),
            max_transformations=_int("max_transformations", 50, 1, 500),
            max_depth=_int("max_depth", 2, 1, 4),
            max_hypotheses=_int("max_hypotheses", MAX_DEFAULT_HYPOTHESES, 1, 2000),
            max_returned=_int("max_returned", 50, 1, 500),
        )

    def limits(self) -> AssessmentLimits:
        return AssessmentLimits(
            max_depth=self.max_depth,
            max_demands=self.max_demands,
            max_sources=self.max_sources,
            max_capabilities=self.max_capabilities,
            max_transformations=self.max_transformations,
            max_evaluated_routes=self.max_hypotheses,
            max_returned=self.max_returned,
        )


def compile_objective(
    *,
    objective_text: str,
    economic_perspective: str,
    currency: str,
    time_horizon_days: int,
    scope: dict[str, Any],
    hard_constraints: dict[str, Any],
    bounds: dict[str, Any],
    investigation_budget: dict[str, Any],
) -> dict[str, Any]:
    """Validate and normalize an industrial objective into a compilable spec."""
    text = (objective_text or "").strip()
    if not text:
        raise GenesisError("objective_text is required.")
    if economic_perspective not in ("BUYER", "SUPPLIER"):
        raise GenesisError("economic_perspective must be BUYER or SUPPLIER.")
    cur = (currency or "").strip().upper()
    if len(cur) != 3 or not cur.isalpha():
        raise GenesisError("currency must be a 3-letter code.")
    if not isinstance(time_horizon_days, int) or not 1 <= time_horizon_days <= 3650:
        raise GenesisError("time_horizon_days must be an integer in [1, 3650].")
    DiscoveryBounds.from_dict(bounds or {})
    budget_total = (investigation_budget or {}).get("total_amount")
    if budget_total is not None:
        parse_amount(budget_total, "investigation_budget.total_amount")
    return {
        "objective_text": text,
        "economic_perspective": economic_perspective,
        "currency": cur,
        "time_horizon_days": time_horizon_days,
        "scope": scope or {},
        "hard_constraints": hard_constraints or {},
        "bounds": bounds or {},
        "investigation_budget": investigation_budget or {},
        "knowledge_revision": knowledge_revision(),
        "compiled_at": datetime.now(UTC).isoformat(),
        "compiler": "CRR_OBJECTIVE_COMPILER_V1",
    }


def parse_amount(value: Any, field_name: str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise GenesisError(f"{field_name} is not a valid decimal amount.") from None
    if amount < 0:
        raise GenesisError(f"{field_name} must be non-negative.") from None
    return amount


def _load_inputs(
    db: Session, org: str, bounds: DiscoveryBounds
) -> tuple[list, list, list, list, list, int]:
    states = db.scalars(
        select(ResourceState)
        .where(ResourceState.organization_id == org)
        .order_by(ResourceState.id)
        .limit(bounds.max_sources)
    ).all()
    available_states = db.scalar(
        select(func.count()).select_from(ResourceState).where(ResourceState.organization_id == org)
    )
    demand_rows = db.scalars(
        select(Demand)
        .where(Demand.organization_id == org, Demand.status == "ACTIVE")
        .order_by(Demand.id)
        .limit(bounds.max_demands)
    ).all()
    available_demands = db.scalar(
        select(func.count())
        .select_from(Demand)
        .where(Demand.organization_id == org, Demand.status == "ACTIVE")
    )
    caps = db.scalars(
        select(Capability)
        .where(Capability.organization_id == org)
        .order_by(Capability.id)
        .limit(bounds.max_capabilities)
    ).all()
    trans = db.scalars(
        select(Transformation)
        .where(Transformation.organization_id == org)
        .order_by(Transformation.id)
        .limit(bounds.max_transformations)
    ).all()
    reservations = db.scalars(
        select(ReservationRecord).where(ReservationRecord.organization_id == org)
    ).all()
    return (
        [_domain_state(s) for s in states],
        [_domain_demand(d) for d in demand_rows],
        [_domain_capability(c) for c in caps],
        [_domain_transformation(t) for t in trans],
        [_domain_reservation(r) for r in reservations],
        int(available_states or 0) + int(available_demands or 0),
    )


def run_discovery(
    db: Session,
    *,
    session_row: DiscoverySession,
    registry,
    now: datetime,
    intelligence_service: Any = None,
) -> dict[str, Any]:
    """Execute the deterministic discovery loop for one session.

    Returns the programme summary. Persists hypotheses, programme, learning
    episode and value records; updates the session state and coverage
    disclosure. Never marks a speculative pathway as physically feasible.

    If ``intelligence_service`` is provided it is used for the generative
    discovery layer; otherwise the default service (singleton) is used.
    """
    org = session_row.organization_id
    bounds = DiscoveryBounds.from_dict(session_row.bounds or {})
    objective = session_row.objective or {}
    perspective = EconomicPerspectiveChoice(objective.get("economic_perspective", "BUYER"))
    currency = objective.get("currency", "SAR")
    economics = EconomicAssumptions(currency=currency, perspective=perspective)

    states, demands, caps, trans, reservations, records_available = _load_inputs(db, org, bounds)
    limits = bounds.limits()

    hypotheses: list[OpportunityHypothesis] = []
    ranked: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    evaluated = 0

    for source in states:
        if evaluated >= bounds.max_hypotheses:
            break
        result = assess_resource_first(
            source=source,
            demands=demands,
            capabilities=caps,
            transformations=trans,
            reservations=[r for r in reservations if r.resource_state_id == source.id],
            unit_registry=registry,
            limits=limits,
            economics=economics,
            now=now,
        )
        for item in result.candidates:
            if evaluated >= bounds.max_hypotheses:
                break
            evaluated += 1
            cand = item.candidate
            blockers = [
                {"category": b.category, "code": b.code, "message": b.message}
                for b in item.blockers
            ]
            unknowns = list(item.mandatory_unknowns)
            if unknowns:
                status = "UNRESOLVED"
            elif not blockers:
                # feasible route through Core; rank only orders supported
                # hypotheses — missing economics does not make a route infeasible
                status = "SUPPORTED"
            else:
                status = "REJECTED"
            hyp = OpportunityHypothesis(
                id=f"hyp_{session_row.id}_{evaluated:04d}",
                organization_id=org,
                session_id=session_row.id,
                hypothesis_kind=item.route_kind,
                subject={
                    "candidate_id": cand.id,
                    "source_resource_state_id": cand.source_resource_state_id,
                    "target_demand_id": cand.target_demand_id,
                    "legs": [
                        {
                            "kind": leg.kind,
                            "object_id": leg.object_id,
                            "input_state_type": leg.input_state_type,
                            "output_state_type": leg.output_state_type,
                        }
                        for leg in cand.legs
                    ],
                },
                status=status,
                evaluation={
                    "rank": item.rank,
                    "route_kind": item.route_kind,
                    "truncated": result.truncated,
                    "economics_status": (
                        item.economics.status.value if item.economics else "NOT_COMPUTED"
                    ),
                },
                blockers=blockers,
                provenance={**GENESIS_PROVENANCE, "knowledge_revision": knowledge_revision()},
                created_at=now,
            )
            hypotheses.append(hyp)
            entry = {
                "hypothesis_id": hyp.id,
                "candidate_id": cand.id,
                "status": status,
                "rank": item.rank,
                "blockers": blockers,
                "mandatory_unknowns": unknowns,
            }
            if status == "SUPPORTED":
                ranked.append(entry)
            elif status == "UNRESOLVED":
                unresolved.append(entry)
            else:
                rejected.append(entry)

    ranked.sort(key=lambda e: (e["rank"] is None, e["rank"] or 0))
    coverage = {
        "records_available_for_consideration": records_available,
        "sources_evaluated": len(states),
        "hypotheses_evaluated": evaluated,
        "hypotheses_bound": bounds.max_hypotheses,
        "truncated": evaluated >= bounds.max_hypotheses,
        "search_bounds": {
            "max_depth": bounds.max_depth,
            "max_sources": bounds.max_sources,
            "max_demands": bounds.max_demands,
        },
        "disclosure": "Search coverage is bounded and disclosed; completeness is NOT claimed.",
        "knowledge_revision": knowledge_revision(),
    }

    programme = OpportunityProgramme(
        id=f"prog_{session_row.id}",
        organization_id=org,
        session_id=session_row.id,
        ranked_opportunities=ranked,
        rejected=rejected,
        unresolved=unresolved,
        coverage_disclosure=coverage,
        status="DRAFT",
        provenance={**GENESIS_PROVENANCE, "session_objective": objective.get("objective_text", "")},
        created_at=now,
    )
    episode = LearningEpisode(
        id=f"ep_{session_row.id}",
        organization_id=org,
        session_id=session_row.id,
        initial_state={"objective": objective, "bounds": session_row.bounds},
        actions=[],
        costs={"currency": currency, "consumed": "0"},
        outcome={
            "supported": len(ranked),
            "rejected": len(rejected),
            "unresolved": len(unresolved),
        },
        stopping_reason="DISCOVERY_BOUND_REACHED" if coverage["truncated"] else "COMPLETED",
        rejected_alternatives=rejected,
        reuse_permissions={"share_cross_tenant": False, "training_use": False},
        provenance=GENESIS_PROVENANCE,
        created_at=now,
    )
    value = ValueRecord(
        id=f"val_{session_row.id}",
        organization_id=org,
        opportunity_ref={"session_id": session_row.id, "programme_id": programme.id},
        stage="IDENTIFIED" if ranked else "CONDITIONAL",
        amount="0",
        currency=currency,
        baseline={"type": "deterministic_core_assessment", "perspective": perspective.value},
        time_horizon_days=int(objective.get("time_horizon_days", 90)),
        provenance=GENESIS_PROVENANCE,
        created_at=now,
    )
    db.add(programme)
    db.add(episode)
    db.add(value)
    db.add_all(hypotheses)
    session_row.state = {
        **(session_row.state or {}),
        "last_run_at": now.isoformat(),
        "hypotheses_evaluated": evaluated,
        "programme_id": programme.id,
        "episode_id": episode.id,
    }
    session_row.coverage_disclosure = coverage
    session_row.status = "COMPLETED"
    session_row.updated_at = now
    db.flush()
    qual = attach_qualification_intelligence(
        db, org=org, session_row=session_row, programme=programme, registry=registry, now=now
    )
    db.flush()
    # MD018 G05: generative discovery layer (explicit activation only; advisory;
    # fails closed without an inference budget; deterministic result unchanged)
    generative = None
    from crr.genesis_generative import attach_generative_intelligence, generative_enabled

    if generative_enabled(session_row):
        from crr.intelligence.service import default_service

        generative = attach_generative_intelligence(
            db,
            org=org,
            session_row=session_row,
            programme=programme,
            registry=registry,
            service=intelligence_service or default_service(),
            now=now,
        )
        db.flush()
    return {
        "qualification": qual,
        "generative": generative,
        "session_id": session_row.id,
        "programme_id": programme.id,
        "episode_id": episode.id,
        "value_record_id": value.id,
        "supported": len(ranked),
        "rejected": len(rejected),
        "unresolved": len(unresolved),
        "coverage": coverage,
    }


# ---------------------------------------------------------------------------
# MD018 G02/G03 integration: qualification intelligence inside the loop
# ---------------------------------------------------------------------------


def attach_qualification_intelligence(
    db: Session,
    *,
    org: str,
    session_row: DiscoverySession,
    programme: OpportunityProgramme,
    registry,
    now: datetime,
) -> dict[str, Any]:
    """Attach requirement-level qualification assessments to a discovery run.

    Loads tenant APPLICATION knowledge and evidence, evaluates requirements per
    supported hypothesis, persists attributable gap assessments, registers
    knowledge-change dependencies, and records candidate investigation actions.
    Unqualified knowledge never authorizes mandatory requirements; derived
    assessments never mutate canonical records.
    """
    from crr.knowledge import knowledge_revision as kr
    from crr.knowledge_model import EvidenceRecord, KnowledgeEntry
    from crr.qualification_service import assess_gap

    applications = db.scalars(
        select(KnowledgeEntry).where(
            KnowledgeEntry.organization_id == org, KnowledgeEntry.kind == "APPLICATION"
        )
    ).all()
    materials = db.scalars(
        select(KnowledgeEntry).where(
            KnowledgeEntry.organization_id == org, KnowledgeEntry.kind == "MATERIAL"
        )
    ).all()
    evidence = db.scalars(select(EvidenceRecord).where(EvidenceRecord.organization_id == org)).all()
    authoritative_apps = [a for a in applications if a.state == "QUALIFIED_WITHIN_SCOPE"]
    requirements: list[dict[str, Any]] = []
    for app in authoritative_apps:
        requirements.extend((app.content or {}).get("requirements") or [])
    assessments = []
    supported = (programme.ranked_opportunities or [])[:10]
    for entry in supported:
        hyp_id = entry.get("hypothesis_id")
        gap = assess_gap(
            db,
            org=org,
            session_id=session_row.id,
            proposed_scope={
                "application": (authoritative_apps[0].entry_id if authoritative_apps else None),
                "note": "derived from discovery hypothesis " + str(hyp_id),
            },
            requirements=requirements,
            evidence=evidence,
            registry=registry,
            knowledge_revision=kr(),
            hypothesis_id=hyp_id,
        )
        assessments.append(
            {
                "hypothesis_id": hyp_id,
                "gap_id": gap.id,
                "actions": len(gap.investigation_actions),
                "suppressed_redundant": len(gap.suppressed_redundant),
            }
        )
    # knowledge-change impact: hypotheses depend on the material knowledge used
    from crr.knowledge_service import register_dependency

    for mat in materials:
        for entry in supported[:10]:
            register_dependency(
                db,
                record_id=mat.record_id,
                revision=mat.revision,
                object_type="HYPOTHESIS",
                object_id=str(entry.get("hypothesis_id")),
                now=now,
            )
    session_row.state = {
        **(session_row.state or {}),
        "qualification_assessments": assessments,
        "authoritative_application_requirements": len(requirements),
    }
    return {"assessments": assessments, "requirements_evaluated": len(requirements)}


# ---------------------------------------------------------------------------
# Package 06: economically directed investigation policy (deterministic)
# ---------------------------------------------------------------------------

ACTION_CATALOG: dict[str, dict[str, Any]] = {
    "DETERMINISTIC_SEARCH": {"default_cost": "0", "authority": "PLATFORM"},
    "OPTIMIZATION": {"default_cost": "0", "authority": "PLATFORM"},
    "RETRIEVAL": {"default_cost": "5", "authority": "PLATFORM"},
    "DOCUMENT_COMPARISON": {"default_cost": "10", "authority": "PLATFORM"},
    "HUMAN_CLARIFICATION": {"default_cost": "20", "authority": "HUMAN_REQUIRED"},
    "EXPERT_REVIEW": {"default_cost": "100", "authority": "HUMAN_REQUIRED"},
    "LAB_QUALIFICATION_PROPOSAL": {"default_cost": "500", "authority": "HUMAN_REQUIRED"},
    "PROCESSING_TRIAL_PROPOSAL": {"default_cost": "2000", "authority": "HUMAN_REQUIRED"},
    "STOP": {"default_cost": "0", "authority": "PLATFORM"},
}


@dataclass(frozen=True)
class ScenarioBound:
    """A caller-declared scenario bound on decision value. No probability is
    invented: value_of_info uses the conservative (minimum) bound."""

    label: str
    decision_value_after: str
    decision_value_before: str


@dataclass
class PlannedAction:
    action_type: str
    cost: Decimal
    currency: str
    net_value_lower_bound: Decimal
    authority: str
    rationale: str


def plan_investigations(
    *,
    candidate_actions: Sequence[str],
    scenarios: Sequence[ScenarioBound],
    currency: str,
    remaining_budget: Decimal,
) -> list[PlannedAction]:
    """Rank actions by a declared lower bound on net investigation value.

    net_value = min over scenarios(value_after - value_before) - cost.
    With no supplied scenario bounds the policy abstains and returns [STOP]:
    numerical confidence is never fabricated.
    """
    for action_type in candidate_actions:
        if action_type != "STOP" and action_type not in ACTION_CATALOG:
            raise GenesisError(f"unknown investigation action: {action_type}")
    if not scenarios:
        return [
            PlannedAction(
                action_type="STOP",
                cost=Decimal("0"),
                currency=currency,
                net_value_lower_bound=Decimal("0"),
                authority="PLATFORM",
                rationale=(
                    "No declared scenario bounds: value of information cannot be "
                    "supported; policy abstains rather than inventing confidence."
                ),
            )
        ]
    planned: list[PlannedAction] = []
    for action_type in candidate_actions:
        if action_type == "STOP":
            continue  # STOP is a terminal action, never value-ranked
        spec = ACTION_CATALOG.get(action_type)
        if spec is None:
            raise GenesisError(f"unknown investigation action: {action_type}")
        cost = Decimal(str(spec["default_cost"]))
        if cost > remaining_budget:
            planned.append(
                PlannedAction(
                    action_type=action_type,
                    cost=cost,
                    currency=currency,
                    net_value_lower_bound=Decimal("-1"),
                    authority=spec["authority"],
                    rationale="Cost exceeds remaining budget; not affordable now.",
                )
            )
            continue
        deltas = []
        for sc in scenarios:
            after = parse_amount(sc.decision_value_after, "scenario.decision_value_after")
            before = parse_amount(sc.decision_value_before, "scenario.decision_value_before")
            deltas.append(after - before)
        lower = min(deltas) if deltas else Decimal("0")
        net = lower - cost
        planned.append(
            PlannedAction(
                action_type=action_type,
                cost=cost,
                currency=currency,
                net_value_lower_bound=net,
                authority=spec["authority"],
                rationale=(
                    f"EVSI-style lower bound = min scenario delta ({lower}) "
                    f"- cost ({cost}) = {net}; conservative bound, no invented probabilities."
                ),
            )
        )
    planned.sort(key=lambda a: a.net_value_lower_bound, reverse=True)
    if not planned or all(a.net_value_lower_bound <= 0 for a in planned):
        planned.append(
            PlannedAction(
                action_type="STOP",
                cost=Decimal("0"),
                currency=currency,
                net_value_lower_bound=Decimal("0"),
                authority="PLATFORM",
                rationale=(
                    "No action has a positive declared net-value lower bound; "
                    "economic early stopping."
                ),
            )
        )
    return planned


# ---------------------------------------------------------------------------
# Budgets: atomic, idempotent, fail-closed reservations
# ---------------------------------------------------------------------------


def open_budget(
    db: Session,
    *,
    org: str,
    actor: str,
    budget_id: str,
    currency: str,
    total_amount: Any,
    session_id: str | None,
    now: datetime,
) -> InvestigationBudget:
    total = parse_amount(total_amount, "total_amount")
    if len(currency) != 3:
        raise GenesisError("currency must be a 3-letter code.")
    existing = db.scalar(
        select(InvestigationBudget).where(
            InvestigationBudget.organization_id == org, InvestigationBudget.id == budget_id
        )
    )
    if existing is not None:
        raise GenesisError("budget id already exists.")
    budget = InvestigationBudget(
        id=budget_id,
        organization_id=org,
        session_id=session_id,
        currency=currency.upper(),
        total_amount=str(total),
        reserved_amount="0",
        consumed_amount="0",
        status="OPEN",
        provenance=GENESIS_PROVENANCE,
        created_by=actor,
        created_at=now,
        updated_at=now,
    )
    db.add(budget)
    db.flush()
    return budget


def _locked_budget(db: Session, org: str, budget_id: str) -> InvestigationBudget:
    stmt = (
        select(InvestigationBudget)
        .where(InvestigationBudget.organization_id == org, InvestigationBudget.id == budget_id)
        .with_for_update()
    )
    budget = db.scalar(stmt)
    if budget is None:
        raise GenesisError("budget not found.")
    if budget.status != "OPEN":
        raise GenesisError("budget is closed.")
    return budget


def remaining(budget: InvestigationBudget) -> Decimal:
    return (
        Decimal(budget.total_amount)
        - Decimal(budget.reserved_amount)
        - Decimal(budget.consumed_amount)
    )


def reserve(
    db: Session,
    *,
    org: str,
    actor: str,
    budget_id: str,
    amount: Any,
    currency: str,
    idempotency_key: str,
    action_id: str | None,
    operation: str,
    request_digest: str,
    now: datetime,
) -> BudgetReservation:
    """Atomically reserve budget. The idempotency key is scoped to the tenant and
    bound to actor + operation + request digest: an identical retry replays the
    original reservation (a retry can never duplicate a reservation or an
    external spend); a conflicting reuse is rejected. Keys from other tenants
    are invisible here — no cross-tenant existence is disclosed.

    Note: an atomic reservation guarantees exactly-once *reservation*, not
    exactly-once execution of an external paid action; that distinction is
    preserved by requiring explicit settlement.
    """
    value = parse_amount(amount, "amount")
    if value <= 0:
        raise GenesisError("reservation amount must be positive.")
    key = (idempotency_key or "").strip()
    if not key:
        raise GenesisError("idempotency_key is required for reservations.")
    prior = db.scalar(
        select(BudgetReservation).where(
            BudgetReservation.organization_id == org,
            BudgetReservation.idempotency_key == key,
        )
    )
    if prior is not None:
        if (
            prior.actor_id != actor
            or prior.operation != operation
            or prior.request_digest != request_digest
        ):
            raise GenesisError(
                "IDEMPOTENCY_CONFLICT: idempotency key reused with a different request."
            )
        return prior
    budget = _locked_budget(db, org, budget_id)
    if currency.upper() != budget.currency:
        raise GenesisError("reservation currency must match the budget currency.")
    if remaining(budget) < value:
        raise GenesisError("BUDGET_EXCEEDED: reservation would exceed remaining budget.")
    res = BudgetReservation(
        id=f"res_{key[-24:]}",
        organization_id=org,
        budget_id=budget_id,
        action_id=action_id,
        idempotency_key=key,
        actor_id=actor,
        operation=operation,
        request_digest=request_digest,
        amount=str(value),
        currency=budget.currency,
        status="RESERVED",
        provenance=GENESIS_PROVENANCE,
        created_at=now,
        updated_at=now,
    )
    budget.reserved_amount = str(Decimal(budget.reserved_amount) + value)
    budget.updated_at = now
    db.add(res)
    db.flush()
    return res


def settle_reservation(
    db: Session, *, org: str, idempotency_key: str, consume: bool, now: datetime
) -> BudgetReservation:
    """Consume a RESERVED reservation or release it back to the budget."""
    budget = _locked_budget_by_reservation(db, org, idempotency_key)
    res = db.scalar(
        select(BudgetReservation).where(
            BudgetReservation.organization_id == org,
            BudgetReservation.idempotency_key == idempotency_key,
        )
    )
    if res is None:
        raise GenesisError("reservation not found.")
    if res.status != "RESERVED":
        raise GenesisError("only RESERVED reservations can be settled.")
    amount = Decimal(res.amount)
    res.status = "CONSUMED" if consume else "RELEASED"
    res.updated_at = now
    budget.reserved_amount = str(Decimal(budget.reserved_amount) - amount)
    if consume:
        budget.consumed_amount = str(Decimal(budget.consumed_amount) + amount)
    budget.updated_at = now
    db.flush()
    return res


def _locked_budget_by_reservation(db: Session, org: str, key: str) -> InvestigationBudget:
    res = db.scalar(
        select(BudgetReservation).where(
            BudgetReservation.organization_id == org,
            BudgetReservation.idempotency_key == key,
        )
    )
    if res is None:
        raise GenesisError("reservation not found.")
    return _locked_budget(db, org, res.budget_id)


# ---------------------------------------------------------------------------
# MD018-FINAL-CLOSURE FC03: integrated economic investigation orchestration.
# Genesis itself calls VOI/Bayes, the sequential policy, the portfolio
# optimizer, and the budget lifecycle — and records an explicit STOP.
# ---------------------------------------------------------------------------


def orchestrate_investigation(
    db: Session,
    *,
    org: str,
    actor: str,
    session_row: DiscoverySession,
    prior_raw: dict[str, Any],
    payoffs_raw: dict[str, Any],
    observation_models_raw: dict[str, dict[str, Any]],
    actions: Sequence[str],
    budget_id: str | None,
    depth: int,
    idempotency_key: str,
    request_digest: str,
    now: datetime,
) -> dict[str, Any]:
    """Run the full economic-investigation orchestration for one session.

    Actually invokes (in order, all recorded in the returned trace):
    bayes distribution/likelihood checks, EVSI per action (exact Fraction
    Bayes), bounded sequential policy, exact portfolio optimization, the
    economically-justified STOP rule, and the atomic budget lifecycle
    (reserve when proceeding, release-free STOP otherwise). Planning never
    fabricates probabilities; everything derives from the declared model.
    """
    from crr import genesis_voi as voi

    called: list[str] = []
    prior = voi.checked_distribution(prior_raw, "prior")
    called.append("bayes.checked_distribution")
    payoffs = voi.parse_payoffs(payoffs_raw)
    called.append("voi.parse_payoffs")
    models: dict[str, tuple[list[str], dict[str, dict[str, Any]]]] = {}
    for action, model in observation_models_raw.items():
        observations = list(model.get("observations") or [])
        likelihood = {
            z: voi.checked_likelihood(row, f"likelihood.{z}")
            for z, row in (model.get("likelihood") or {}).items()
        }
        models[action] = (observations, likelihood)
    called.append("bayes.checked_likelihood")
    costs = {a: voi.action_cost(a) for a in actions}
    called.append("voi.action_cost")

    evsi_by_action: dict[str, Any] = {}
    for action, (observations, likelihood) in models.items():
        evsi_by_action[action] = voi.voi_of_action(
            prior=prior,
            payoffs_by_action=payoffs,
            observations=observations,
            likelihood=likelihood,
            action=action,
            cost=costs.get(action, Decimal("0")),
        )
    called.append("voi.evsi")
    called.append("bayes.bayes_update")

    # budget lifecycle: resolve the session's budget first so the sequential
    # policy sees the true remaining budget
    budget: InvestigationBudget | None = None
    if budget_id:
        budget = _locked_budget(db, org, budget_id)
        if budget.session_id not in (None, session_row.id):
            raise GenesisError("budget belongs to another session.")
    remaining_budget = remaining(budget) if budget is not None else Decimal("0")

    plan = voi.sequential_plan(
        actions=actions,
        action_costs=costs,
        prior=prior,
        payoffs_by_action=payoffs,
        observation_models=models,
        remaining_budget=remaining_budget,
        depth=depth,
    )
    called.append("voi.sequential_plan")

    portfolio = voi.portfolio_optimize(
        items=[
            {"name": a, "cost": costs[a], "net_value": Decimal(evsi_by_action[a]["net_voi"])}
            for a in actions
            if a in evsi_by_action
        ],
        budget=remaining_budget,
    )
    called.append("voi.portfolio_optimize")

    net_vois = [Decimal(r["net_voi"]) for r in evsi_by_action.values()]
    stop = voi.economically_justified_stop(candidate_net_vois=net_vois)
    called.append("voi.economically_justified_stop")

    first_action = plan.get("best_first_action") or "STOP"
    proceed = (not stop["stop"]) and first_action != "STOP" and budget is not None
    from hashlib import sha256 as _sha

    action_id = f"act_{session_row.id}_{_sha(idempotency_key.encode()).hexdigest()[:16]}"
    existing_action = db.scalar(
        select(InvestigationAction).where(
            InvestigationAction.organization_id == org,
            InvestigationAction.id == action_id,
        )
    )
    if existing_action is not None:
        # idempotent replay: return the originally orchestrated result verbatim
        prior_trace = (session_row.state or {}).get("last_investigation") or {}
        return {**prior_trace, "replayed": True, "session_id": session_row.id}
    action_row = InvestigationAction(
        id=action_id,
        organization_id=org,
        session_id=session_row.id,
        action_type=first_action if proceed else "STOP",
        prerequisites=[],
        authority="PLATFORM" if first_action == "STOP" else ACTION_CATALOG.get(
            first_action, {}
        ).get("authority", "PLATFORM"),
        cost_amount=str(costs.get(first_action, Decimal("0"))) if proceed else "0",
        cost_currency=budget.currency if budget is not None else "SAR",
        status="RESERVED" if proceed else "EXECUTED",
        result={
            "evsi_by_action": evsi_by_action,
            "stop_decision": stop,
            "orchestration_called": called,
        },
        provenance={**GENESIS_PROVENANCE, "orchestration": "FC03"},
        created_at=now,
        updated_at=now,
    )
    reservation_id: str | None = None
    if proceed:
        res = reserve(
            db,
            org=org,
            actor=actor,
            budget_id=budget.id,  # type: ignore[union-attr]
            amount=costs[first_action],
            currency=budget.currency,  # type: ignore[union-attr]
            idempotency_key=idempotency_key,
            action_id=action_row.id,
            operation="investigate",
            request_digest=request_digest,
            now=now,
        )
        reservation_id = res.id
        called.append("budget.reserve")
    else:
        # explicit STOP: recorded, justified, and no budget is spent
        action_row.result["stop_justification"] = stop
        called.append("explicit_STOP")
    db.add(action_row)
    db.flush()

    trace = {
        "session_id": session_row.id,
        "orchestration_called": called,
        "evsi_by_action": evsi_by_action,
        "evpi": str(voi.evpi(prior, payoffs)),
        "plan": plan,
        "portfolio": portfolio,
        "stop_decision": stop,
        "action": {
            "id": action_row.id,
            "action_type": action_row.action_type,
            "status": action_row.status,
        },
        "reservation_id": reservation_id,
        "budget_remaining": str(remaining_budget),
        "disclaimer": (
            "EVSI computed only from the declared joint model with exact Fraction "
            "arithmetic; scenario-bound deltas elsewhere remain conservative lower "
            "bounds, never EVSI. AI advisory only; never self-authorizes."
        ),
    }
    state = dict(session_row.state or {})
    state["last_investigation"] = trace
    session_row.state = state
    session_row.updated_at = now
    db.flush()
    return trace
