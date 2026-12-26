"""MD018 G02 — knowledge API (versioned, scoped, tenant-isolated).

Reads: knowledge:read. Tenant knowledge admission: knowledge:write.
Platform research admission: knowledge:write + dev-tenant gate (mirrors the
existing catalogue admission model). State transitions toward qualification:
knowledge:review (human). No unrestricted admission endpoint exists.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from crr import knowledge_service as ks
from crr import resource_paths
from crr.application_discovery import discover_applications
from crr.knowledge_model import PLATFORM_ORG, EvidenceRecord, KnowledgeEntry
from crr.knowledge_schemas import EvidenceInput, KnowledgeEntryInput, KnowledgeSearchInput
from crr.knowledge_service import KnowledgeError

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


def _require_dev_tenant(request: Request, org: str) -> None:
    """Platform research admission is gated to the configured synthetic dev tenant."""
    allowed = getattr(request.app.state, "catalogue_development_tenant", None)
    if allowed != org:
        from crr.domain.errors import DomainError

        raise DomainError("Platform knowledge admission requires the configured synthetic tenant.")


def _entry_data(e: KnowledgeEntry) -> dict[str, Any]:
    return {
        "record_id": e.record_id,
        "organization_id": e.organization_id,
        "kind": e.kind,
        "entry_id": e.entry_id,
        "revision": e.revision,
        "state": e.state,
        "title": e.title,
        "content": e.content,
        "family": e.family,
        "subfamily": e.subfamily,
        "grade": e.grade,
        "physical_form": e.physical_form,
        "material_condition": e.material_condition,
        "source_identity": e.source_identity,
        "source_revision": e.source_revision,
        "access_date": e.access_date,
        "review_status": e.review_status,
        "reuse_permissions": e.reuse_permissions,
        "applicability": e.applicability,
        "supersedes_record_id": e.supersedes_record_id,
        "authoritative_usable": ks.usable_as_authoritative(e),
        "provenance": e.provenance,
        "created_at": e.created_at.isoformat(),
    }


@router.post("/v1/knowledge/entries")
def create_entry(
    body: KnowledgeEntryInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:write"))],
):
    if resource_paths.VERSION in body.content:
        if (
            body.platform
            or body.state != "SYNTHETIC"
            or principal.organization_id
            != getattr(request.app.state, "catalogue_development_tenant", None)
        ):
            _fail(request, 403, "AUTHORIZATION_FAILURE", "AUTHORIZATION", "Synthetic tenant only.")
        try:
            resource_paths.profile(body.kind, body.content)
            if not all(
                x and x.strip() for x in (body.source_identity, body.source_revision, body.title)
            ):
                raise ValueError
        except ValueError:
            _fail(
                request, 422, "INVALID_PROFILE", "VALIDATION", "Check resource profile and sources."
            )
    if body.platform:
        # platform research admission is dev-tenant gated, like the catalogue
        try:
            _require_dev_tenant(request, principal.organization_id)
        except Exception as exc:
            _fail(request, 403, "AUTHORIZATION_FAILURE", "AUTHORIZATION", str(exc))
        target_actor = principal.actor_id
    else:
        target_actor = principal.actor_id
    try:
        e = ks.create_entry(
            session,
            org=principal.organization_id,
            actor=target_actor,
            entry_id=body.entry_id,
            kind=body.kind,
            state=body.state,
            title=body.title,
            content=body.content,
            family=body.family,
            subfamily=body.subfamily,
            grade=body.grade,
            physical_form=body.physical_form,
            material_condition=body.material_condition,
            source_identity=body.source_identity,
            source_revision=body.source_revision,
            access_date=body.access_date,
            review_status=body.review_status,
            reuse_permissions=body.reuse_permissions,
            applicability=body.applicability,
            supersedes_record_id=body.supersedes_record_id,
            platform=body.platform,
            now=_now(),
        )
    except KnowledgeError as exc:
        session.rollback()
        _fail(request, 422, "KNOWLEDGE_DOMAIN", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, _entry_data(e))


@router.post("/v1/knowledge/search")
def search_entries(
    body: KnowledgeSearchInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
):
    rows, total = ks.search(
        session,
        org=principal.organization_id,
        kind=body.kind,
        state=body.state,
        family=body.family,
        grade=body.grade,
        physical_form=body.physical_form,
        q=body.q,
        limit=body.limit,
        offset=body.offset,
    )
    return _envelope(
        request,
        {
            "results": [_entry_data(r) for r in rows],
            "completeness": {
                "total_matching": total,
                "returned": len(rows),
                "limit": body.limit,
                "offset": body.offset,
                "truncated": body.offset + len(rows) < total,
                "disclosure": "Structured indexed search; semantic similarity is not used "
                "and never establishes material equivalence.",
            },
        },
    )


@router.get("/v1/knowledge/entries/{record_id}")
def get_entry(
    record_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
):
    e = session.scalar(select(KnowledgeEntry).where(KnowledgeEntry.record_id == record_id))
    if e is None or (
        e.organization_id != principal.organization_id and e.organization_id != PLATFORM_ORG
    ):
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Knowledge entry not found.")
    if e.organization_id != principal.organization_id and not (e.reuse_permissions or {}).get(
        "share_cross_tenant"
    ):
        _fail(
            request,
            403,
            "REUSE_NOT_PERMITTED",
            "AUTHORIZATION",
            "This knowledge record does not permit cross-tenant reuse.",
        )
    return _envelope(request, _entry_data(e))


@router.get("/v1/knowledge/entries/{entry_id}/revisions/{revision}")
def get_revision(
    entry_id: str,
    revision: int,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
    kind: str = "MATERIAL",
):
    try:
        e = ks.get_exact_revision(session, principal.organization_id, kind, entry_id, revision)
    except KnowledgeError:
        # fall back to platform scope
        try:
            e = ks.get_exact_revision(session, PLATFORM_ORG, kind, entry_id, revision)
        except KnowledgeError:
            _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Knowledge revision not found.")
    return _envelope(request, _entry_data(e))


@router.post("/v1/knowledge/entries/{record_id}/transition")
def transition(
    record_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:review"))],
    new_state: str = "UNDER_REVIEW",
):
    try:
        e = ks.transition_state(
            session,
            record_id=record_id,
            org=principal.organization_id,
            new_state=new_state,
            actor=principal.actor_id,
            now=_now(),
        )
    except KnowledgeError as exc:
        session.rollback()
        _fail(request, 422, "KNOWLEDGE_TRANSITION_REJECTED", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, _entry_data(e))


@router.post("/v1/knowledge/evidence")
def create_evidence(
    body: EvidenceInput,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:write"))],
):
    try:
        rec = ks.create_evidence(
            session,
            org=principal.organization_id,
            actor=principal.actor_id,
            id_=body.id,
            evidence_kind=body.evidence_kind,
            state=body.state,
            now=_now(),
            title=body.title,
            knowledge_record_id=body.knowledge_record_id,
            material_record_id=body.material_record_id,
            sample_identity=body.sample_identity,
            batch_scope=body.batch_scope,
            issuing_organization=body.issuing_organization,
            observation_date=body.observation_date,
            method=body.method,
            method_revision=body.method_revision,
            test_conditions=body.test_conditions,
            uncertainty=body.uncertainty,
            claims=body.claims,
            applicability=body.applicability,
            review_status=body.review_status,
            reuse_permissions=body.reuse_permissions,
            source_document=body.source_document,
        )
    except KnowledgeError as exc:
        session.rollback()
        _fail(request, 422, "EVIDENCE_DOMAIN", "DOMAIN_CONFLICT", str(exc))
    session.commit()
    return _envelope(request, _evidence_data(rec))


def _evidence_data(r: EvidenceRecord) -> dict[str, Any]:
    return {
        "id": r.id,
        "evidence_kind": r.evidence_kind,
        "revision": r.revision,
        "state": r.state,
        "title": r.title,
        "knowledge_record_id": r.knowledge_record_id,
        "material_record_id": r.material_record_id,
        "sample_identity": r.sample_identity,
        "batch_scope": r.batch_scope,
        "issuing_organization": r.issuing_organization,
        "observation_date": r.observation_date,
        "method": r.method,
        "method_revision": r.method_revision,
        "test_conditions": r.test_conditions,
        "uncertainty": r.uncertainty,
        "claims": r.claims,
        "applicability": r.applicability,
        "review_status": r.review_status,
        "reuse_permissions": r.reuse_permissions,
        "source_document": r.source_document,
        "provenance": r.provenance,
    }


@router.get("/v1/knowledge/evidence/{evidence_id}")
def get_evidence(
    evidence_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
):
    r = session.scalar(
        select(EvidenceRecord).where(
            EvidenceRecord.organization_id == principal.organization_id,
            EvidenceRecord.id == evidence_id,
        )
    )
    if r is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Evidence record not found.")
    return _envelope(request, _evidence_data(r))


@router.post("/v1/knowledge/fixtures/load")
def load_fixtures(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:write"))],
):
    """Load the unmistakably-SYNTHETIC demo material fixtures (idempotent)."""
    ids = ks.load_synthetic_fixtures(
        session, org=principal.organization_id, actor=principal.actor_id, now=_now()
    )
    session.commit()
    return _envelope(
        request,
        {
            "loaded_record_ids": ids,
            "label": "SYNTHETIC_DEMO_KNOWLEDGE",
            "authoritative_usable": False,
            "families": [
                "polymer/HDPE",
                "polymer/PP",
                "metal/aluminium",
                "paper_cardboard",
                "agricultural_byproducts",
            ],
        },
    )


@router.post("/v1/knowledge/research/load")
def load_research(
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:write"))],
):
    """Load source-attributed RESEARCHED_UNQUALIFIED platform research records."""
    try:
        _require_dev_tenant(request, principal.organization_id)
    except Exception as exc:
        _fail(request, 403, "AUTHORIZATION_FAILURE", "AUTHORIZATION", str(exc))
    ids = ks.load_research_sources(session, actor=principal.actor_id, now=_now())
    session.commit()
    return _envelope(
        request,
        {
            "loaded_record_ids": ids,
            "state": "RESEARCHED_UNQUALIFIED",
            "authoritative_usable": False,
            "note": "Source-attributed research; applicability must be verified before use; "
            "no standard conformity or certification is claimed.",
        },
    )


@router.get("/v1/knowledge/impact/{record_id}")
def change_impact(
    record_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
):
    from crr.knowledge_model import KnowledgeDependency

    deps = session.scalars(
        select(KnowledgeDependency).where(KnowledgeDependency.knowledge_record_id == record_id)
    ).all()
    return _envelope(
        request,
        {
            "knowledge_record_id": record_id,
            "affected": [
                {
                    "object_type": d.object_type,
                    "object_id": d.object_id,
                    "knowledge_revision": d.knowledge_revision,
                    "marked_stale_at": d.marked_stale_at.isoformat() if d.marked_stale_at else None,
                }
                for d in deps
            ],
            "note": "Historical revisions stay retrievable; receipts keep their original "
            "applicable revision and are never silently rewritten.",
        },
    )


@router.get("/v1/knowledge/materials/{record_id}/applications")
def explore_applications(
    record_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
):
    """Explore synthetic uses in the configured development tenant, even without demand."""
    org = principal.organization_id
    if getattr(request.app.state, "catalogue_development_tenant", None) != org:
        _fail(request, 403, "AUTHORIZATION_FAILURE", "AUTHORIZATION", "Development tenant only.")
    result = discover_applications(session, org=org, material_id=record_id, now=_now())
    if result is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Current synthetic material not found.")
    return _envelope(request, result)


@router.get("/v1/knowledge/resource-paths/{record_id}")
def resource_discovery(
    record_id: str,
    request: Request,
    session: Annotated[Any, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("knowledge:read"))],
):
    org = principal.organization_id
    if org != getattr(request.app.state, "catalogue_development_tenant", None):
        _fail(request, 403, "AUTHORIZATION_FAILURE", "AUTHORIZATION", "Development tenant only.")
    data = resource_paths.discover(session, org, record_id, _now())
    if data is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Current synthetic profile not found.")
    return _envelope(request, data)
