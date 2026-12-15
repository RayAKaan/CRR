"""MD018 Genesis API — unified economic discovery surface (deterministic Config A).

All endpoints are bearer-authed, tenant-scoped and scope-gated. Writes require
genesis:write / budgets:write / genesis:decide; reads genesis:read. Genesis
prepares programmes and proposals but never authorizes: decision receipts are
issued only by an authenticated human actor under genesis:decide.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy import select

from crr import genesis_service as gs
from crr.discovery_coordinator import run_genesis_discovery
from crr.genesis_model import (
    DecisionReceipt,
    DiscoverySession,
    IndustrialIntent,
    InvestigationAction,
    InvestigationBudget,
    LearningEpisode,
    OpportunityHypothesis,
    OpportunityProgramme,
    ValueRecord,
)
from crr.genesis_schemas import (
    BudgetInput,
    CompareInput,
    IntentInput,
    PlanInput,
    ReceiptInput,
    ReserveInput,
    SequentialPlanInput,
    SessionInput,
    SessionTransitionInput,
    SettleInput,
)
from crr.genesis_service import (
    GenesisError,
    validate_session_mode,
    validate_session_status_transition,
)

router = APIRouter()


def _api():
    from crr import api

    return api


def _fail(request: Request, status: int, code: str, category: str, message: str):
    _api()._fail(request, status, code, category, message)


def _envelope(request: Request, data: Any):
    return _api()._envelope(request, data)


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def _now() -> datetime:
    return datetime.now(UTC)


def _get(db, model, org: str, id_: str, request: Request):
    row = db.scalar(select(model).where(model.organization_id == org, model.id == id_))
    if row is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", f"{model.__tablename__} not found.")
    return row


def _intent_data(item: IndustrialIntent) -> dict[str, Any]:
    return {
        "id": item.id,
        "objective_text": item.objective_text,
        "economic_perspective": item.economic_perspective,
        "currency": item.currency,
        "time_horizon_days": item.time_horizon_days,
        "scope": item.scope,
        "hard_constraints": item.hard_constraints,
        "investigation_budget": item.investigation_budget,
        "data_permissions": item.data_permissions,
        "status": item.status,
        "version": item.version,
        "valid_until": item.valid_until.isoformat() if item.valid_until else None,
        "provenance": item.provenance,
        "created_at": item.created_at.isoformat(),
    }


@router.post("/v1/genesis/intents")
def create_intent(
    body: IntentInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
):
    now = _now()
    valid_until = None
    if body.valid_until:
        valid_until = datetime.fromisoformat(body.valid_until)
    existing = session.scalar(
        select(IndustrialIntent).where(
            IndustrialIntent.organization_id == principal.organization_id,
            IndustrialIntent.id == body.id,
        )
    )
    if existing is not None:
        _fail(request, 409, "ALREADY_EXISTS", "DOMAIN_CONFLICT", "Intent id already exists.")
    item = IndustrialIntent(
        id=body.id,
        organization_id=principal.organization_id,
        objective_text=body.objective_text,
        economic_perspective=body.economic_perspective,
        currency=body.currency.upper(),
        time_horizon_days=body.time_horizon_days,
        scope=body.scope,
        hard_constraints=body.hard_constraints,
        investigation_budget=body.investigation_budget,
        data_permissions=body.data_permissions,
        status="ACTIVE",
        version=1,
        valid_from=now,
        valid_until=valid_until,
        created_by=principal.actor_id,
        provenance=gs.GENESIS_PROVENANCE,
        created_at=now,
        updated_at=now,
    )
    session.add(item)
    session.commit()
    return _envelope(request, _intent_data(item))


@router.get("/v1/genesis/intents")
def list_intents(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    rows = session.scalars(
        select(IndustrialIntent)
        .where(IndustrialIntent.organization_id == principal.organization_id)
        .order_by(IndustrialIntent.id)
    ).all()
    return _envelope(request, [_intent_data(r) for r in rows])


@router.get("/v1/genesis/intents/{intent_id}")
def get_intent(
    intent_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    return _envelope(
        request,
        _intent_data(
            _get(session, IndustrialIntent, principal.organization_id, intent_id, request)
        ),
    )


@router.post("/v1/genesis/sessions")
def create_session(
    body: SessionInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    now = _now()
    org = principal.organization_id
    existing = session.scalar(
        select(DiscoverySession).where(
            DiscoverySession.organization_id == org, DiscoverySession.id == body.id
        )
    )
    if existing is not None:
        if idempotency_key:
            return _envelope(request, _session_data(existing))
        _fail(request, 409, "ALREADY_EXISTS", "DOMAIN_CONFLICT", "Session id already exists.")
    objective: dict[str, Any]
    intent_id = body.intent_id
    if body.objective is not None:
        objective = body.objective
    elif intent_id:
        intent = _get(session, IndustrialIntent, org, intent_id, request)
        if intent.status != "ACTIVE":
            _fail(request, 409, "INTENT_INACTIVE", "DOMAIN_CONFLICT", "Intent is not ACTIVE.")
        objective = gs.compile_objective(
            objective_text=intent.objective_text,
            economic_perspective=intent.economic_perspective,
            currency=intent.currency,
            time_horizon_days=intent.time_horizon_days,
            scope=intent.scope,
            hard_constraints=intent.hard_constraints,
            bounds=body.bounds,
            investigation_budget=intent.investigation_budget,
        )
    elif body.objective_text:
        objective = gs.compile_objective(
            objective_text=body.objective_text,
            economic_perspective="BUYER",
            currency="SAR",
            time_horizon_days=90,
            scope={},
            hard_constraints={},
            bounds=body.bounds,
            investigation_budget={},
        )
    else:
        _fail(
            request,
            422,
            "OBJECTIVE_REQUIRED",
            "VALIDATION",
            "Provide objective, intent_id or objective_text.",
        )
    try:
        gs.DiscoveryBounds.from_dict(body.bounds or {})
    except GenesisError as exc:
        _fail(request, 422, "INVALID_BOUNDS", "VALIDATION", str(exc))
    try:
        mode = validate_session_mode(body.mode)
    except GenesisError as exc:
        _fail(request, 422, "INVALID_MODE", "VALIDATION", str(exc))
    row = DiscoverySession(
        id=body.id,
        organization_id=org,
        intent_id=intent_id,
        objective=objective,
        bounds=body.bounds or {},
        knowledge_revision=objective.get("knowledge_revision", ""),
        status="ACTIVE",
        mode=mode,
        state={"created_from": "api", "runs": 0, "mode": mode, "transitions": []},
        coverage_disclosure={"disclosure": "No discovery run executed yet."},
        created_by=principal.actor_id,
        provenance=gs.GENESIS_PROVENANCE,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.commit()
    return _envelope(request, _session_data(row))


def _session_data(row: DiscoverySession) -> dict[str, Any]:
    return {
        "id": row.id,
        "intent_id": row.intent_id,
        "objective": row.objective,
        "bounds": row.bounds,
        "knowledge_revision": row.knowledge_revision,
        "status": row.status,
        "mode": row.mode,
        "state": row.state,
        "coverage_disclosure": row.coverage_disclosure,
        "provenance": row.provenance,
        "created_at": row.created_at.isoformat(),
        "updated_at": row.updated_at.isoformat(),
    }


@router.post("/v1/genesis/sessions/{session_id}/run")
def run_session(
    session_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
):
    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    if row.status not in ("ACTIVE", "PAUSED"):
        _fail(request, 409, "SESSION_NOT_RUNNABLE", "DOMAIN_CONFLICT", "Session is not runnable.")
    mode = validate_session_mode(row.mode)
    if mode == "REVIEW":
        # read-only mode: report existing hypotheses/episodes; never mutates
        hyps = session.scalars(
            select(OpportunityHypothesis)
            .where(
                OpportunityHypothesis.organization_id == principal.organization_id,
                OpportunityHypothesis.session_id == session_id,
            )
            .order_by(OpportunityHypothesis.id)
        ).all()
        session.commit()
        return _envelope(
            request,
            {
                "session_id": session_id,
                "mode": mode,
                "review_only": True,
                "changed": False,
                "hypotheses": [
                    {"id": h.id, "kind": h.hypothesis_kind, "status": h.status} for h in hyps
                ],
            },
        )
    if mode == "LEARN" and not (row.state or {}).get("learning_allowed", False):
        _fail(
            request,
            409,
            "LEARNING_NOT_PERMITTED",
            "DOMAIN_CONFLICT",
            "LEARN mode requires explicit LEARNING_ALLOWED data permission; fail-closed.",
        )
    try:
        objective = row.objective or {}
        bounds = row.bounds or {}
        investigation_budget = objective.get("investigation_budget", {})
        knowledge_revision = row.knowledge_revision or objective.get("knowledge_revision", "")

        intent_obj = None
        if row.intent_id:
            intent_row = _get(
                session,
                IndustrialIntent,
                principal.organization_id,
                row.intent_id,
                request,
            )
            intent_obj = _intent_data(intent_row)

        result = run_genesis_discovery(
            db=session,
            session_row=row,
            intent=intent_obj,
            objective=objective,
            bounds=bounds,
            investigation_budget=investigation_budget,
            knowledge_revision=knowledge_revision,
            unit_registry=request.app.state.unit_registry,
            now=_now(),
        )

        summary = {
            "session_id": result.session_id,
            "mode": result.mode,
            "programme": result.opportunity_programme,
            "programme_id": result.opportunity_programme["programme_id"],
            "coverage": result.coverage_disclosure,
            "generative": result.generative,
            "qualification": result.qualification,
            "supported": len([h for h in result.hypotheses if h.support_status == "SUPPORTED"]),
            "rejected": len([h for h in result.hypotheses if h.support_status == "REJECTED"]),
            "unresolved": len([h for h in result.hypotheses if h.support_status == "UNRESOLVED"]),
            "stopping_reason": result.stopping_reason,
            "investigation_plan": [
                {
                    "action_type": p.action_type,
                    "cost": str(p.cost),
                    "currency": p.currency,
                    "authority": p.required_authority,
                    "net_value_lower_bound": str(p.expected_value_effect)
                    if p.expected_value_effect is not None
                    else None,
                }
                for p in result.investigation_plan
            ],
            "episode_id": result.episode_id,
            "value_record_id": result.value_record_id,
        }

    except GenesisError as exc:
        session.rollback()
        _fail(request, 422, "GENESIS_DOMAIN", "DOMAIN_CONFLICT", str(exc))

    summary["mode"] = mode
    if mode in ("SIMULATE", "COMPARE"):
        summary["synthetic_label"] = (
            "SYNTHETIC simulation/comparison on synthetic data; not real-world evidence; "
            "scenario-bound deltas are conservative bounds, never EVSI."
        )
    # re-read: run_discovery may have extended the persistent state itself
    state = dict(row.state or {})
    state["runs"] = int(state.get("runs", 0)) + 1
    state["last_mode"] = mode
    row.state = state
    session.commit()
    return _envelope(request, summary)


def _transition(
    session, request, principal, session_id: str, new_status: str, body: SessionTransitionInput
):
    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    if new_status == "STOPPED" and not (body.economic_justification or "").strip():
        # explicit STOP requires an economic justification; never silent
        _fail(
            request,
            422,
            "JUSTIFICATION_REQUIRED",
            "VALIDATION",
            "Stopping a session requires an explicit economic justification.",
        )
    try:
        validate_session_status_transition(row.status, new_status)
    except GenesisError as exc:
        _fail(request, 409, "ILLEGAL_TRANSITION", "DOMAIN_CONFLICT", str(exc))
    state = dict(row.state or {})
    transitions = list(state.get("transitions", []))
    transitions.append(
        {
            "from": row.status,
            "to": new_status,
            "reason": body.reason,
            "economic_justification": body.economic_justification,
            "at": _now().isoformat(),
        }
    )
    state["transitions"] = transitions
    row.state = state
    row.status = new_status
    row.updated_at = _now()
    session.commit()
    return _envelope(request, _session_data(row))


@router.get("/v1/genesis/sessions")
def list_sessions(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
    mode: str | None = None,
    status: str | None = None,
):
    q = select(DiscoverySession).where(
        DiscoverySession.organization_id == principal.organization_id
    )
    if mode is not None:
        validate_session_mode(mode)
        q = q.where(DiscoverySession.mode == mode)
    if status is not None:
        q = q.where(DiscoverySession.status == status)
    rows = session.scalars(q.order_by(DiscoverySession.id)).all()
    return _envelope(request, [_session_data(r) for r in rows])


@router.post("/v1/genesis/sessions/{session_id}/pause")
def pause_session(
    session_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
    body: SessionTransitionInput | None = None,
):
    return _transition(
        session, request, principal, session_id, "PAUSED", body or SessionTransitionInput()
    )


@router.post("/v1/genesis/sessions/{session_id}/resume")
def resume_session(
    session_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
    body: SessionTransitionInput | None = None,
):
    # resume restores the persistent state verbatim — resumable by construction
    return _transition(
        session, request, principal, session_id, "ACTIVE", body or SessionTransitionInput()
    )


@router.post("/v1/genesis/sessions/{session_id}/stop")
def stop_session(
    session_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
    body: SessionTransitionInput,
):
    return _transition(session, request, principal, session_id, "STOPPED", body)


@router.get("/v1/genesis/sessions/{session_id}")
def get_session(
    session_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    return _envelope(
        request,
        _session_data(
            _get(session, DiscoverySession, principal.organization_id, session_id, request)
        ),
    )


@router.get("/v1/genesis/sessions/{session_id}/hypotheses")
def list_hypotheses(
    session_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    _get(session, DiscoverySession, principal.organization_id, session_id, request)
    rows = session.scalars(
        select(OpportunityHypothesis)
        .where(
            OpportunityHypothesis.organization_id == principal.organization_id,
            OpportunityHypothesis.session_id == session_id,
        )
        .order_by(OpportunityHypothesis.id)
    ).all()
    return _envelope(
        request,
        [
            {
                "id": r.id,
                "hypothesis_kind": r.hypothesis_kind,
                "subject": r.subject,
                "status": r.status,
                "evaluation": r.evaluation,
                "blockers": r.blockers,
                "provenance": r.provenance,
            }
            for r in rows
        ],
    )


@router.post("/v1/genesis/sessions/{session_id}/plan")
def plan_session(
    session_id: str,
    body: PlanInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
):
    """Economically directed investigation plan for a session.

    Actions are ranked by a declared lower bound on net value of information.
    Without caller-declared scenario bounds the policy abstains with STOP —
    no probabilities are invented.
    """
    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    currency = (row.objective or {}).get("currency", "SAR")
    remaining: Decimal | None = None
    affordability = "not checked: no budget declared"
    if body.budget_id:
        budget = _get(
            session, InvestigationBudget, principal.organization_id, body.budget_id, request
        )
        if budget.session_id not in (None, session_id):
            _fail(
                request,
                409,
                "BUDGET_MISMATCH",
                "DOMAIN_CONFLICT",
                "Budget belongs to another session.",
            )
        remaining = gs.remaining(budget)
        affordability = "checked against declared budget"
    else:
        total = (row.objective or {}).get("investigation_budget", {}).get("total_amount")
        if total is not None:
            remaining = gs.parse_amount(total, "investigation_budget.total_amount")
            affordability = "checked against objective investigation budget"
    try:
        scenarios = [
            gs.ScenarioBound(
                label=s.label,
                decision_value_after=s.decision_value_after,
                decision_value_before=s.decision_value_before,
            )
            for s in body.scenarios
        ]
        planned = gs.plan_investigations(
            candidate_actions=body.actions,
            scenarios=scenarios,
            currency=currency,
            remaining_budget=remaining if remaining is not None else Decimal("Infinity"),
        )
    except GenesisError as exc:
        _fail(request, 422, "PLAN_INVALID", "VALIDATION", str(exc))
    now = _now()
    out = []
    for p in planned:
        action = InvestigationAction(
            id=f"act_{session_id}_{len(out):03d}_{p.action_type.lower()}",
            organization_id=principal.organization_id,
            session_id=session_id,
            action_type=p.action_type,
            prerequisites=[],
            authority=p.authority,
            cost_amount=str(p.cost),
            cost_currency=currency,
            status="PROPOSED",
            result={
                "net_value_lower_bound": str(p.net_value_lower_bound),
                "rationale": p.rationale,
            },
            provenance=gs.GENESIS_PROVENANCE,
            created_at=now,
            updated_at=now,
        )
        session.add(action)
        out.append(
            {
                "action_id": action.id,
                "action_type": p.action_type,
                "cost": str(p.cost),
                "currency": p.currency,
                "net_value_lower_bound": str(p.net_value_lower_bound),
                "authority": p.authority,
                "rationale": p.rationale,
            }
        )
    session.commit()
    return _envelope(
        request,
        {
            "session_id": session_id,
            "remaining_budget": str(remaining) if remaining is not None else None,
            "budget_affordability": affordability,
            "scenarios_supplied": len(scenarios),
            "planned": out,
            "policy": (
                "conservative lower bound on net value of information; "
                "abstains without declared bounds"
            ),
        },
    )


@router.post("/v1/genesis/budgets")
def create_budget(
    body: BudgetInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
):
    try:
        budget = gs.open_budget(
            session,
            org=principal.organization_id,
            actor=principal.actor_id,
            budget_id=body.id,
            currency=body.currency,
            total_amount=body.total_amount,
            session_id=body.session_id,
            now=_now(),
        )
    except GenesisError as exc:
        session.rollback()
        _fail(request, 422, "BUDGET_INVALID", "VALIDATION", str(exc))
    session.commit()
    return _envelope(request, _budget_data(budget))


def _budget_data(b: InvestigationBudget) -> dict[str, Any]:
    return {
        "id": b.id,
        "session_id": b.session_id,
        "currency": b.currency,
        "total_amount": str(b.total_amount),
        "reserved_amount": str(b.reserved_amount),
        "consumed_amount": str(b.consumed_amount),
        "remaining_amount": str(gs.remaining(b)),
        "status": b.status,
        "provenance": b.provenance,
    }


@router.get("/v1/genesis/budgets/{budget_id}")
def get_budget(
    budget_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    return _envelope(
        request,
        _budget_data(
            _get(session, InvestigationBudget, principal.organization_id, budget_id, request)
        ),
    )


@router.post("/v1/genesis/budgets/{budget_id}/reserve")
def reserve_budget(
    budget_id: str,
    body: ReserveInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("budgets:write"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    try:
        res = gs.reserve(
            session,
            org=principal.organization_id,
            actor=principal.actor_id,
            budget_id=budget_id,
            amount=body.amount,
            currency=(
                _get(
                    session, InvestigationBudget, principal.organization_id, budget_id, request
                ).currency
            ),
            idempotency_key=idempotency_key or "",
            action_id=body.action_id,
            operation="budget_reserve",
            request_digest=_api()._body_hash(body.model_dump(mode="json")),
            now=_now(),
        )
    except GenesisError as exc:
        session.rollback()
        msg = str(exc)
        code = (
            "BUDGET_EXCEEDED"
            if "BUDGET_EXCEEDED" in msg
            else "IDEMPOTENCY_CONFLICT"
            if "IDEMPOTENCY_CONFLICT" in msg
            else "RESERVATION_REJECTED"
        )
        _fail(request, 409, code, "DOMAIN_CONFLICT", msg)
    session.commit()
    return _envelope(
        request,
        {
            "id": res.id,
            "budget_id": res.budget_id,
            "amount": str(res.amount),
            "currency": res.currency,
            "status": res.status,
            "idempotency_key": res.idempotency_key,
            "provenance": res.provenance,
        },
    )


@router.post("/v1/genesis/budgets/settle")
def settle_budget(
    body: SettleInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("budgets:write"))],
):
    try:
        res = gs.settle_reservation(
            session,
            org=principal.organization_id,
            idempotency_key=body.idempotency_key,
            consume=body.consume,
            now=_now(),
        )
    except GenesisError as exc:
        session.rollback()
        _fail(request, 409, "SETTLEMENT_REJECTED", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(
        request,
        {
            "id": res.id,
            "budget_id": res.budget_id,
            "amount": res.amount,
            "status": res.status,
            "idempotency_key": res.idempotency_key,
        },
    )


@router.get("/v1/genesis/programmes/{programme_id}")
def get_programme(
    programme_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    p = _get(session, OpportunityProgramme, principal.organization_id, programme_id, request)
    return _envelope(
        request,
        {
            "id": p.id,
            "session_id": p.session_id,
            "ranked_opportunities": p.ranked_opportunities,
            "rejected": p.rejected,
            "unresolved": p.unresolved,
            "coverage_disclosure": p.coverage_disclosure,
            "status": p.status,
            "provenance": p.provenance,
        },
    )


@router.post("/v1/genesis/programmes/{programme_id}/receipt")
def issue_receipt(
    programme_id: str,
    body: ReceiptInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:decide"))],
):
    """A decision receipt can only be issued by an authenticated human actor;
    Genesis itself never approves."""
    p = _get(session, OpportunityProgramme, principal.organization_id, programme_id, request)
    sess = _get(session, DiscoverySession, principal.organization_id, p.session_id, request)
    if p.status != "DRAFT":
        _fail(request, 409, "PROGRAMME_NOT_DRAFT", "DOMAIN_CONFLICT", "Programme already decided.")
    if sess.status != "COMPLETED":
        _fail(
            request, 409, "SESSION_NOT_COMPLETED", "DOMAIN_CONFLICT", "Session must be COMPLETED."
        )
    existing = session.scalar(
        select(DecisionReceipt).where(
            DecisionReceipt.organization_id == principal.organization_id,
            DecisionReceipt.programme_id == programme_id,
        )
    )
    if existing is not None:
        _fail(
            request,
            409,
            "RECEIPT_EXISTS",
            "DOMAIN_CONFLICT",
            "A receipt already exists for this programme.",
        )
    receipt = DecisionReceipt(
        id=body.id,
        organization_id=principal.organization_id,
        session_id=p.session_id,
        programme_id=programme_id,
        decision=body.decision,
        applicable_knowledge_revision=sess.knowledge_revision,
        approver_actor_id=principal.actor_id,
        rationale=body.rationale,
        provenance={
            **gs.GENESIS_PROVENANCE,
            "author": "human_actor",
            "actor_id": principal.actor_id,
            "advisory_run_ids": (p.provenance or {}).get("generative_advisory_run_ids", []),
            "advisory_synthetic_only": True,
        },
        created_at=_now(),
    )
    p.status = "DECIDED"
    session.add(receipt)
    session.commit()
    return _envelope(
        request,
        {
            "id": receipt.id,
            "programme_id": receipt.programme_id,
            "decision": receipt.decision,
            "applicable_knowledge_revision": receipt.applicable_knowledge_revision,
            "approver_actor_id": receipt.approver_actor_id,
            "rationale": receipt.rationale,
            "provenance": receipt.provenance,
            "created_at": receipt.created_at.isoformat(),
        },
    )


@router.get("/v1/genesis/episodes/{episode_id}")
def get_episode(
    episode_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    e = _get(session, LearningEpisode, principal.organization_id, episode_id, request)
    return _envelope(
        request,
        {
            "id": e.id,
            "session_id": e.session_id,
            "initial_state": e.initial_state,
            "actions": e.actions,
            "costs": e.costs,
            "outcome": e.outcome,
            "stopping_reason": e.stopping_reason,
            "rejected_alternatives": e.rejected_alternatives,
            "reuse_permissions": e.reuse_permissions,
            "provenance": e.provenance,
        },
    )


@router.get("/v1/genesis/value")
def list_value(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    rows = session.scalars(
        select(ValueRecord)
        .where(ValueRecord.organization_id == principal.organization_id)
        .order_by(ValueRecord.id)
    ).all()
    return _envelope(
        request,
        [
            {
                "id": r.id,
                "opportunity_ref": r.opportunity_ref,
                "stage": r.stage,
                "amount": r.amount,
                "currency": r.currency,
                "baseline": r.baseline,
                "time_horizon_days": r.time_horizon_days,
                "provenance": r.provenance,
            }
            for r in rows
        ],
    )


# ---------------------------------------------------------------------------
# MD018 G06: exact VOI / sequential investigation optimization
# ---------------------------------------------------------------------------


def _voi_budget(session, principal, request, row, budget_id):
    from crr.genesis_service import remaining

    if budget_id:
        budget = _get(session, InvestigationBudget, principal.organization_id, budget_id, request)
        if budget.session_id not in (None, row.id):
            _fail(
                request,
                409,
                "BUDGET_MISMATCH",
                "DOMAIN_CONFLICT",
                "Budget belongs to another session.",
            )
        return remaining(budget)
    total = (row.objective or {}).get("investigation_budget", {}).get("total_amount")
    if total is not None:
        return gs.parse_amount(total, "investigation_budget.total_amount")
    return Decimal("0")


def _parse_observation_models(raw: dict[str, dict[str, Any]]) -> dict:
    from crr.genesis_voi import checked_likelihood

    out = {}
    for action, model in raw.items():
        observations = model.get("observations") or []
        likelihood_raw = model.get("likelihood") or {}
        likelihood = {
            str(z): checked_likelihood(row, f"likelihood.{z}") for z, row in likelihood_raw.items()
        }
        out[action] = (list(observations), likelihood)
    return out


@router.post("/v1/genesis/sessions/{session_id}/plan-sequential")
def plan_sequential(
    session_id: str,
    body: SequentialPlanInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
):
    """G06: mathematically correct VOI where declared probabilities exist.

    Exact Fraction arithmetic; distributions must sum to exactly 1; planning
    never spends (atomic budget ledger unchanged); result persisted in session
    state. Lower-bound scenario results are never relabeled EVSI.
    """
    from crr import genesis_voi as voi

    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    try:
        prior = voi.checked_distribution(body.prior, "prior")
        payoffs = voi.parse_payoffs(body.payoffs)
        models = _parse_observation_models(body.observation_models)
        budget = _voi_budget(session, principal, request, row, body.budget_id)
        costs = {a: voi.action_cost(a) for a in body.actions}
        plan = voi.sequential_plan(
            actions=body.actions,
            action_costs=costs,
            prior=prior,
            payoffs_by_action=payoffs,
            observation_models=models,
            remaining_budget=budget,
            depth=body.depth,
        )
        evsi_by_action = {}
        for action, model in models.items():
            observations, likelihood = model
            evsi_by_action[action] = voi.voi_of_action(
                prior=prior,
                payoffs_by_action=payoffs,
                observations=observations,
                likelihood=likelihood,
                action=action,
                cost=costs.get(action, Decimal("0")),
            )
        evpi = voi.evpi(prior, payoffs)
        net_vois = [Decimal(r["net_voi"]) for r in evsi_by_action.values()]
        stop = voi.economically_justified_stop(candidate_net_vois=net_vois)
        portfolio = voi.portfolio_optimize(
            items=[
                {"name": a, "cost": costs[a], "net_value": Decimal(evsi_by_action[a]["net_voi"])}
                for a in body.actions
                if a in evsi_by_action
            ],
            budget=budget,
        )
    except GenesisError as exc:
        _fail(request, 422, "VOI_DOMAIN", "DOMAIN_CONFLICT", str(exc))
    result = {
        "session_id": session_id,
        "plan": plan,
        "evpi": str(evpi),
        "evsi_by_action": evsi_by_action,
        "stop_decision": stop,
        "portfolio": portfolio,
        "budget_remaining": str(budget),
        "disclaimer": (
            "EVSI computed only from the declared joint model with exact arithmetic; "
            "scenario-bound deltas elsewhere remain conservative lower bounds, not EVSI."
        ),
    }
    row.state = {**(row.state or {}), "voi_plan": result}
    session.commit()
    return _envelope(request, result)


@router.post("/v1/genesis/sessions/{session_id}/investigate")
def investigate_session(
    session_id: str,
    body: SequentialPlanInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:write"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    """FC03: full economic-investigation orchestration. Genesis itself calls
    Bayes/EVSI, the bounded sequential policy, the exact portfolio optimizer,
    the justified-STOP rule, and the atomic budget lifecycle (reserve on
    proceed; explicit justified STOP with no spend otherwise)."""
    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    if row.status not in ("ACTIVE", "PAUSED"):
        _fail(request, 409, "SESSION_NOT_RUNNABLE", "DOMAIN_CONFLICT", "Session is not runnable.")
    key = (idempotency_key or "").strip()
    if not key:
        _fail(
            request,
            422,
            "IDEMPOTENCY_KEY_REQUIRED",
            "VALIDATION",
            "Investigation orchestration requires an Idempotency-Key.",
        )
    digest = _api()._body_hash(body.model_dump(mode="json"))
    try:
        trace = gs.orchestrate_investigation(
            session,
            org=principal.organization_id,
            actor=principal.actor_id,
            session_row=row,
            prior_raw=body.prior,
            payoffs_raw=body.payoffs,
            observation_models_raw=body.observation_models,
            actions=body.actions,
            budget_id=body.budget_id,
            depth=body.depth,
            idempotency_key=key,
            request_digest=digest,
            now=_now(),
        )
    except GenesisError as exc:
        session.rollback()
        _fail(request, 422, "VOI_DOMAIN", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, trace)


@router.post("/v1/genesis/sessions/{session_id}/voi-compare")
def voi_compare(
    session_id: str,
    body: CompareInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    """G06: compare Genesis sequential policy vs an equivalent fixed-policy
    investigation on the SAME declared model. Synthetic-labeled comparison."""
    from crr import genesis_voi as voi

    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    assert row.id == session_id  # tenant-scoped fetch already enforced
    try:
        prior = voi.checked_distribution(body.prior, "prior")
        payoffs = voi.parse_payoffs(body.payoffs)
        models = _parse_observation_models(body.observation_models)
        budget = gs.parse_amount(body.budget_amount, "budget_amount")
        costs = {a: voi.action_cost(a) for a in body.fixed_order}
        plan = voi.sequential_plan(
            actions=body.fixed_order,
            action_costs=costs,
            prior=prior,
            payoffs_by_action=payoffs,
            observation_models=models,
            remaining_budget=budget,
            depth=2,
        )
        comparison = voi.fixed_policy_comparison(
            genesis_plan=plan,
            prior=prior,
            payoffs_by_action=payoffs,
            fixed_order=body.fixed_order,
            action_costs=costs,
            budget=budget,
            observation_models=models,
        )
    except GenesisError as exc:
        _fail(request, 422, "VOI_DOMAIN", "DOMAIN_CONFLICT", str(exc))
    comparison["session_id"] = session_id
    return _envelope(request, comparison)


@router.post("/v1/genesis/sessions/{session_id}/policy-shadow")
def policy_shadow(
    session_id: str,
    body: dict,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("genesis:read"))],
):
    """R04: shadow comparison of the learned research policy vs the admitted action.

    Advisory only; the admitted policy stays authoritative. The artifact is loaded
    from CRR_POLICY_ARTIFACT (fail closed if unset/invalid). Actions outside the
    deterministic eligible set are never proposed.
    """
    import json as _json
    import os as _os

    from crr.learning_policy import load_model, shadow_compare, validate_artifact

    row = _get(session, DiscoverySession, principal.organization_id, session_id, request)
    path = _os.getenv("CRR_POLICY_ARTIFACT", "")
    if not path or not _os.path.exists(path):
        _fail(
            request,
            409,
            "POLICY_NOT_CONFIGURED",
            "DOMAIN_CONFLICT",
            "No policy artifact configured (CRR_POLICY_ARTIFACT).",
        )
    try:
        with open(path, encoding="utf-8") as fh:
            artifact = _json.load(fh)
        validate_artifact(artifact)
        model = load_model(artifact)
    except (ValueError, KeyError, OSError) as exc:
        _fail(request, 422, "POLICY_INVALID", "VALIDATION", f"Policy artifact rejected: {exc}")
    actions = body.get("actions") or []
    admitted = body.get("admitted_action") or ""
    if not actions or not admitted:
        _fail(
            request,
            422,
            "SHADOW_INPUT_REQUIRED",
            "VALIDATION",
            "actions and admitted_action are required.",
        )
    comparison = shadow_compare(
        model, actions, admitted_action=admitted, eligible=body.get("eligible")
    )
    comparison.update(
        {
            "session_id": session_id,
            "artifact_status": artifact.get("admission_status"),
            "at": _now().isoformat(),
        }
    )
    state = dict(row.state or {})
    state["policy_shadow"] = comparison
    row.state = state
    row.updated_at = _now()
    session.commit()
    return _envelope(request, comparison)
