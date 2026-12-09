"""Opt-in Phase 6 synthetic evidence and verification commands."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from crr.api import Principal, _envelope, _fail, db_session, principal_for
from crr.catalogue_schemas import Identifier
from crr.domain.errors import DomainError
from crr.models import OutboxEvent
from crr.verification_model import VerificationRecord
from crr.verification_schemas import RecordKind, Revision, VerificationWrite
from crr.verification_service import (
    IndependenceRequired,
    RecordStale,
    RecordUnavailable,
    VerificationLedger,
)

router = APIRouter(prefix="/v1/synthetic-verification")
WRITE_SCOPES = {
    "exhibit": "evidence:submit",
    "admission": "evidence:admit",
    "claim": "claims:submit",
    "determination": "verification:determine",
    "reconciliation": "verification:reconcile",
}
REVIEW_KINDS = {"admission", "determination", "reconciliation"}


def _authorize(request: Request, principal: Principal, *scopes: str) -> None:
    if principal.organization_id != request.app.state.verification_development_tenant:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Synthetic verification is unavailable.")
    if "admin:*" not in principal.scopes and not set(scopes) <= principal.scopes:
        _fail(
            request,
            403,
            "SCOPE_REQUIRED",
            "AUTHORIZATION",
            "Required verification scope is missing.",
        )


def _response(
    request: Request,
    ledger: VerificationLedger,
    row: VerificationRecord,
    *,
    show_text: bool = False,
):
    current = ledger.current(row)
    data = {
        "id": row.record_id,
        "revision": row.revision,
        "previous_revision": row.previous_revision,
        "kind": row.kind,
        "report_id": row.report_id,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat(),
        "current": current,
        "state": "CURRENT_SYNTHETIC_RECORD" if current else "HISTORICAL",
        "result": row.result,
    }
    if show_text:
        data["synthetic_text"] = row.request_body["synthetic_text"]
    elif row.kind != "exhibit":
        data["declaration"] = row.request_body
    return _envelope(request, data)


@router.put("/records/{record_id}/{revision}", status_code=201)
def put_record(
    record_id: Identifier,
    revision: Revision,
    body: VerificationWrite,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(principal_for)],
):
    _authorize(request, principal, "executions:read", WRITE_SCOPES[body.kind])
    if (
        body.kind in REVIEW_KINDS
        and principal.actor_id not in request.app.state.synthetic_reviewers
    ):
        _fail(
            request,
            403,
            "SYNTHETIC_REVIEWER_REQUIRED",
            "AUTHORIZATION",
            "The synthetic reviewer is not configured for this tenant.",
        )
    ledger = VerificationLedger(session, principal.organization_id, request.app.state.unit_registry)
    document = body.model_dump(mode="json")

    def replay(prior: VerificationRecord):
        if prior.created_by != principal.actor_id or prior.request_body != document:
            _fail(
                request,
                409,
                "IMMUTABLE_REVISION_EXISTS",
                "DOMAIN_CONFLICT",
                "An immutable record already occupies this revision.",
            )
        response.status_code = 200
        return _response(request, ledger, prior)

    prior = ledger.find(body.kind, record_id, revision)
    if prior is not None:
        return replay(prior)
    try:
        report = ledger.report(ledger.report_id(body), lock=True)
        prior = ledger.find(body.kind, record_id, revision)
        if prior is not None:
            return replay(prior)
        previous = ledger.previous(record_id, revision, body, report, principal.actor_id)
        result = ledger.result(body, report, principal.actor_id)
    except RecordUnavailable as exc:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", str(exc))
    except RecordStale as exc:
        _fail(request, 409, "STALE_VERIFICATION_REVISION", "DOMAIN_CONFLICT", str(exc))
    except IndependenceRequired as exc:
        _fail(request, 403, "INDEPENDENT_SYNTHETIC_REVIEW_REQUIRED", "AUTHORIZATION", str(exc))
    except DomainError as exc:
        _fail(request, 422, exc.code, "VALIDATION_FAILURE", str(exc))
    except SQLAlchemyError:
        session.rollback()
        _fail(
            request, 503, "DATABASE_UNAVAILABLE", "DATABASE_FAILURE", "Database operation failed."
        )

    row = VerificationRecord(
        organization_id=principal.organization_id,
        kind=body.kind,
        record_id=record_id,
        revision=revision,
        previous_revision=previous,
        report_id=report.id,
        event_subject_id=f"svr_{uuid4().hex}",
        request_body=document,
        result=result,
        created_by=principal.actor_id,
        created_at=datetime.now(UTC),
    )
    session.add(row)
    session.add(
        OutboxEvent(
            id=f"evt_{uuid4().hex}",
            event_type=f"synthetic_verification.{row.kind}.recorded",
            event_version=1,
            aggregate_type="SyntheticVerificationRecord",
            aggregate_id=row.event_subject_id,
            aggregate_version=1,
            organization_id=row.organization_id,
            actor_id=row.created_by,
            occurred_at=row.created_at,
            correlation_id=request.state.request_id[:80],
            schema_version="0.1",
            payload={
                "kind": row.kind,
                "id": record_id,
                "revision": revision,
                "report_id": report.id,
            },
            provenance={"source_type": "SYNTHETIC_VERIFICATION"},
        )
    )
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        prior = ledger.find(body.kind, record_id, revision)
        if prior is not None:
            return replay(prior)
        _fail(
            request,
            409,
            "VERIFICATION_CONFLICT",
            "DOMAIN_CONFLICT",
            "A referenced synthetic revision conflicted with the write.",
        )
    except SQLAlchemyError:
        session.rollback()
        _fail(
            request, 503, "DATABASE_UNAVAILABLE", "DATABASE_FAILURE", "Database operation failed."
        )
    return _response(request, ledger, row)


@router.get("/records/{kind}/{record_id}/{revision}")
def get_record(
    kind: RecordKind,
    record_id: Identifier,
    revision: Revision,
    request: Request,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(principal_for)],
):
    _authorize(request, principal, "executions:read", "verification:read")
    if kind == "exhibit":
        _authorize(request, principal, "evidence:read")
    ledger = VerificationLedger(session, principal.organization_id, request.app.state.unit_registry)
    row = ledger.find(kind, record_id, revision)
    if row is None:
        _fail(
            request,
            404,
            "NOT_FOUND",
            "NOT_FOUND",
            "Synthetic verification revision is unavailable.",
        )
    return _response(request, ledger, row, show_text=kind == "exhibit")
