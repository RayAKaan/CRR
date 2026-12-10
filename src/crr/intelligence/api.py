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
