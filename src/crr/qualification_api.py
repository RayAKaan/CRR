"""MD018 G03 — qualification API (versioned, scoped, tenant-isolated).

Reads/assessments: qualifications:read / qualifications:assess.
Scope creation and evidence linking: qualifications:write.
Review/approval: qualifications:review — human actors only; Genesis, Jev and
external agents can never approve a qualification.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from crr import qualification_service as qs
from crr.knowledge import knowledge_revision
from crr.knowledge_model import EvidenceRecord
from crr.qualification_model import Qualification, QualificationGapAssessment, QualificationReview
from crr.qualification_service import QualificationError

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


class QualificationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    scope: dict[str, Any] = Field(min_length=1)


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(
        pattern="^(APPROVED_WITHIN_SCOPE|REJECTED|SUSPENDED|WITHDRAWN|DISPUTED|REQUALIFICATION_REQUIRED)$"
    )
    reason: str = Field(min_length=1, max_length=4000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=50)
    applicable_spec_revision: str | None = Field(default=None, max_length=80)


class EvidenceLinkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_ids: list[str] = Field(min_length=1, max_length=50)


class EvaluateInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirements: list[dict[str, Any]] = Field(min_length=1, max_length=200)
    evidence_ids: list[str] = Field(default_factory=list, max_length=200)


class TransferGapInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proposed_scope: dict[str, Any] = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list, max_length=200)


class GapInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=80)
    proposed_scope: dict[str, Any] = Field(min_length=1)
    requirements: list[dict[str, Any]] = Field(default_factory=list, max_length=200)
    evidence_ids: list[str] = Field(default_factory=list, max_length=200)
    hypothesis_id: str | None = Field(default=None, max_length=80)


def _qual_data(q: Qualification) -> dict[str, Any]:
    return {
        "id": q.id,
        "version": q.version,
        "status": q.status,
        "scope": q.scope,
        "evidence_ids": q.evidence_ids,
        "approval_authority": q.approval_authority,
        "provenance": q.provenance,
        "created_at": q.created_at.isoformat(),
        "updated_at": q.updated_at.isoformat(),
    }


def _get_qual(session, org: str, id_: str, request: Request) -> Qualification:
    q = session.scalar(
        select(Qualification).where(Qualification.organization_id == org, Qualification.id == id_)
    )
    if q is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Qualification not found.")
    return q


@router.post("/v1/qualifications")
def create_qualification(
    body: QualificationInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:write"))],
):
    try:
        q = qs.create_qualification(
            session,
            org=principal.organization_id,
            actor=principal.actor_id,
            id_=body.id,
            scope=body.scope,
            now=_now(),
        )
    except QualificationError as exc:
        session.rollback()
        _fail(request, 409, "QUAL_DOMAIN", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, _qual_data(q))


@router.get("/v1/qualifications")
def list_qualifications(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:read"))],
):
    rows = session.scalars(
        select(Qualification)
        .where(Qualification.organization_id == principal.organization_id)
        .order_by(Qualification.id)
    ).all()
    return _envelope(request, [_qual_data(q) for q in rows])


@router.get("/v1/qualifications/{qual_id}")
def get_qualification(
    qual_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:read"))],
):
    return _envelope(
        request, _qual_data(_get_qual(session, principal.organization_id, qual_id, request))
    )


@router.post("/v1/qualifications/{qual_id}/evidence")
def link_evidence(
    qual_id: str,
    body: EvidenceLinkInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:write"))],
):
    q = _get_qual(session, principal.organization_id, qual_id, request)
    for eid in body.evidence_ids:
        ev = session.scalar(
            select(EvidenceRecord).where(
                EvidenceRecord.organization_id == principal.organization_id,
                EvidenceRecord.id == eid,
            )
        )
        if ev is None:
            session.rollback()
            _fail(request, 404, "NOT_FOUND", "NOT_FOUND", f"Evidence {eid} not found.")
    q.evidence_ids = sorted(set(q.evidence_ids or []) | set(body.evidence_ids))
    q.status = "PENDING_EVIDENCE" if q.status == "DRAFT" else q.status
    q.updated_at = _now()
    session.commit()
    return _envelope(request, _qual_data(q))


@router.post("/v1/qualifications/{qual_id}/review")
def review(
    qual_id: str,
    body: ReviewInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:review"))],
):
    """Authorized human review decision. Never callable by Genesis/Jev/agents."""
    try:
        rev = qs.review_qualification(
            session,
            org=principal.organization_id,
            qualification_id=qual_id,
            reviewer_actor=principal.actor_id,
            decision=body.decision,
            reason=body.reason,
            evidence_refs=body.evidence_refs,
            spec_revision=body.applicable_spec_revision,
            now=_now(),
        )
    except QualificationError as exc:
        session.rollback()
        _fail(request, 409, "QUAL_REVIEW_REJECTED", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(
        request,
        {
            "id": rev.id,
            "qualification_id": rev.qualification_id,
            "decision": rev.decision,
            "reviewer_actor_id": rev.reviewer_actor_id,
            "reason": rev.reason,
            "evidence_refs": rev.evidence_refs,
            "applicable_spec_revision": rev.applicable_spec_revision,
            "decided_at": rev.decided_at.isoformat(),
        },
    )


@router.get("/v1/qualifications/{qual_id}/reviews")
def list_reviews(
    qual_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:read"))],
):
    _get_qual(session, principal.organization_id, qual_id, request)
    rows = session.scalars(
        select(QualificationReview).where(
            QualificationReview.organization_id == principal.organization_id,
            QualificationReview.qualification_id == qual_id,
        )
    ).all()
    return _envelope(
        request,
        [
            {
                "id": r.id,
                "decision": r.decision,
                "reviewer_actor_id": r.reviewer_actor_id,
                "reason": r.reason,
                "evidence_refs": r.evidence_refs,
                "applicable_spec_revision": r.applicable_spec_revision,
                "decided_at": r.decided_at.isoformat(),
            }
            for r in rows
        ],
    )


@router.post("/v1/qualifications/evaluate")
def evaluate(
    body: EvaluateInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:assess"))],
):
    """Deterministic requirement-level specification compatibility evaluation."""
    evs = []
    for eid in body.evidence_ids:
        ev = session.scalar(
            select(EvidenceRecord).where(
                EvidenceRecord.organization_id == principal.organization_id,
                EvidenceRecord.id == eid,
            )
        )
        if ev is not None:
            evs.append(ev)
    results = [
        qs.evaluate_requirement(req, evs, request.app.state.unit_registry, _now())
        for req in body.requirements
    ]
    return _envelope(
        request,
        {
            "results": results,
            "outcomes": {o: sum(1 for r in results if r["outcome"] == o) for o in qs.OUTCOMES},
            "disclosure": "Deterministic comparison only; missing mandatory evidence is UNKNOWN, "
            "never PASS; preferred failures are reported separately from mandatory ones.",
        },
    )


@router.post("/v1/qualifications/{qual_id}/transfer-gap")
def transfer_gap(
    qual_id: str,
    body: TransferGapInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:assess"))],
):
    q = _get_qual(session, principal.organization_id, qual_id, request)
    evs = (
        session.scalars(
            select(EvidenceRecord).where(
                EvidenceRecord.organization_id == principal.organization_id,
                EvidenceRecord.id.in_(body.evidence_ids or q.evidence_ids),
            )
        ).all()
        if (body.evidence_ids or q.evidence_ids)
        else []
    )
    result = qs.assess_transfer_gap(q, body.proposed_scope, evs, _now())
    return _envelope(request, result)


@router.post("/v1/qualifications/gap-assess")
def gap_assess(
    body: GapInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:assess"))],
):
    """Persisted, attributable gap assessment linked to a Genesis session."""
    from crr.genesis_model import DiscoverySession

    sess = session.scalar(
        select(DiscoverySession).where(
            DiscoverySession.organization_id == principal.organization_id,
            DiscoverySession.id == body.session_id,
        )
    )
    if sess is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Discovery session not found.")
    evs = (
        session.scalars(
            select(EvidenceRecord).where(
                EvidenceRecord.organization_id == principal.organization_id,
                EvidenceRecord.id.in_(body.evidence_ids),
            )
        ).all()
        if body.evidence_ids
        else []
    )
    try:
        gap = qs.assess_gap(
            session,
            org=principal.organization_id,
            session_id=body.session_id,
            proposed_scope=body.proposed_scope,
            requirements=body.requirements,
            evidence=evs,
            registry=request.app.state.unit_registry,
            knowledge_revision=knowledge_revision(),
            hypothesis_id=body.hypothesis_id,
            now=_now(),
        )
    except QualificationError as exc:
        session.rollback()
        _fail(request, 422, "GAP_INVALID", "VALIDATION", str(exc))
    session.commit()
    return _envelope(
        request,
        {
            "id": gap.id,
            "session_id": gap.session_id,
            "hypothesis_id": gap.hypothesis_id,
            "requirement_results": gap.requirement_results,
            "reusable_evidence": gap.reusable_evidence,
            "inapplicable_evidence": gap.inapplicable_evidence,
            "investigation_actions": gap.investigation_actions,
            "suppressed_redundant": gap.suppressed_redundant,
            "knowledge_revision": gap.knowledge_revision,
        },
    )


@router.get("/v1/qualifications/gaps/{gap_id}")
def get_gap(
    gap_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("qualifications:read"))],
):
    g = session.scalar(
        select(QualificationGapAssessment).where(
            QualificationGapAssessment.organization_id == principal.organization_id,
            QualificationGapAssessment.id == gap_id,
        )
    )
    if g is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Gap assessment not found.")
    return _envelope(
        request,
        {
            "id": g.id,
            "session_id": g.session_id,
            "requirement_results": g.requirement_results,
            "investigation_actions": g.investigation_actions,
            "suppressed_redundant": g.suppressed_redundant,
            "knowledge_revision": g.knowledge_revision,
            "created_at": g.created_at.isoformat(),
        },
    )
