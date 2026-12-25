"""Opt-in synthetic comparisons. API and Workspace use the same scoped operations."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from crr import recipient_discovery as discovery
from crr import recipient_service as service
from crr.api import Principal, _envelope, _fail, db_session, principal_for
from crr.domain.errors import DomainError
from crr.recipient_screen import Lot, Report, parse_recipients

router = APIRouter(prefix="/v1/recipient-comparisons")
DB = Annotated[Session, Depends(db_session)]
Caller = Annotated[Principal, Depends(principal_for)]
READ = {"assessments:compute", "knowledge:read", "qualifications:read"}
WRITE = READ | {"knowledge:write", "qualifications:write"}
REVIEW = READ | {"qualifications:review"}


class Intake(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lot: Lot
    report: Report | None = None
    recipients_csv: str = Field(min_length=1, max_length=64000)


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    decision: Literal["accept", "reject"]
    reason: str = Field(min_length=1, max_length=500)


def _now():
    return datetime.now(UTC)


def require(request, principal, scopes):
    if principal.organization_id != request.app.state.catalogue_development_tenant:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Comparison unavailable.")
    if "admin:*" not in principal.scopes and not scopes.issubset(principal.scopes):
        _fail(
            request, 403, "SCOPE_REQUIRED", "AUTHORIZATION", "Required comparison scopes missing."
        )


def can_discover(principal):
    return "admin:*" in principal.scopes or "demands:read" in principal.scopes


def registry_for(request, principal):
    return request.app.state.unit_registry if can_discover(principal) else None


def load(request, session, principal, ref):
    require(request, principal, READ)
    result = service.comparison(
        session,
        principal.organization_id,
        ref,
        _now(),
        request.app.state.synthetic_reviewers,
        registry_for(request, principal),
    )
    if not result:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Comparison unavailable.")
    return result


def intake(request, session, principal, body):
    require(request, principal, WRITE)
    if isinstance(body, discovery.Submission):
        require(request, principal, {"demands:read"})

    def write():
        now = _now()
        if isinstance(body, discovery.Submission):
            rows, sources = discovery.resolve(
                session, principal.organization_id, body, request.app.state.unit_registry, now
            )
        else:
            rows, sources = parse_recipients(body.recipients_csv), None
        return service.submit(
            session,
            principal.organization_id,
            principal.actor_id,
            now,
            body.lot,
            body.report,
            rows,
            sources,
        )

    try:
        ref = write()
        session.commit()
    except IntegrityError:
        session.rollback()
        # A concurrent identical submission can win the unique key race.
        try:
            ref = write()
            session.commit()
        except IntegrityError:
            session.rollback()
            raise DomainError("Concurrent import conflict. Reload and retry.") from None
    return ref


def decide(request, session, principal, ref, qid, body):
    require(request, principal, REVIEW)
    reviewers = request.app.state.synthetic_reviewers
    if principal.actor_id not in reviewers:
        _fail(request, 403, "SCOPE_REQUIRED", "AUTHORIZATION", "Configured reviewer required.")
    try:
        service.review_recipient(
            session,
            principal.organization_id,
            principal.actor_id,
            _now(),
            reviewers,
            ref,
            qid,
            body.decision == "accept",
            body.reason,
            registry_for(request, principal),
        )
        session.commit()
    except IntegrityError:
        session.rollback()
        raise DomainError("Concurrent review. Reload the comparison.") from None


@router.post("")
def submit_comparison(body: Intake, request: Request, db: DB, principal: Caller):
    try:
        ref = intake(request, db, principal, body)
    except DomainError as exc:
        _fail(request, 422, "INVALID_COMPARISON", "VALIDATION", str(exc))
    return _envelope(request, load(request, db, principal, ref))


@router.get("/{ref}")
def get_comparison(ref: str, request: Request, db: DB, principal: Caller):
    return _envelope(request, load(request, db, principal, ref))


@router.post("/{ref}/reviews/{qid}")
def review_comparison(
    ref: str, qid: str, body: Review, request: Request, db: DB, principal: Caller
):
    try:
        decide(request, db, principal, ref, qid, body)
    except DomainError as exc:
        _fail(request, 409, "COMPARISON_REVIEW_BLOCKED", "DOMAIN_CONFLICT", str(exc))
    return _envelope(request, load(request, db, principal, ref))


@router.post("/discover")
def find_recipients(
    body: discovery.Search,
    request: Request,
    db: DB,
    principal: Caller,
    after: Annotated[str | None, Query(max_length=80)] = None,
):
    require(request, principal, READ | {"demands:read"})
    return _envelope(
        request,
        discovery.search(
            db, principal.organization_id, body, request.app.state.unit_registry, _now(), after
        ),
    )


@router.post("/from-demand")
def compare_discovered(body: discovery.Submission, request: Request, db: DB, principal: Caller):
    try:
        ref = intake(request, db, principal, body)
    except DomainError as exc:
        _fail(request, 409, "DEMAND_COMPARISON_BLOCKED", "DOMAIN_CONFLICT", str(exc))
    return _envelope(request, load(request, db, principal, ref))
