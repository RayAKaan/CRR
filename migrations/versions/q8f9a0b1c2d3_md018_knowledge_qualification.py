"""MD018 G02/G03: knowledge entries, evidence, dependencies, qualifications

Revision ID: q8f9a0b1c2d3
Revises: p7e8f9a0b1c2
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "q8f9a0b1c2d3"
down_revision: str | Sequence[str] | None = "p7e8f9a0b1c2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KNOWLEDGE_STATE_CK = (
    "state IN ('SYNTHETIC', 'SOURCE_RECORDED', 'RESEARCHED_UNQUALIFIED', 'UNDER_REVIEW', "
    "'QUALIFIED_WITHIN_SCOPE', 'SUPERSEDED', 'REJECTED')"
)


def upgrade() -> None:
    # reserved platform organization for source-attributed research knowledge
    op.execute(
        "INSERT INTO organizations (id, name, status, created_at) "
        "VALUES ('__platform__', 'CRR platform research (source-attributed, unqualified)', "
        "'ACTIVE', CURRENT_TIMESTAMP) ON CONFLICT (id) DO NOTHING"
    )

    op.create_table(
        "knowledge_entries",
        sa.Column("record_id", sa.String(80), primary_key=True),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("entry_id", sa.String(80), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("title", sa.String(250), nullable=False, server_default=""),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("family", sa.String(120), nullable=True),
        sa.Column("subfamily", sa.String(120), nullable=True),
        sa.Column("grade", sa.String(120), nullable=True),
        sa.Column("physical_form", sa.String(120), nullable=True),
        sa.Column("material_condition", sa.String(120), nullable=True),
        sa.Column("source_identity", sa.String(250), nullable=True),
        sa.Column("source_revision", sa.String(80), nullable=True),
        sa.Column("access_date", sa.String(20), nullable=True),
        sa.Column("review_status", sa.String(32), nullable=False, server_default="UNREVIEWED"),
        sa.Column("reuse_permissions", sa.JSON(), nullable=False),
        sa.Column("applicability", sa.JSON(), nullable=False),
        sa.Column("supersedes_record_id", sa.String(80), nullable=True),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=True),
        sa.Column("effective_from", AwareDateTime(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(KNOWLEDGE_STATE_CK, name="ck_knowledge_state"),
        sa.CheckConstraint(
            "kind IN ('MATERIAL', 'PROPERTY', 'APPLICATION', "
            "'TRANSFORMATION_SPEC', 'RESEARCH_SOURCE')", name="ck_knowledge_kind",
        ),
        sa.CheckConstraint("revision > 0", name="ck_knowledge_revision_positive"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.UniqueConstraint(
            "organization_id", "kind", "entry_id", "revision", name="uq_knowledge_revision"
        ),
        sa.UniqueConstraint("organization_id", "record_id", name="uq_knowledge_org_record"),
    )
    op.create_index(
        "ix_knowledge_org_kind_state", "knowledge_entries", ["organization_id", "kind", "state"]
    )
    op.create_index("ix_knowledge_material_family", "knowledge_entries", ["family"])
    op.create_index("ix_knowledge_material_grade", "knowledge_entries", ["grade"])

    op.create_table(
        "evidence_records",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("evidence_kind", sa.String(32), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("title", sa.String(250), nullable=False, server_default=""),
        sa.Column("knowledge_record_id", sa.String(80), nullable=True),
        sa.Column("material_record_id", sa.String(80), nullable=True),
        sa.Column("sample_identity", sa.String(120), nullable=True),
        sa.Column("batch_scope", sa.JSON(), nullable=False),
        sa.Column("issuing_organization", sa.String(120), nullable=True),
        sa.Column("observation_date", sa.String(20), nullable=True),
        sa.Column("method", sa.String(120), nullable=True),
        sa.Column("method_revision", sa.String(80), nullable=True),
        sa.Column("test_conditions", sa.JSON(), nullable=False),
        sa.Column("uncertainty", sa.JSON(), nullable=False),
        sa.Column("claims", sa.JSON(), nullable=False),
        sa.Column("applicability", sa.JSON(), nullable=False),
        sa.Column("review_status", sa.String(32), nullable=False, server_default="UNREVIEWED"),
        sa.Column("reuse_permissions", sa.JSON(), nullable=False),
        sa.Column("source_document", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "evidence_kind IN ('TECHNICAL_DATA_SHEET', 'CERTIFICATE_OF_ANALYSIS', 'LAB_REPORT', "
            "'SUPPLIER_DECLARATION', 'PROCESS_OBSERVATION', 'PRODUCTION_TRIAL_RESULT', "
            "'INSPECTION_FINDING', 'REGULATORY_SOURCE', 'EXPERT_ASSESSMENT', "
            "'REVIEWED_NEGATIVE_FINDING')", name="ck_evidence_kind",
        ),
        sa.CheckConstraint(KNOWLEDGE_STATE_CK, name="ck_evidence_state"),
        sa.CheckConstraint("revision > 0", name="ck_evidence_revision_positive"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(
            ["organization_id", "knowledge_record_id"],
            ["knowledge_entries.organization_id", "knowledge_entries.record_id"],
            name="fk_evidence_knowledge",
        ),
        sa.UniqueConstraint("organization_id", "id", name="uq_evidence_org_id"),
    )
    op.create_index(
        "ix_evidence_org_kind", "evidence_records", ["organization_id", "evidence_kind"]
    )
    op.create_index("ix_evidence_material", "evidence_records", ["material_record_id"])

    op.create_table(
        "knowledge_dependencies",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("knowledge_record_id", sa.String(80), nullable=False),
        sa.Column("knowledge_revision", sa.Integer(), nullable=False),
        sa.Column("object_type", sa.String(32), nullable=False),
        sa.Column("object_id", sa.String(80), nullable=False),
        sa.Column("marked_stale_at", AwareDateTime(), nullable=True),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["knowledge_record_id"],
            ["knowledge_entries.record_id"],
            name="fk_dep_knowledge",
        ),
        sa.UniqueConstraint(
            "knowledge_record_id", "object_type", "object_id", name="uq_knowledge_dep"
        ),
    )
    op.create_index(
        "ix_knowledge_dep_object", "knowledge_dependencies", ["object_type", "object_id"]
    )

    op.create_table(
        "qualifications",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("scope", sa.JSON(), nullable=False),
        sa.Column("evidence_ids", sa.JSON(), nullable=False),
        sa.Column("approval_authority", sa.String(120), nullable=True),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('DRAFT', 'PENDING_EVIDENCE', 'UNDER_REVIEW', 'APPROVED_WITHIN_SCOPE', "
            "'REJECTED', 'SUSPENDED', 'EXPIRED', 'SUPERSEDED', 'WITHDRAWN', 'DISPUTED')",
            name="ck_qual_status",
        ),
        sa.CheckConstraint("version > 0", name="ck_qual_version_positive"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.UniqueConstraint("organization_id", "id", name="uq_qual_org_id"),
    )
    op.create_index("ix_qual_org_status", "qualifications", ["organization_id", "status"])

    op.create_table(
        "qualification_reviews",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("qualification_id", sa.String(80), nullable=False),
        sa.Column("decision", sa.String(32), nullable=False),
        sa.Column("reviewer_actor_id", sa.String(80), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence_refs", sa.JSON(), nullable=False),
        sa.Column("applicable_spec_revision", sa.String(80), nullable=True),
        sa.Column("decided_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "decision IN ('APPROVED_WITHIN_SCOPE', 'REJECTED', 'SUSPENDED', 'WITHDRAWN', "
            "'DISPUTED', 'REQUALIFICATION_REQUIRED')", name="ck_qual_review_decision",
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(
            ["organization_id", "qualification_id"],
            ["qualifications.organization_id", "qualifications.id"],
            name="fk_qual_review_qual",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "reviewer_actor_id"], ["actors.organization_id", "actors.id"],
            name="fk_qual_review_actor",
        ),
        sa.UniqueConstraint("organization_id", "id", name="uq_qual_review_org_id"),
    )
    op.create_index(
        "ix_qual_review_qual", "qualification_reviews",
        ["organization_id", "qualification_id"],
    )
    op.create_table(
        "qualification_gap_assessments",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=False),
        sa.Column("hypothesis_id", sa.String(80), nullable=True),
        sa.Column("qualification_id", sa.String(80), nullable=True),
        sa.Column("proposed_scope", sa.JSON(), nullable=False),
        sa.Column("requirement_results", sa.JSON(), nullable=False),
        sa.Column("reusable_evidence", sa.JSON(), nullable=False),
        sa.Column("inapplicable_evidence", sa.JSON(), nullable=False),
        sa.Column("investigation_actions", sa.JSON(), nullable=False),
        sa.Column("suppressed_redundant", sa.JSON(), nullable=False),
        sa.Column("knowledge_revision", sa.String(80), nullable=False, server_default=""),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_gap_org_session",
        ),
        sa.UniqueConstraint("organization_id", "id", name="uq_gap_org_id"),
    )
    op.create_index(
        "ix_gap_session", "qualification_gap_assessments", ["organization_id", "session_id"]
    )


def downgrade() -> None:
    for table in (
        "qualification_gap_assessments",
        "qualification_reviews",
        "qualifications",
        "knowledge_dependencies",
        "evidence_records",
        "knowledge_entries",
    ):
        op.drop_table(table)
    op.execute("DELETE FROM organizations WHERE id = '__platform__'")
