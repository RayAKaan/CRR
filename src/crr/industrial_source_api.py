"""Shared source commands for the development API and Workspace."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from crr import industrial_sources as sources
from crr import recipient_api as api
from crr.api import _envelope, _fail
from crr.domain.errors import DomainError
from crr.intelligence.adapters.registry import FALLBACK_KEY, LAYA_KEY
from crr.intelligence.errors import IntelligenceError
from crr.intelligence.models import ModelStatus
from crr.intelligence.service import default_service

router = APIRouter(prefix="/v1/industrial-sources")
READ = api.READ | {"demands:read"}
WRITE = READ | {"knowledge:write"}
REVIEW = READ | {"qualifications:review", "demands:write"}


class Import(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv_text: str = Field(min_length=1, max_length=64000)
    confirm_synthetic_sharing: StrictBool = False


def import_rows(request, db, principal, body):
    api.require(request, principal, WRITE)
    if body.confirm_synthetic_sharing is not True:
        raise DomainError(
            "Confirm synthetic data and permission to share within this organization."
        )
    now = api._now()
    rows = sources.parse(body.csv_text, now.date())
    return sources.commit(db, lambda: sources.submit(db, principal, rows, now))


def review(request, db, principal, record, body):
    api.require(request, principal, REVIEW)
    return sources.commit(
        db, lambda: sources.decide(request, db, principal, record, body, api._now())
    )


def _invalid(request, exc):
    _fail(request, 409, "SOURCE_BLOCKED", "DOMAIN_CONFLICT", str(exc))


@router.get("")
def get_sources(
    request: Request,
    db: api.DB,
    principal: api.Caller,
    after: str | None = None,
    q: str = "",
    pending: bool = False,
):
    api.require(request, principal, READ)
    try:
        return _envelope(
            request,
            sources.inbox(
                db, principal.organization_id, api._now(), after=after, query=q, pending=pending
            ),
        )
    except DomainError as exc:
        _invalid(request, exc)


@router.post("")
def submit_sources(request: Request, db: api.DB, principal: api.Caller, body: Import):
    try:
        ids = import_rows(request, db, principal, body)
        return _envelope(request, {"record_ids": ids, "authorization": "NONE"})
    except DomainError as exc:
        _invalid(request, exc)


@router.post("/{record}/review")
def decide_source(
    record: str, request: Request, db: api.DB, principal: api.Caller, body: sources.Action
):
    try:
        return _envelope(request, review(request, db, principal, record, body))
    except DomainError as exc:
        _invalid(request, exc)


def advise(request, db, principal, row, provider: str):
    """One optional classification check. No prices, names, site or batch details."""
    api.require(request, principal, WRITE | {"intelligence:advise"})
    suggestion = advisory_hint(
        request, db, principal, provider, "material-classification", "material_class", row.subfamily
    )
    if isinstance(suggestion, str):
        return suggestion
    answer, provider_id = suggestion
    return (
        f"Jev suggestion for {row.subfamily}: {answer}. Declared: {row.family}. "
        f"Provider: {provider_id}. No fields changed."
    )


def advisory_hint(request, db, principal, provider, task, question, label):
    """Only an explicitly requested, pre-registered local task. No model loading."""
    api.require(request, principal, WRITE | {"intelligence:advise"})
    org = principal.organization_id
    try:
        service = default_service()
        if not service.runtime.enabled or service.runtime.is_tenant_disabled(org):
            return "Jev disabled. Check the material family manually."
        if provider == LAYA_KEY:
            # Never load a checkpoint or enable any provider as a side effect of preview.
            adapter = service.adapters.build(LAYA_KEY)
            spec = service.models.require_usable(adapter.model_id, task)
            if (
                spec.status not in {ModelStatus.ADMITTED_DEV, ModelStatus.QUALIFIED_SYNTHETIC}
                or not spec.artifact
                or spec.artifact.revision != adapter.model_revision
                or not getattr(adapter, "is_loaded", False)
            ):
                return "Local Laya unavailable. Check the family manually."
        elif provider != FALLBACK_KEY:
            raise DomainError("Unsupported provider.")
        result = service.advise_durable(
            tenant_id=org,
            task_id=task,
            request_id=request.state.request_id,
            payload={"state_text": label},
            provider_key=provider,
            source_label="SYNTHETIC",
            db=db,
        )
        db.commit()
    except IntelligenceError as exc:
        db.rollback()
        return f"Jev unavailable ({exc.code}). Check the family manually."
    answer = result.answers.get(question)
    if not answer or answer.abstained or answer.unbound or not answer.choice:
        return "Jev abstained. Check the family manually."
    return answer.choice, result.provider_id
