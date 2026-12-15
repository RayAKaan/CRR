"""MD018 G02 — industrial knowledge infrastructure (persistent, versioned).

Reuses the existing catalogue concepts (append-only, revisioned, dev-gated
admission) and extends them into a general versioned knowledge registry:

- knowledge_entries: MATERIAL / PROPERTY / APPLICATION / TRANSFORMATION_SPEC /
  RESEARCH_SOURCE entries, each with an explicit lifecycle state, revision,
  provenance, source identity, reuse permissions and supersession links.
  Platform research entries live under the reserved '__platform__' organization;
  tenant entries under the owning organization. No automatic cross-tenant sharing.
- evidence_records: documents and observations (TDS, CoA, lab reports, supplier
  declarations, trial results, inspection findings, negative findings, ...) with
  sample/batch identity, method, conditions, uncertainty and preserved source info.
- knowledge_dependencies: change-impact edges from a knowledge revision to
  derived objects (hypotheses, sessions, programmes, receipts, assessments).

Lifecycle states (single vocabulary, aligned with existing admission terms):
  SYNTHETIC, SOURCE_RECORDED, RESEARCHED_UNQUALIFIED, UNDER_REVIEW,
  QUALIFIED_WITHIN_SCOPE, SUPERSEDED, REJECTED.
Only QUALIFIED_WITHIN_SCOPE entries may act as authoritative constraints;
SYNTHETIC is unmistakably labeled and never authorizes anything.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base

PLATFORM_ORG = "__platform__"

KNOWLEDGE_STATES = (
    "SYNTHETIC",
    "SOURCE_RECORDED",
    "RESEARCHED_UNQUALIFIED",
    "UNDER_REVIEW",
    "QUALIFIED_WITHIN_SCOPE",
    "SUPERSEDED",
    "REJECTED",
)

KNOWLEDGE_KINDS = (
    "MATERIAL",
    "PROPERTY",
    "APPLICATION",
    "TRANSFORMATION_SPEC",
    "RESEARCH_SOURCE",
)

EVIDENCE_KINDS = (
    "TECHNICAL_DATA_SHEET",
    "CERTIFICATE_OF_ANALYSIS",
    "LAB_REPORT",
    "SUPPLIER_DECLARATION",
    "PROCESS_OBSERVATION",
    "PRODUCTION_TRIAL_RESULT",
    "INSPECTION_FINDING",
    "REGULATORY_SOURCE",
    "EXPERT_ASSESSMENT",
    "REVIEWED_NEGATIVE_FINDING",
)

# Only this state may serve as an authoritative physical/technical constraint.
AUTHORITATIVE_STATE = "QUALIFIED_WITHIN_SCOPE"


class KnowledgeEntry(Base):
    """One versioned knowledge record. Append-only per (org, kind, entry_id)."""

    __tablename__ = "knowledge_entries"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "kind", "entry_id", "revision", name="uq_knowledge_revision"
        ),
        UniqueConstraint("organization_id", "record_id", name="uq_knowledge_org_record"),
        CheckConstraint(
            "state IN ('SYNTHETIC', 'SOURCE_RECORDED', 'RESEARCHED_UNQUALIFIED', 'UNDER_REVIEW', "
            "'QUALIFIED_WITHIN_SCOPE', 'SUPERSEDED', 'REJECTED')",
            name="ck_knowledge_state",
        ),
        CheckConstraint(
            "kind IN ('MATERIAL', 'PROPERTY', 'APPLICATION', "
            "'TRANSFORMATION_SPEC', 'RESEARCH_SOURCE')",
            name="ck_knowledge_kind",
        ),
        CheckConstraint("revision > 0", name="ck_knowledge_revision_positive"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        Index("ix_knowledge_org_kind_state", "organization_id", "kind", "state"),
        Index("ix_knowledge_material_family", "family"),
        Index("ix_knowledge_material_grade", "grade"),
    )

    record_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    entry_id: Mapped[str] = mapped_column(String(80), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="SYNTHETIC")
    title: Mapped[str] = mapped_column(String(250), nullable=False, default="")
    # Structured payload (validated by knowledge_schemas per kind).
    content: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    # Indexed material facets (kind = MATERIAL); used for structured retrieval.
    family: Mapped[str | None] = mapped_column(String(120), nullable=True)
    subfamily: Mapped[str | None] = mapped_column(String(120), nullable=True)
    grade: Mapped[str | None] = mapped_column(String(120), nullable=True)
    physical_form: Mapped[str | None] = mapped_column(String(120), nullable=True)
    material_condition: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Source attribution (research records): identity, revision, access date.
    source_identity: Mapped[str | None] = mapped_column(String(250), nullable=True)
    source_revision: Mapped[str | None] = mapped_column(String(80), nullable=True)
    access_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNREVIEWED")
    reuse_permissions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    applicability: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    supersedes_record_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    effective_from: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class EvidenceRecord(Base):
    """A document or observation; presence of a document is not truth of its claims."""

    __tablename__ = "evidence_records"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_evidence_org_id"),
        CheckConstraint(
            "evidence_kind IN ('TECHNICAL_DATA_SHEET', 'CERTIFICATE_OF_ANALYSIS', 'LAB_REPORT', "
            "'SUPPLIER_DECLARATION', 'PROCESS_OBSERVATION', 'PRODUCTION_TRIAL_RESULT', "
            "'INSPECTION_FINDING', 'REGULATORY_SOURCE', 'EXPERT_ASSESSMENT', "
            "'REVIEWED_NEGATIVE_FINDING')",
            name="ck_evidence_kind",
        ),
        CheckConstraint(
            "state IN ('SYNTHETIC', 'SOURCE_RECORDED', 'RESEARCHED_UNQUALIFIED', 'UNDER_REVIEW', "
            "'QUALIFIED_WITHIN_SCOPE', 'SUPERSEDED', 'REJECTED')",
            name="ck_evidence_state",
        ),
        CheckConstraint("revision > 0", name="ck_evidence_revision_positive"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "knowledge_record_id"],
            ["knowledge_entries.organization_id", "knowledge_entries.record_id"],
            name="fk_evidence_knowledge",
        ),
        Index("ix_evidence_org_kind", "organization_id", "evidence_kind"),
        Index("ix_evidence_material", "material_record_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    evidence_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="SOURCE_RECORDED")
    title: Mapped[str] = mapped_column(String(250), nullable=False, default="")
    # What the evidence is about.
    knowledge_record_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    material_record_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    sample_identity: Mapped[str | None] = mapped_column(String(120), nullable=True)
    batch_scope: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    issuing_organization: Mapped[str | None] = mapped_column(String(120), nullable=True)
    observation_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    method: Mapped[str | None] = mapped_column(String(120), nullable=True)
    method_revision: Mapped[str | None] = mapped_column(String(80), nullable=True)
    test_conditions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    uncertainty: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    # The claims the document makes (kept separate from what is verified).
    claims: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    applicability: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNREVIEWED")
    reuse_permissions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    # Original source information, preserved verbatim.
    source_document: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class KnowledgeDependency(Base):
    """Change-impact edge: a knowledge revision affects a derived object."""

    __tablename__ = "knowledge_dependencies"
    __table_args__ = (
        UniqueConstraint(
            "knowledge_record_id", "object_type", "object_id", name="uq_knowledge_dep"
        ),
        ForeignKeyConstraint(
            ["knowledge_record_id"], ["knowledge_entries.record_id"], name="fk_dep_knowledge"
        ),
        Index("ix_knowledge_dep_object", "object_type", "object_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    knowledge_record_id: Mapped[str] = mapped_column(String(80), nullable=False)
    knowledge_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    object_type: Mapped[str] = mapped_column(String(32), nullable=False)
    object_id: Mapped[str] = mapped_column(String(80), nullable=False)
    marked_stale_at: Mapped[datetime | None] = mapped_column(AwareDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
