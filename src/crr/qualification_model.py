"""MD018 G03 — Qualification Capital persistence.

- qualifications: scope-specific qualification records (never universal).
- qualification_reviews: append-only human review/approval history.
- qualification_gap_assessments: attributable derived assessments linked to
  Genesis hypotheses/sessions (derived — never mutates canonical records).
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
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base

QUALIFICATION_STATES = (
    "DRAFT",
    "PENDING_EVIDENCE",
    "UNDER_REVIEW",
    "APPROVED_WITHIN_SCOPE",
    "REJECTED",
    "SUSPENDED",
    "EXPIRED",
    "SUPERSEDED",
    "WITHDRAWN",
    "DISPUTED",
)

REVIEW_DECISIONS = (
    "APPROVED_WITHIN_SCOPE",
    "REJECTED",
    "SUSPENDED",
    "WITHDRAWN",
    "DISPUTED",
    "REQUALIFICATION_REQUIRED",
)


class Qualification(Base):
    """A qualification is valid only within its recorded scope."""

    __tablename__ = "qualifications"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_qual_org_id"),
        CheckConstraint(
            "status IN ('DRAFT', 'PENDING_EVIDENCE', 'UNDER_REVIEW', 'APPROVED_WITHIN_SCOPE', "
            "'REJECTED', 'SUSPENDED', 'EXPIRED', 'SUPERSEDED', 'WITHDRAWN', 'DISPUTED')",
            name="ck_qual_status",
        ),
        CheckConstraint("version > 0", name="ck_qual_version_positive"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        Index("ix_qual_org_status", "organization_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    # Scope: material family/grade, supplier, supplier site, receiving org/facility,
    # application, process, equipment, spec revision, batch/sample scope, test methods,
    # validity period, approval authority.
    scope: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    evidence_ids: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    approval_authority: Mapped[str | None] = mapped_column(String(120), nullable=True)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class QualificationReview(Base):
    """Append-only review history. Approval only by an authorized human actor."""

    __tablename__ = "qualification_reviews"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_qual_review_org_id"),
        CheckConstraint(
            "decision IN ('APPROVED_WITHIN_SCOPE', 'REJECTED', 'SUSPENDED', 'WITHDRAWN', "
            "'DISPUTED', 'REQUALIFICATION_REQUIRED')",
            name="ck_qual_review_decision",
        ),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "qualification_id"],
            ["qualifications.organization_id", "qualifications.id"],
            name="fk_qual_review_qual",
        ),
        ForeignKeyConstraint(
            ["organization_id", "reviewer_actor_id"],
            ["actors.organization_id", "actors.id"],
            name="fk_qual_review_actor",
        ),
        Index("ix_qual_review_qual", "organization_id", "qualification_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    qualification_id: Mapped[str] = mapped_column(String(80), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_actor_id: Mapped[str] = mapped_column(String(80), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_refs: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    applicable_spec_revision: Mapped[str | None] = mapped_column(String(80), nullable=True)
    decided_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class QualificationGapAssessment(Base):
    """Derived, attributable assessment — never mutates canonical records."""

    __tablename__ = "qualification_gap_assessments"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_gap_org_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_gap_org_session",
        ),
        Index("ix_gap_session", "organization_id", "session_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str] = mapped_column(String(80), nullable=False)
    hypothesis_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    qualification_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    proposed_scope: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    requirement_results: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    reusable_evidence: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    inapplicable_evidence: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    investigation_actions: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    suppressed_redundant: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    knowledge_revision: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
