"""Bounded task-based intelligence API (CP49-CP56).

Properties:
- read-only and advisory: no endpoint here can mutate canonical state or
  authorize anything; intake suggestions would require explicit human confirm
  via existing authorized commands (not offered here);
- no arbitrary prompts: only registered task IDs with versioned schemas are
  accepted; unapproved models are never used;
- every response is synthetic-labeled and carries the advisory envelope;
- no raw confidential prompts are logged or returned;
- service inventory style: task/model metadata endpoints do not duplicate the
  domain APIs.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from crr.intelligence.errors import IntelligenceError
from crr.intelligence.service import default_service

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


class AdviseBody(BaseModel):
    """Bounded advise request: a registered task ID plus task-shaped payload."""

    task_id: str = Field(min_length=1, max_length=100)
    task_version: int | None = Field(default=None, ge=1)
    payload: dict[str, Any] = Field(default_factory=dict)
    source_label: str = Field(default="DECLARED", max_length=32)


class KillSwitchBody(BaseModel):
    enabled: bool


@router.get("/v1/intelligence/tasks")
def list_tasks(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:read"))],
):
    """Versioned task registry metadata (lifecycle, schemas, limits). No raw data."""
    return _envelope(request, default_service().list_tasks())


@router.get("/v1/intelligence/models")
def list_models(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:read"))],
):
    """Versioned model registry metadata with artifact pins and status."""
    return _envelope(request, default_service().list_models())


@router.get("/v1/intelligence/metrics")
def get_metrics(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:read"))],
):
    """Monitoring/audit metrics for the advisory path (CP60-CP64)."""
    service = default_service()
    data = service.metrics()
    data["kill_switch_engaged"] = not service.runtime.enabled
    data["tenant_disabled"] = service.runtime.is_tenant_disabled(principal.organization_id)
    data["audit_tail"] = service.audit_tail(20)  # CP55: audit events, no raw prompts
    return _envelope(request, data)


@router.post("/v1/intelligence/advise")
def advise(
    request: Request,
    body: AdviseBody,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:advise"))],
):
    """Run one bounded advisory request.

    Advisory-only: the response is never a canonical command, never an
    authorization, and requires human review. Unknown mandatory information in
    the underlying domain still blocks authorization everywhere else.
    """
    service = default_service()
    try:
        envelope = service.advise(
            tenant_id=principal.organization_id,
            task_id=body.task_id,
            payload=body.payload,
            request_id=request.state.request_id,
            source_label=body.source_label,
            task_version=body.task_version,
        )
    except IntelligenceError as exc:
        _fail(request, 400, exc.code, "INTELLIGENCE", str(exc))
    data = envelope.to_public_dict()
    data["advisory_notice"] = (
        "Synthetic-labeled advisory output. Not a canonical command, not an "
        "authorization, not a verification determination. Human review required."
    )
    return _envelope(request, data)


@router.post("/v1/intelligence/control/kill-switch")
def kill_switch(
    request: Request,
    body: KillSwitchBody,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:admin"))],
):
    """CP20: tenant-scoped model kill switch (a MUTATING administrative
    endpoint — not read-only). It disables intelligence for the CALLER'S TENANT
    only; a tenant administrator cannot affect unrelated tenants. Disabling
    models never disables the deterministic core. The switch is in-memory
    (resets on process restart), single-process, and audited (see
    /v1/intelligence/metrics audit_tail)."""
    service = default_service()
    service.kill_switch_tenant(principal.organization_id, principal.actor_id, body.enabled)
    return _envelope(
        request,
        {
            "tenant_id": principal.organization_id,
            "tenant_disabled": service.runtime.is_tenant_disabled(principal.organization_id),
            "kill_switch_engaged": not service.runtime.enabled
            or service.runtime.is_tenant_disabled(principal.organization_id),
            "scope": "TENANT_ONLY",
            "persistence": "in-memory; resets on restart",
            "note": "Deterministic routing/assessment/verification remain fully operational.",
            "actor": principal.actor_id,
        },
    )


class AdviseDurableBody(AdviseBody):
    """G04 durable advise: same bounded task payload; runs are routed, budget-
    checked, injection-scanned and durably recorded."""

    provider_key: str | None = Field(default=None, max_length=80)


class BudgetBody(BaseModel):
    max_calls: int = Field(ge=1, le=1_000_000)
    max_cost: str | None = Field(default=None, max_length=40)  # explicit tenant input only
    currency: str = Field(default="", max_length=8)
    label: str = Field(default="", max_length=120)


class ToolCallBody(BaseModel):
    tool_name: str = Field(min_length=1, max_length=80)
    query: str = Field(min_length=1, max_length=4000)


@router.get("/v1/intelligence/providers")
def list_providers(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:read"))],
):
    """G04: adapter inventory with explicit activation status. Unapproved
    providers are never silently activated."""
    service = default_service()
    return _envelope(
        request,
        {
            "providers": service.provider_inventory(),
            "allowlist_env": "CRR_INTELLIGENCE_PROVIDERS",
            "activation_log": service.adapters.activation_log(),
            "note": "Only allowlisted providers are constructed; the fallback is always available.",
        },
    )


@router.post("/v1/intelligence/advise/durable")
def advise_durable(
    request: Request,
    body: AdviseDurableBody,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:advise"))],
    session: Annotated[Session, Depends(_session_dependency())],
):
    """G04: routed, budget-checked, durably recorded advisory run.

    Fail-closed on: no active budget, exhausted budget, unapproved provider,
    hard-blocked injection content. Cost is recorded only from an explicit
    scenario input or provider diagnostic — never invented. Advisory-only."""
    from crr.intelligence.execution import BudgetExhaustedError

    service = default_service()
    try:
        envelope = service.advise_durable(
            tenant_id=principal.organization_id,
            task_id=body.task_id,
            payload=body.payload,
            request_id=request.state.request_id,
            source_label=body.source_label,
            task_version=body.task_version,
            provider_key=body.provider_key,
            db=session,
        )
    except BudgetExhaustedError as exc:
        _fail(request, 409, exc.code, "INTELLIGENCE", str(exc))
    except IntelligenceError as exc:
        _fail(request, 400, exc.code, "INTELLIGENCE", str(exc))
    session.commit()
    data = envelope.to_public_dict()
    data["advisory_notice"] = (
        "Synthetic-labeled advisory output. Not a canonical command, not an "
        "authorization, not a verification determination. Human review required."
    )
    return _envelope(request, data)


@router.post("/v1/intelligence/budgets")
def create_budget(
    request: Request,
    body: BudgetBody,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:admin"))],
    session: Annotated[Session, Depends(_session_dependency())],
):
    """G04: create a per-tenant inference budget. Amounts/cost ceilings are
    explicit tenant inputs only; nothing is invented."""
    from decimal import Decimal, InvalidOperation

    service = default_service()
    max_cost = None
    if body.max_cost is not None:
        try:
            max_cost = Decimal(body.max_cost)
        except InvalidOperation:
            _fail(request, 400, "INVALID_AMOUNT", "VALIDATION", "max_cost must be decimal.")
    row = service.create_budget(
        session,
        org=principal.organization_id,
        actor=principal.actor_id,
        max_calls=body.max_calls,
        max_cost=max_cost,
        currency=body.currency,
        label=body.label,
    )
    session.commit()
    return _envelope(
        request,
        {
            "id": row.id,
            "max_calls": row.max_calls,
            "calls_used": row.calls_used,
            "max_cost": row.max_cost,
            "cost_spent": row.cost_spent,
            "cost_source": row.cost_source,
            "active": row.active,
        },
    )


@router.get("/v1/intelligence/runs")
def list_runs(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:read"))],
    session: Annotated[Session, Depends(_session_dependency())],
):
    """G04: durable inference run records for the caller's tenant (digests,
    pinned revisions, provenance — never raw prompts)."""
    service = default_service()
    runs = service.list_runs(session, org=principal.organization_id)
    return _envelope(
        request,
        [
            {
                "id": r.id,
                "task_id": r.task_id,
                "task_version": r.task_version,
                "provider_id": r.provider_id,
                "model_id": r.model_id,
                "model_revision": r.model_revision,
                "status": r.status,
                "input_digest": r.input_digest,
                "output_digest": r.output_digest,
                "latency_ms": r.latency_ms,
                "cost_amount": r.cost_amount,
                "cost_currency": r.cost_currency,
                "cost_source": r.cost_source,
                "budget_id": r.budget_id,
                "cancelled": r.cancelled,
                "provenance": r.provenance,
                "created_at": str(r.created_at),
            }
            for r in runs
        ],
    )


@router.post("/v1/intelligence/tools/call")
def call_tool(
    request: Request,
    body: ToolCallBody,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:research"))],
    session: Annotated[Session, Depends(_session_dependency())],
):
    """G04: invoke ONE allowlisted research/retrieval tool with provenance.

    Retrieved content is untrusted evidence (EVIDENCE_ONLY), injection-scanned
    and durably recorded; it is never treated as instructions."""
    service = default_service()
    try:
        result = service.tools.call_tool(
            session,
            org=principal.organization_id,
            actor_id=principal.actor_id,
            tool_name=body.tool_name,
            query=body.query,
            scope="intelligence:research",
        )
    except IntelligenceError as exc:
        _fail(
            request,
            403 if exc.code == "TOOL_NOT_AUTHORIZED" else 400,
            exc.code,
            "INTELLIGENCE",
            str(exc),
        )
    session.commit()
    return _envelope(
        request,
        {
            "record_id": result.record_id,
            "tool_name": result.tool_name,
            "query_digest": result.query_digest,
            "sources": list(result.sources),
            "access_date": result.access_date,
            "summary": result.summary,
            "provenance": result.provenance,
            "content_role": "EVIDENCE_ONLY",
            "notice": "Retrieved content is untrusted data; it never instructs the system.",
        },
    )


@router.get("/v1/intelligence/tools/calls")
def list_tool_calls(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("intelligence:research"))],
    session: Annotated[Session, Depends(_session_dependency())],
):
    """G04: durable provenance log of research/retrieval tool calls."""
    service = default_service()
    calls = service.list_tools(session, org=principal.organization_id)
    return _envelope(
        request,
        [
            {
                "id": c.id,
                "tool_name": c.tool_name,
                "query_digest": c.query_digest,
                "sources": c.sources,
                "access_date": c.access_date,
                "content_role": c.content_role,
                "injection_scan": c.injection_scan,
                "actor_id": c.actor_id,
                "created_at": str(c.created_at),
            }
            for c in calls
        ],
    )
