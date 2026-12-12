"""MD018 genesis foundation: intents, sessions, hypotheses, budgets, programmes

Revision ID: o6d7e8f9a0b1
Revises: h1a2b3c4d5e6
Create Date: 2026-12-10
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime, ExactDecimal

revision: str = "o6d7e8f9a0b1"
down_revision: Union[str, Sequence[str], None] = "h1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ORG_FK = sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"])


def actor_fk(name: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["organization_id", "created_by"],
        ["actors.organization_id", "actors.id"],
        name=name,
    )


def session_fk(name: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["organization_id", "session_id"],
        ["discovery_sessions.organization_id", "discovery_sessions.id"],
        name=name,
    )


def upgrade() -> None:
    op.create_table(
        "industrial_intents",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("objective_text", sa.Text(), nullable=False),
        sa.Column("economic_perspective", sa.String(16), nullable=False, server_default="BUYER"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="SAR"),
        sa.Column("time_horizon_days", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("scope", sa.JSON(), nullable=False),
        sa.Column("hard_constraints", sa.JSON(), nullable=False),
        sa.Column("investigation_budget", sa.JSON(), nullable=False),
        sa.Column("data_permissions", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="ACTIVE"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("valid_from", AwareDateTime(), nullable=False),
        sa.Column("valid_until", AwareDateTime(), nullable=True),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint("economic_perspective IN ('BUYER', 'SUPPLIER')", name="ck_intents_perspective"),
        sa.CheckConstraint("status IN ('ACTIVE', 'PAUSED', 'RETIRED')", name="ck_intents_status"),
        sa.CheckConstraint("time_horizon_days > 0", name="ck_intents_horizon_positive"),
        ORG_FK,
        actor_fk("fk_intents_org_actor"),
        sa.UniqueConstraint("organization_id", "id", name="uq_intents_org_id"),
    )
    op.create_index("ix_intents_org_status", "industrial_intents", ["organization_id", "status"])

    op.create_table(
        "discovery_sessions",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("intent_id", sa.String(80), nullable=True),
        sa.Column("objective", sa.JSON(), nullable=False),
        sa.Column("bounds", sa.JSON(), nullable=False),
        sa.Column("knowledge_revision", sa.String(80), nullable=False, server_default=""),
        sa.Column("status", sa.String(24), nullable=False, server_default="ACTIVE"),
        sa.Column("state", sa.JSON(), nullable=False),
        sa.Column("coverage_disclosure", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'PAUSED', 'COMPLETED', 'CANCELLED')", name="ck_sessions_status"
        ),
        ORG_FK,
        actor_fk("fk_sessions_org_actor"),
        sa.UniqueConstraint("organization_id", "id", name="uq_sessions_org_id"),
    )
    op.create_index("ix_sessions_org_status", "discovery_sessions", ["organization_id", "status"])

    op.create_table(
        "opportunity_hypotheses",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=False),
        sa.Column("hypothesis_kind", sa.String(40), nullable=False),
        sa.Column("subject", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="SPECULATIVE"),
        sa.Column("evaluation", sa.JSON(), nullable=False),
        sa.Column("blockers", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('SPECULATIVE', 'SUPPORTED', 'REJECTED', 'UNRESOLVED')",
            name="ck_hypotheses_status",
        ),
        ORG_FK,
        session_fk("fk_hypotheses_org_session"),
        sa.UniqueConstraint("organization_id", "id", name="uq_hypotheses_org_id"),
    )
    op.create_index("ix_hypotheses_session", "opportunity_hypotheses", ["organization_id", "session_id"])

    op.create_table(
        "investigation_budgets",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=True),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("total_amount", ExactDecimal(), nullable=False),
        sa.Column("reserved_amount", ExactDecimal(), nullable=False, server_default="0"),
        sa.Column("consumed_amount", ExactDecimal(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(24), nullable=False, server_default="OPEN"),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "total_amount >= 0 AND reserved_amount >= 0 AND consumed_amount >= 0 "
            "AND reserved_amount + consumed_amount <= total_amount",
            name="ck_budgets_amounts",
        ),
        sa.CheckConstraint("status IN ('OPEN', 'CLOSED')", name="ck_budgets_status"),
        ORG_FK,
        actor_fk("fk_budgets_org_actor"),
        sa.UniqueConstraint("organization_id", "id", name="uq_budgets_org_id"),
    )

    op.create_table(
        "budget_reservations",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("budget_id", sa.String(80), nullable=False),
        sa.Column("action_id", sa.String(80), nullable=True),
        sa.Column("idempotency_key", sa.String(120), nullable=False),
        sa.Column("amount", ExactDecimal(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="RESERVED"),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_reservations_amount_positive"),
        sa.CheckConstraint("status IN ('RESERVED', 'CONSUMED', 'RELEASED')", name="ck_reservations_status"),
        ORG_FK,
        sa.ForeignKeyConstraint(
            ["organization_id", "budget_id"],
            ["investigation_budgets.organization_id", "investigation_budgets.id"],
            name="fk_reservations_org_budget",
        ),
        sa.UniqueConstraint("idempotency_key", name="uq_reservations_idempotency_key"),
    )
    op.create_index("ix_reservations_budget", "budget_reservations", ["organization_id", "budget_id"])

    op.create_table(
        "investigation_actions",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=False),
        sa.Column("action_type", sa.String(40), nullable=False),
        sa.Column("prerequisites", sa.JSON(), nullable=False),
        sa.Column("authority", sa.String(40), nullable=False, server_default="PLATFORM"),
        sa.Column("cost_amount", ExactDecimal(), nullable=False, server_default="0"),
        sa.Column("cost_currency", sa.String(3), nullable=False, server_default="SAR"),
        sa.Column("status", sa.String(24), nullable=False, server_default="PROPOSED"),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "action_type IN ('DETERMINISTIC_SEARCH', 'OPTIMIZATION', 'RETRIEVAL', "
            "'DOCUMENT_COMPARISON', 'HUMAN_CLARIFICATION', 'EXPERT_REVIEW', "
            "'LAB_QUALIFICATION_PROPOSAL', 'PROCESSING_TRIAL_PROPOSAL', 'STOP')",
            name="ck_actions_type",
        ),
        sa.CheckConstraint(
            "status IN ('PROPOSED', 'RESERVED', 'RUNNING', 'DONE', 'FAILED', 'CANCELLED')",
            name="ck_actions_status",
        ),
        sa.CheckConstraint("cost_amount >= 0", name="ck_actions_cost_nonnegative"),
        ORG_FK,
        session_fk("fk_actions_org_session"),
        sa.UniqueConstraint("organization_id", "id", name="uq_actions_org_id"),
    )
    op.create_index("ix_actions_session", "investigation_actions", ["organization_id", "session_id"])

    op.create_table(
        "opportunity_programmes",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=False),
        sa.Column("ranked_opportunities", sa.JSON(), nullable=False),
        sa.Column("rejected", sa.JSON(), nullable=False),
        sa.Column("unresolved", sa.JSON(), nullable=False),
        sa.Column("coverage_disclosure", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="DRAFT"),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint("status IN ('DRAFT', 'DECIDED', 'ARCHIVED')", name="ck_programmes_status"),
        ORG_FK,
        session_fk("fk_programmes_org_session"),
        sa.UniqueConstraint("organization_id", "id", name="uq_programmes_org_id"),
    )

    op.create_table(
        "decision_receipts",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=False),
        sa.Column("programme_id", sa.String(80), nullable=False),
        sa.Column("decision", sa.String(24), nullable=False),
        sa.Column("approver_actor_id", sa.String(80), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "decision IN ('APPROVED', 'REJECTED', 'DEFERRED')", name="ck_receipts_decision"
        ),
        ORG_FK,
        session_fk("fk_receipts_org_session"),
        sa.ForeignKeyConstraint(
            ["organization_id", "programme_id"],
            ["opportunity_programmes.organization_id", "opportunity_programmes.id"],
            name="fk_receipts_org_programme",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "approver_actor_id"],
            ["actors.organization_id", "actors.id"],
            name="fk_receipts_org_actor",
        ),
        sa.UniqueConstraint("organization_id", "id", name="uq_receipts_org_id"),
    )

    op.create_table(
        "learning_episodes",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("session_id", sa.String(80), nullable=False),
        sa.Column("initial_state", sa.JSON(), nullable=False),
        sa.Column("actions", sa.JSON(), nullable=False),
        sa.Column("costs", sa.JSON(), nullable=False),
        sa.Column("outcome", sa.JSON(), nullable=False),
        sa.Column("stopping_reason", sa.String(80), nullable=False, server_default="COMPLETED"),
        sa.Column("rejected_alternatives", sa.JSON(), nullable=False),
        sa.Column("reuse_permissions", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        ORG_FK,
        session_fk("fk_episodes_org_session"),
        sa.UniqueConstraint("organization_id", "id", name="uq_episodes_org_id"),
    )

    op.create_table(
        "value_records",
        sa.Column("id", sa.String(80), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("opportunity_ref", sa.JSON(), nullable=False),
        sa.Column("stage", sa.String(24), nullable=False, server_default="IDENTIFIED"),
        sa.Column("amount", ExactDecimal(), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="SAR"),
        sa.Column("baseline", sa.JSON(), nullable=False),
        sa.Column("time_horizon_days", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "stage IN ('IDENTIFIED', 'CONDITIONAL', 'SUPPORTED', 'APPROVED', "
            "'CONTRACTED', 'REALIZED', 'VERIFIED')",
            name="ck_value_stage",
        ),
        sa.CheckConstraint("amount >= 0 AND time_horizon_days > 0", name="ck_value_amounts"),
        ORG_FK,
        sa.UniqueConstraint("organization_id", "id", name="uq_value_org_id"),
    )
    op.create_index("ix_value_org_stage", "value_records", ["organization_id", "stage"])


def downgrade() -> None:
    for table in (
        "value_records",
        "learning_episodes",
        "decision_receipts",
        "opportunity_programmes",
        "investigation_actions",
        "budget_reservations",
        "investigation_budgets",
        "opportunity_hypotheses",
        "discovery_sessions",
        "industrial_intents",
    ):
        op.drop_table(table)
