"""R06 - Durable Cloud API surface (/v1/cloud/durable/*).

Additive, tenant-scoped, scope-gated endpoints over the PostgreSQL-backed
durable job layer in crr.cloud_durable. The legacy in-memory /v1/cloud/*
surface is preserved for lightweight tests; this surface provides actual durable
execution with transactional claiming and ownership fencing.

Workers claim with a short transaction, execute outside it, then publish results
with the fencing token so a stale worker can never overwrite a newer attempt.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from crr.cloud_durable import (
    DISPATCH,
    CloudJobRow,
    DurableJobError,
    StaleOwnershipError,
    cancel_job,
    claim_next_job,
    complete_job,
    dispatch,
    fail_job,
    recover_expired_leases,
    submit_job_durable,
)

router = APIRouter()


def _api():
    from crr import api

    return api


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def _fail(request: Request, status: int, code: str, category: str, message: str):
    from fastapi.responses import JSONResponse

    return JSONResponse(
        {"error": {"code": code, "category": category, "message": message}}, status_code=status
    )


def _envelope(request: Request, data: Any):
    return {"data": data, "request_id": request.headers.get("x-request-id", "")}


def _now() -> datetime:
    return datetime.now(UTC)


def _row_data(row: CloudJobRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "organization_id": row.organization_id,
        "kind": row.kind,
        "status": row.status,
        "attempts": row.attempts,
        "max_attempts": row.max_attempts,
        "result": row.result,
        "error": row.error,
        "lease_owner": row.lease_owner,
        "lease_expires_at": row.lease_expires_at.isoformat() if row.lease_expires_at else None,
        "fencing_token": row.fencing_token,
        "idempotency_key": row.idempotency_key,
        "created_at": row.created_at.isoformat(),
        "updated_at": row.updated_at.isoformat(),
    }


class DurableJobSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=80)
    kind: str = Field(min_length=1, max_length=40)
    payload: dict[str, Any] = Field(default_factory=dict)
    max_attempts: int = Field(default=3, ge=1, le=10)


class DurableComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fencing_token: int = Field(ge=1)
    result: dict[str, Any] = Field(default_factory=dict)


class DurableFail(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fencing_token: int = Field(ge=1)
    error: str = Field(max_length=2000)
    retryable: bool = True


@router.post("/v1/cloud/durable/jobs")
def submit(
    body: DurableJobSubmit,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:write"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    key = (idempotency_key or "").strip()
    if not key:
        return _fail(
            request,
            422,
            "IDEMPOTENCY_KEY_REQUIRED",
            "VALIDATION",
            "Durable submission requires an Idempotency-Key.",
        )
    try:
        row = submit_job_durable(
            session,
            id=body.id,
            organization_id=principal.organization_id,
            kind=body.kind,
            payload=body.payload,
            idempotency_key=key,
            max_attempts=body.max_attempts,
            now=_now(),
        )
    except DurableJobError as exc:
        session.rollback()
        return _fail(request, 422, "JOB_INVALID", "VALIDATION", str(exc))
    session.commit()
    return _envelope(request, _row_data(row))


@router.get("/v1/cloud/durable/jobs")
def list_jobs(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
):
    rows = session.scalars(
        select(CloudJobRow)
        .where(CloudJobRow.organization_id == principal.organization_id)
        .order_by(CloudJobRow.created_at)
    ).all()
    return _envelope(request, [_row_data(r) for r in rows])


@router.get("/v1/cloud/durable/jobs/{job_id}")
def get_job(
    job_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:read"))],
):
    row = session.scalar(
        select(CloudJobRow).where(
            CloudJobRow.organization_id == principal.organization_id, CloudJobRow.id == job_id
        )
    )
    if row is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "job not found.")
    return _envelope(request, _row_data(row))


@router.post("/v1/cloud/durable/claim")
def claim(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
    worker_id: str = "worker",
    kinds: str = ",".join(sorted(DISPATCH)),
    lease_seconds: int = 60,
):
    supported = [k.strip() for k in kinds.split(",") if k.strip()]
    claimed = claim_next_job(
        session,
        worker_id=worker_id,
        supported_kinds=supported,
        organization_id=principal.organization_id,
        lease_seconds=lease_seconds,
        now=_now(),
    )
    session.commit()  # release the row lock before executing
    return _envelope(request, {"claimed": claimed})


@router.post("/v1/cloud/durable/jobs/{job_id}/execute")
def execute_claimed(
    job_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
):
    """Execute a previously-claimed job and publish the result under fencing.

    The caller must already own the job (a claim); this endpoint re-reads the
    payload, runs the fixed dispatch operation, and completes with the CURRENT
    fencing token only if this worker still owns the attempt.
    """
    row = session.scalar(
        select(CloudJobRow).where(
            CloudJobRow.organization_id == principal.organization_id, CloudJobRow.id == job_id
        )
    )
    if row is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "job not found.")
    if row.status != "RUNNING":
        return _fail(
            request,
            409,
            "NOT_RUNNING",
            "DOMAIN_CONFLICT",
            "job must be claimed (RUNNING) before execution.",
        )
    token = row.fencing_token
    kind, payload = row.kind, row.payload
    session.commit()  # do not hold a transaction across computation
    try:
        result = dispatch(kind, payload)
    except Exception as exc:  # noqa: BLE001
        fail_job(
            session,
            job_id=job_id,
            fencing_token=token,
            error=f"{type(exc).__name__}: {exc}",
            retryable=True,
        )
        session.commit()
        return _fail(request, 502, "EXECUTION_FAILED", "EXECUTION", "job execution failed.")
    try:
        complete_job(session, job_id=job_id, fencing_token=token, result=result)
        session.commit()
    except StaleOwnershipError:
        session.rollback()
        return _fail(
            request,
            409,
            "STALE_OWNER",
            "DOMAIN_CONFLICT",
            "result rejected: worker no longer owns this attempt.",
        )
    return _envelope(request, {"id": job_id, "result": result})


@router.post("/v1/cloud/durable/jobs/{job_id}/complete")
def complete(
    job_id: str,
    body: DurableComplete,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
):
    try:
        complete_job(
            session, job_id=job_id, fencing_token=body.fencing_token, result=body.result, now=_now()
        )
    except StaleOwnershipError as exc:
        session.rollback()
        return _fail(request, 409, "STALE_OWNER", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, {"id": job_id, "status": "SUCCEEDED"})


@router.post("/v1/cloud/durable/jobs/{job_id}/fail")
def fail(
    job_id: str,
    body: DurableFail,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:work"))],
):
    try:
        status = fail_job(
            session,
            job_id=job_id,
            fencing_token=body.fencing_token,
            error=body.error,
            retryable=body.retryable,
            now=_now(),
        )
    except StaleOwnershipError as exc:
        session.rollback()
        return _fail(request, 409, "STALE_OWNER", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, {"id": job_id, "status": status})


@router.post("/v1/cloud/durable/jobs/{job_id}/cancel")
def cancel(
    job_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:write"))],
):
    row = session.scalar(
        select(CloudJobRow).where(
            CloudJobRow.organization_id == principal.organization_id, CloudJobRow.id == job_id
        )
    )
    if row is None:
        return _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "job not found.")
    try:
        status = cancel_job(session, job_id=job_id, now=_now())
    except DurableJobError as exc:
        session.rollback()
        return _fail(request, 409, "CANCEL_REJECTED", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, {"id": job_id, "status": status})


@router.post("/v1/cloud/durable/recover")
def recover(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("cloud:admin"))],
):
    actions = recover_expired_leases(session, now=_now())
    session.commit()
    return _envelope(request, {"recovery": actions})
