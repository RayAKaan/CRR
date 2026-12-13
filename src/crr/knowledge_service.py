"""MD018 G02 — knowledge service: versioned entries, evidence, retrieval, change impact.

Deterministic. Only QUALIFIED_WITHIN_SCOPE entries may act as authoritative
constraints; SYNTHETIC and unreviewed research are always visibly labeled and
never authorize mandatory requirements. Semantic similarity is never used
here — exact structured retrieval only.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from crr.domain.errors import DomainError
from crr.knowledge_model import (
    AUTHORITATIVE_STATE,
    PLATFORM_ORG,
    EvidenceRecord,
    KnowledgeDependency,
    KnowledgeEntry,
)


class KnowledgeError(DomainError):
    pass


# Allowed lifecycle transitions (approval only via human review at the API layer).
ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "SYNTHETIC": ("SOURCE_RECORDED", "RESEARCHED_UNQUALIFIED", "UNDER_REVIEW", "REJECTED"),
    "SOURCE_RECORDED": ("UNDER_REVIEW", "QUALIFIED_WITHIN_SCOPE", "REJECTED", "SUPERSEDED"),
    "RESEARCHED_UNQUALIFIED": ("UNDER_REVIEW", "REJECTED", "SUPERSEDED"),
    "UNDER_REVIEW": ("QUALIFIED_WITHIN_SCOPE", "REJECTED", "SUPERSEDED"),
    "QUALIFIED_WITHIN_SCOPE": ("SUPERSEDED", "REJECTED"),
    "SUPERSEDED": (),
    "REJECTED": (),
}


def usable_as_authoritative(entry: KnowledgeEntry) -> bool:
    """Only reviewed, in-scope-qualified knowledge constrains mandatory requirements."""
    return entry.state == AUTHORITATIVE_STATE


def _next_revision(db: Session, org: str, kind: str, entry_id: str) -> int:
    current = db.scalar(
        select(func.max(KnowledgeEntry.revision)).where(
            KnowledgeEntry.organization_id == org,
            KnowledgeEntry.kind == kind,
            KnowledgeEntry.entry_id == entry_id,
        )
    )
    return (current or 0) + 1


def create_entry(
    db: Session,
    *,
    org: str,
    actor: str,
    entry_id: str,
    kind: str,
    state: str,
    title: str,
    content: dict[str, Any],
    family: str | None = None,
    subfamily: str | None = None,
    grade: str | None = None,
    physical_form: str | None = None,
    material_condition: str | None = None,
    source_identity: str | None = None,
    source_revision: str | None = None,
    access_date: str | None = None,
    review_status: str = "UNREVIEWED",
    reuse_permissions: dict[str, Any] | None = None,
    applicability: dict[str, Any] | None = None,
    supersedes_record_id: str | None = None,
    platform: bool = False,
    now: datetime | None = None,
) -> KnowledgeEntry:
    now = now or datetime.now(UTC)
    target_org = PLATFORM_ORG if platform else org
    if platform and org != PLATFORM_ORG:
        # platform admission is gated at the API layer (dev tenant + admin scope)
        pass
    if kind == "MATERIAL":
        if not family:
            raise KnowledgeError("MATERIAL entries require a family.")
    rev = _next_revision(db, target_org, kind, entry_id)
    if supersedes_record_id is not None:
        prior = db.scalar(
            select(KnowledgeEntry).where(KnowledgeEntry.record_id == supersedes_record_id)
        )
        if prior is None or prior.organization_id != target_org:
            raise KnowledgeError("supersedes target not found.")
        if prior.state != "SUPERSEDED":
            prior.state = "SUPERSEDED"
            prior.updated_at = now
    label = "SYNTHETIC_DEMO_KNOWLEDGE" if state == "SYNTHETIC" else "CRR_KNOWLEDGE"
    entry = KnowledgeEntry(
        record_id=f"kn_{uuid4().hex[:20]}",
        organization_id=target_org,
        kind=kind,
        entry_id=entry_id,
        revision=rev,
        state=state,
        title=title,
        content=content,
        family=family,
        subfamily=subfamily,
        grade=grade,
        physical_form=physical_form,
        material_condition=material_condition,
        source_identity=source_identity,
        source_revision=source_revision,
        access_date=access_date,
        review_status=review_status,
        reuse_permissions=reuse_permissions or {"share_cross_tenant": False},
        applicability=applicability or {},
        supersedes_record_id=supersedes_record_id,
        provenance={
            "source_type": label,
            "admission": "ADMITTED_AS_" + state,
            "actor_id": actor,
        },
        created_by=actor,
        effective_from=now,
        created_at=now,
        updated_at=now,
    )
    db.add(entry)
    db.flush()
    return entry


def get_exact_revision(
    db: Session, org: str, kind: str, entry_id: str, revision: int
) -> KnowledgeEntry:
    entry = db.scalar(
        select(KnowledgeEntry).where(
            KnowledgeEntry.organization_id == org,
            KnowledgeEntry.kind == kind,
            KnowledgeEntry.entry_id == entry_id,
            KnowledgeEntry.revision == revision,
        )
    )
    if entry is None:
        raise KnowledgeError("knowledge revision not found.")
    return entry


def search(
    db: Session,
    *,
    org: str,
    kind: str | None = None,
    state: str | None = None,
    family: str | None = None,
    grade: str | None = None,
    physical_form: str | None = None,
    q: str | None = None,
    include_platform: bool = True,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[KnowledgeEntry], int]:
    """Indexed structured search with explicit completeness/truncation metadata.

    Platform research entries are readable (not reusable cross-tenant unless
    reuse_permissions allow) when include_platform is set.
    """
    base = select(KnowledgeEntry).where(
        (KnowledgeEntry.organization_id == org)
        | (KnowledgeEntry.organization_id == PLATFORM_ORG if include_platform else False)
    )
    if kind:
        base = base.where(KnowledgeEntry.kind == kind)
    if state:
        base = base.where(KnowledgeEntry.state == state)
    if family:
        base = base.where(KnowledgeEntry.family == family)
    if grade:
        base = base.where(KnowledgeEntry.grade == grade)
    if physical_form:
        base = base.where(KnowledgeEntry.physical_form == physical_form)
    if q:
        like = f"%{q}%"
        base = base.where(
            (KnowledgeEntry.title.ilike(like))
            | (KnowledgeEntry.entry_id.ilike(like))
            | (KnowledgeEntry.family.ilike(like))
            | (KnowledgeEntry.grade.ilike(like))
        )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(
            KnowledgeEntry.organization_id,
            KnowledgeEntry.kind,
            KnowledgeEntry.entry_id,
            KnowledgeEntry.revision,
        )
        .limit(limit)
        .offset(offset)
    ).all()
    return rows, int(total)


def transition_state(
    db: Session,
    *,
    record_id: str,
    org: str,
    new_state: str,
    actor: str,
    now: datetime | None = None,
) -> KnowledgeEntry:
    now = now or datetime.now(UTC)
    entry = db.scalar(select(KnowledgeEntry).where(KnowledgeEntry.record_id == record_id))
    if entry is None or (entry.organization_id != org and entry.organization_id != PLATFORM_ORG):
        raise KnowledgeError("knowledge entry not found.")
    if new_state not in ALLOWED_TRANSITIONS.get(entry.state, ()):
        raise KnowledgeError(f"illegal knowledge state transition {entry.state} -> {new_state}.")
    entry.state = new_state
    entry.review_status = "REVIEWED" if new_state == AUTHORITATIVE_STATE else entry.review_status
    entry.updated_at = now
    db.flush()
    # a state change is a knowledge change: mark dependents stale
    mark_dependents_stale(db, record_id, entry.revision, now=now)
    return entry


def register_dependency(
    db: Session, *, record_id: str, revision: int, object_type: str, object_id: str, now: datetime
) -> None:
    exists = db.scalar(
        select(KnowledgeDependency).where(
            KnowledgeDependency.knowledge_record_id == record_id,
            KnowledgeDependency.object_type == object_type,
            KnowledgeDependency.object_id == object_id,
        )
    )
    if exists is None:
        db.add(
            KnowledgeDependency(
                id=f"dep_{uuid4().hex[:20]}",
                knowledge_record_id=record_id,
                knowledge_revision=revision,
                object_type=object_type,
                object_id=object_id,
                marked_stale_at=None,
                created_at=now,
            )
        )


def mark_dependents_stale(
    db: Session, record_id: str, revision: int, *, now: datetime
) -> list[str]:
    """Mark all derived objects depending on this knowledge revision as stale.

    Historical revisions remain retrievable; existing decision receipts keep
    their original applicable revision (never silently rewritten).
    """
    deps = db.scalars(
        select(KnowledgeDependency).where(KnowledgeDependency.knowledge_record_id == record_id)
    ).all()
    marked = []
    for dep in deps:
        dep.marked_stale_at = now
        marked.append(f"{dep.object_type}:{dep.object_id}")
    db.flush()
    return marked


def create_evidence(
    db: Session,
    *,
    org: str,
    actor: str,
    id_: str,
    evidence_kind: str,
    state: str,
    now: datetime | None = None,
    **fields: Any,
) -> EvidenceRecord:
    now = now or datetime.now(UTC)
    if db.scalar(
        select(EvidenceRecord).where(
            EvidenceRecord.organization_id == org, EvidenceRecord.id == id_
        )
    ):
        raise KnowledgeError("evidence id already exists.")
    rec = EvidenceRecord(
        id=id_,
        organization_id=org,
        evidence_kind=evidence_kind,
        revision=1,
        state=state,
        provenance={
            "source_type": "SYNTHETIC_DEMO_EVIDENCE" if state == "SYNTHETIC" else "CRR_EVIDENCE",
            "actor_id": actor,
        },
        created_by=actor,
        created_at=now,
        updated_at=now,
        **fields,
    )
    db.add(rec)
    db.flush()
    return rec


# ---------------------------------------------------------------------------
# Synthetic fixtures: five contrasting material families, unmistakably synthetic
# ---------------------------------------------------------------------------

SYNTHETIC_FIXTURES: list[dict[str, Any]] = [
    {
        "entry_id": "mat_hdpe_synthetic",
        "family": "polymer",
        "subfamily": "polyethylene",
        "grade": "HDPE-SYNTH-DEMO",
        "physical_form": "offcut_sheets",
        "material_condition": "clean_sorted",
        "title": "SYNTHETIC demo HDPE offcut",
        "content": {
            "composition": {"polymer": "HDPE (synthetic placeholder)"},
            "additives": [],
            "contaminants": [],
            "processing_history": "demo extrusion (synthetic)",
            "intended_applications": ["demo molding"],
            "handling_storage": ["keep dry (demo)"],
            "note": "SYNTHETIC fixture; not a real grade; never qualified",
        },
    },
    {
        "entry_id": "mat_pp_synthetic",
        "family": "polymer",
        "subfamily": "polypropylene",
        "grade": "PP-SYNTH-DEMO",
        "physical_form": "granules",
        "material_condition": "virgin_demo",
        "title": "SYNTHETIC demo PP granules",
        "content": {
            "composition": {"polymer": "PP (synthetic placeholder)"},
            "note": "SYNTHETIC fixture",
        },
    },
    {
        "entry_id": "mat_al_synthetic",
        "family": "metal",
        "subfamily": "aluminium",
        "grade": "AL-SYNTH-DEMO",
        "physical_form": "swarf",
        "material_condition": "oily_demo",
        "title": "SYNTHETIC demo aluminium swarf",
        "content": {
            "composition": {"aluminium": "Al alloy (synthetic placeholder)"},
            "note": "SYNTHETIC fixture",
        },
    },
    {
        "entry_id": "mat_cardboard_synthetic",
        "family": "paper_cardboard",
        "subfamily": "corrugated",
        "grade": "CARD-SYNTH-DEMO",
        "physical_form": "bales",
        "material_condition": "dry_demo",
        "title": "SYNTHETIC demo cardboard bales",
        "content": {
            "composition": {"fibre": "recycled fibre (synthetic placeholder)"},
            "note": "SYNTHETIC fixture",
        },
    },
    {
        "entry_id": "mat_agri_synthetic",
        "family": "agricultural_byproducts",
        "subfamily": "straw",
        "grade": "AGRI-SYNTH-DEMO",
        "physical_form": "bales",
        "material_condition": "field_dry_demo",
        "title": "SYNTHETIC demo agricultural residue",
        "content": {
            "composition": {"lignocellulose": "straw (synthetic placeholder)"},
            "note": "SYNTHETIC fixture",
        },
    },
]

# Source-attributed research examples — RESEARCHED_UNQUALIFIED, never authoritative.
RESEARCH_SOURCES: list[dict[str, Any]] = [
    {
        "entry_id": "research_isa95_concepts",
        "title": "ISA-95 / IEC 62264 enterprise-control integration concepts (public summary)",
        "source_identity": "ISA-95 / IEC 62264 (standard family; public concept summaries)",
        "source_revision": "edition as published",
        "access_date": "2026-12-10",
        "content": {
            "concepts": [
                "level 0-4 equipment hierarchy",
                "activity models for manufacturing operations",
            ],
            "applicability_note": (
                "Concepts only; no formal conformity or certification is claimed; "
                "normative text is not reproduced."
            ),
        },
    },
    {
        "entry_id": "research_epcis_concepts",
        "title": "GS1 EPCIS event-based traceability concepts (public summary)",
        "source_identity": "GS1 EPCIS (public concept documentation)",
        "source_revision": "as published",
        "access_date": "2026-12-10",
        "content": {
            "concepts": ["what/when/where/why event model", "epcis querying"],
            "applicability_note": "Concepts only; no conformity claim.",
        },
    },
    {
        "entry_id": "research_17025_concepts",
        "title": "ISO/IEC 17025 laboratory competence concepts (public summary)",
        "source_identity": "ISO/IEC 17025 (public concept summaries)",
        "source_revision": "as published",
        "access_date": "2026-12-10",
        "content": {
            "concepts": [
                "competence of laboratory personnel",
                "validity of results",
                "scope of accreditation vs applicability of a specific test",
            ],
            "applicability_note": "Accreditation of a lab does not make every test applicable; "
            "each test's scope must be checked. No certification claimed.",
        },
    },
]


def load_synthetic_fixtures(
    db: Session, *, org: str, actor: str, now: datetime | None = None
) -> list[str]:
    now = now or datetime.now(UTC)
    ids = []
    for fx in SYNTHETIC_FIXTURES:
        if db.scalar(
            select(KnowledgeEntry).where(
                KnowledgeEntry.organization_id == org,
                KnowledgeEntry.kind == "MATERIAL",
                KnowledgeEntry.entry_id == fx["entry_id"],
                KnowledgeEntry.revision == 1,
            )
        ):
            continue
        e = create_entry(
            db,
            org=org,
            actor=actor,
            kind="MATERIAL",
            state="SYNTHETIC",
            entry_id=fx["entry_id"],
            title=fx["title"],
            content=fx["content"],
            family=fx["family"],
            subfamily=fx["subfamily"],
            grade=fx["grade"],
            physical_form=fx["physical_form"],
            material_condition=fx["material_condition"],
            now=now,
        )
        ids.append(e.record_id)
    return ids


def load_research_sources(db: Session, *, actor: str, now: datetime | None = None) -> list[str]:
    """Platform-level, source-attributed, RESEARCHED_UNQUALIFIED research records."""
    now = now or datetime.now(UTC)
    ids = []
    for rs in RESEARCH_SOURCES:
        if db.scalar(
            select(KnowledgeEntry).where(
                KnowledgeEntry.organization_id == PLATFORM_ORG,
                KnowledgeEntry.kind == "RESEARCH_SOURCE",
                KnowledgeEntry.entry_id == rs["entry_id"],
                KnowledgeEntry.revision == 1,
            )
        ):
            continue
        e = create_entry(
            db,
            org=PLATFORM_ORG,
            actor=actor,
            kind="RESEARCH_SOURCE",
            state="RESEARCHED_UNQUALIFIED",
            entry_id=rs["entry_id"],
            title=rs["title"],
            content=rs["content"],
            source_identity=rs["source_identity"],
            source_revision=rs["source_revision"],
            access_date=rs["access_date"],
            platform=True,
            now=now,
        )
        ids.append(e.record_id)
    return ids
