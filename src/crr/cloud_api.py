"""MD018-FINAL-CLOSURE FC07 — Cloud durable async execution + interop API.

Developer/worker-facing versioned surface over cloud_jobs.py:
- idempotent job submission, claim (scope-checked, HUMAN_REQUIRED never
  auto-claimed), complete (retry or terminal), cancel;
- worker recovery matrix endpoint (crash-safe requeue/fail);
- exact usage accounting where an unrecorded meter is UNKNOWN, never zero;
- full webhook outbox (plan/attempt/list) with https-only endpoints;
- external AI-agent interop (authorized, read-only, injection-scanned,
  usage-attributed);
- synthetic ERP/MES/QMS/LIMS fixtures (labeled, no real system contacted).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field

from crr.cloud_jobs import (
    CloudError,
    DeliveryEndpoint,
    authorize_agent_call,
    cancel_job,
    claim_next_job,
    complete_job,
    plan_deliveries,
    record_delivery_attempt,
    recover_interrupted_jobs,
    scan_agent_content,
    submit_job,
)
from crr.integration_fixtures import fixture, list_systems

router = APIRouter()


def _api():
    from crr import api

    return api


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def _now() -> datetime:
    return datetime.now(UTC)


def _fail(request: Request, status: int, code: str, category: str, message: str):
    from fastapi.responses import JSONResponse

    return JSONResponse(
        {"error": {"code": code, "category": category, "message": message}},
        status_code=status,
    )


def _envelope(request: Request, data: Any):
    return {"data": data, "request_id": request.headers.get("x-request-id", "")}


def _runtime(request: Request):
    rt = getattr(request.app.state, "cloud_runtime", None)
    if rt is None:
        from crr.cloud_jobs import CloudRuntime

        rt = CloudRuntime()
        request.app.state.cloud_runtime = rt
    return rt


def _job_data(j) -> dict[str, Any]:
    return {
        "id": j.id,
        "organization_id": j.organization_id,
        "kind": j.kind,
        "status": j.status.value,
        "attempts": j.attempts,
        "max_attempts": j.max_attempts,
        "result": j.result,
        "error": j.error,
        "idempotency_key": j.idempotency_key,
        "created_at": j.created_at.isoformat(),
        "updated_at": j.updated_at.isoformat(),
    }


class JobSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    kind: str = Field(min_length=1, max_length=40)
    payload: dict[str, Any] = Field(default_factory=dict)


class JobComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result: dict[str, Any] | None = None
    error: str | None = Field(default=None, max_length=2000)


class EndpointRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1, max_length=500)
    event_types: list[str] = Field(min_length=1)


class AgentCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_id: str = Field(min_length=1, max_length=80)
    surface: str = Field(min_length=1, max_length=80)
    content: str = Field(default="", max_length=20000)


@router.post("/v1/cloud/jobs")
def submit(
    body: JobSubmit,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:write"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    rt = _runtime(request)
    key = (idempotency_key or "").strip()
    if not key:
        return _fail(
            request,
            422,
            "IDEMPOTENCY_KEY_REQUIRED",
            "VALIDATION",
            "Job submission requires an Idempotency-Key.",
        )
    try:
        job = submit_job(
            rt.jobs,
            id=body.id,
            organization_id=principal.organization_id,
            kind=body.kind,
            payload=body.payload,
            idempotency_key=key,
        )
    except CloudError as exc:
        return _fail(request, 422, "JOB_INVALID", "VALIDATION", str(exc))
    return _envelope(request, _job_data(job))


@router.get("/v1/cloud/jobs")
def list_jobs(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
):
    rt = _runtime(request)
    org = principal.organization_id
    return _envelope(request, [_job_data(j) for j in rt.jobs if j.organization_id == org])


@router.get("/v1/cloud/jobs/{job_id}")
def get_job(
    job_id: str,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
):
    rt = _runtime(request)
    job = next(
        (j for j in rt.jobs if j.organization_id == principal.organization_id and j.id == job_id),
        None,
    )
    if job is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "job not found.")
    return _envelope(request, _job_data(job))


@router.post("/v1/cloud/jobs/next/claim")
def claim_next(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
):
    rt = _runtime(request)
    job = claim_next_job(
        rt.jobs, organization_id=principal.organization_id, allowed_scopes=principal.scopes
    )
    if job is None:
        return _envelope(request, {"claimed": None})
    return _envelope(request, {"claimed": _job_data(job)})


@router.post("/v1/cloud/jobs/{job_id}/complete")
def complete(
    job_id: str,
    body: JobComplete,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
):
    rt = _runtime(request)
    job = next(
        (j for j in rt.jobs if j.organization_id == principal.organization_id and j.id == job_id),
        None,
    )
    if job is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "job not found.")
    try:
        complete_job(job, result=body.result, error=body.error)
    except CloudError as exc:
        return _fail(request, 409, "ILLEGAL_TRANSITION", "DOMAIN_CONFLICT", str(exc))
    return _envelope(request, _job_data(job))


@router.post("/v1/cloud/jobs/{job_id}/cancel")
def cancel(
    job_id: str,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:write"))],
):
    rt = _runtime(request)
    job = next(
        (j for j in rt.jobs if j.organization_id == principal.organization_id and j.id == job_id),
        None,
    )
    if job is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "job not found.")
    try:
        cancel_job(job)
    except CloudError as exc:
        return _fail(request, 409, "ILLEGAL_TRANSITION", "DOMAIN_CONFLICT", str(exc))
    return _envelope(request, _job_data(job))


@router.post("/v1/cloud/recover")
def recover(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:admin"))],
    stale_after_seconds: float = 300.0,
):
    """Worker recovery matrix: requeue stale RUNNING jobs with attempts
    remaining, fail those with attempts exhausted, never touch terminal jobs."""
    rt = _runtime(request)
    actions = recover_interrupted_jobs(rt.jobs, stale_after_seconds=stale_after_seconds, now=_now())
    # only this tenant's jobs are reported (no cross-tenant disclosure)
    org = principal.organization_id
    visible = {
        k: v
        for k, v in actions.items()
        if any(j.id == k and j.organization_id == org for j in rt.jobs)
    }
    return _envelope(request, {"recovery": visible})


@router.get("/v1/cloud/usage")
def usage(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
    meter: str | None = None,
):
    rt = _runtime(request)
    return _envelope(request, rt.usage_report(principal.organization_id, meter))


@router.post("/v1/cloud/usage/record")
def usage_record(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
    meter: str,
    amount: str,
):
    rt = _runtime(request)
    try:
        rec = rt.ledger.record(
            organization_id=principal.organization_id, meter=meter, amount=amount
        )
    except CloudError as exc:
        return _fail(request, 409, "USAGE_REJECTED", "DOMAIN_CONFLICT", str(exc))
    return _envelope(
        request,
        {
            "meter": rec.meter,
            "amount": str(rec.amount),
            "total": str(rt.ledger.total(principal.organization_id, meter)),
        },
    )


@router.post("/v1/cloud/endpoints")
def register_endpoint(
    body: EndpointRegister,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:write"))],
):
    rt = _runtime(request)
    try:
        ep = DeliveryEndpoint(url=body.url, event_types=frozenset(body.event_types))
    except CloudError as exc:
        return _fail(request, 422, "ENDPOINT_INVALID", "VALIDATION", str(exc))
    rt.endpoints.append(ep)
    return _envelope(request, {"url": ep.url, "event_types": sorted(ep.event_types)})


@router.post("/v1/cloud/outbox/plan")
def outbox_plan(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:write"))],
    event: dict[str, Any],
):
    rt = _runtime(request)
    if "id" not in event or "event_type" not in event:
        return _fail(
            request, 422, "EVENT_INVALID", "VALIDATION", "event requires id and event_type."
        )
    created = plan_deliveries(
        rt.deliveries,
        organization_id=principal.organization_id,
        event=event,
        endpoints=rt.endpoints,
    )
    return _envelope(
        request,
        [
            {"id": d.id, "event_id": d.event_id, "endpoint_url": d.endpoint_url, "status": d.status}
            for d in created
        ],
    )


@router.get("/v1/cloud/outbox")
def outbox_list(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
):
    rt = _runtime(request)
    org = principal.organization_id
    return _envelope(
        request,
        [
            {
                "id": d.id,
                "event_id": d.event_id,
                "endpoint_url": d.endpoint_url,
                "status": d.status,
                "attempts": d.attempts,
                "idempotency_key": d.idempotency_key,
            }
            for d in rt.deliveries
            if d.organization_id == org
        ],
    )


@router.post("/v1/cloud/outbox/{delivery_id}/attempt")
def outbox_attempt(
    delivery_id: str,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
    delivered: bool,
):
    rt = _runtime(request)
    d = next(
        (
            x
            for x in rt.deliveries
            if x.organization_id == principal.organization_id and x.id == delivery_id
        ),
        None,
    )
    if d is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "delivery not found.")
    record_delivery_attempt(d, delivered=delivered)
    return _envelope(request, {"id": d.id, "status": d.status, "attempts": d.attempts})


@router.post("/v1/cloud/agent/call")
def agent_call(
    body: AgentCall,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("agent:call"))],
):
    """External AI-agent interop: authorized, read-only, injection-scanned,
    usage-attributed. Retrieved content is untrusted evidence only."""
    rt = _runtime(request)
    agent = next(
        (
            a
            for a in rt.agents
            if a.agent_id == body.agent_id and a.organization_id == principal.organization_id
        ),
        None,
    )
    if agent is None:
        return _fail(
            request,
            403,
            "AGENT_UNKNOWN",
            "AUTHORIZATION",
            "unknown agent identity for this tenant; UNKNOWN blocks authorization.",
        )
    try:
        authorize_agent_call(agent, surface=body.surface, ledger=rt.ledger)
        scan = scan_agent_content(body.content)
    except CloudError as exc:
        return _fail(request, 403, "AGENT_DENIED", "AUTHORIZATION", str(exc))
    return _envelope(
        request,
        {
            "authorized": True,
            "surface": body.surface,
            "injection_scan": scan,
            "note": "agent content is untrusted evidence; advisory only",
        },
    )


@router.get("/v1/interop/fixtures")
def interop_systems(request: Request):
    return _envelope(request, {"systems": list_systems(), "synthetic_only": True})


@router.get("/v1/interop/fixtures/{system}")
def interop_fixture(
    system: str,
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
):
    try:
        return _envelope(request, fixture(system))
    except ValueError as exc:
        return _fail(request, 422, "UNKNOWN_SYSTEM", "VALIDATION", str(exc))
