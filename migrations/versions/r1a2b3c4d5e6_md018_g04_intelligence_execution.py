"""MD018 G04: durable isolated model execution — inference runs, budgets, tool calls

Revision ID: r1a2b3c4d5e6
Revises: q8f9a0b1c2d3
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime, ExactDecimal

revision: str = "r1a2b3c4d5e6"
down_revision: str | Sequence[str] | None = "q8f9a0b1c2d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "intelligence_inference_runs",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("task_id", sa.String(100), nullable=False),
        sa.Column("task_version", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.String(80), nullable=False),
        sa.Column("model_id", sa.String(120), nullable=False),
        sa.Column("model_revision", sa.String(120), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("input_digest", sa.String(64), nullable=False, server_default=""),
        sa.Column("output_digest", sa.String(64), nullable=False, server_default=""),
        sa.Column("latency_ms", sa.Double(), nullable=True),
        sa.Column("cost_amount", ExactDecimal(), nullable=True),
        sa.Column("cost_currency", sa.String(8), nullable=False, server_default=""),
        sa.Column("cost_source", sa.String(40), nullable=False, server_default="NONE_RECORDED"),
        sa.Column("budget_id", sa.String(80), nullable=True),
        sa.Column("cancelled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "provenance", sa.JSON(), nullable=False, server_default=sa.text("'{}'")
        ),
        sa.Column("diagnostics", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column(
            "synthetic_labeled", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_inference_run_org_id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
    )
    op.create_index(
        "ix_inference_runs_org_created", "intelligence_inference_runs",
        ["organization_id", "created_at"],
    )
    op.create_index(
        "ix_inference_runs_task", "intelligence_inference_runs",
        ["organization_id", "task_id", "status"],
    )

    op.create_table(
        "intelligence_budgets",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("label", sa.String(120), nullable=False, server_default=""),
        sa.Column("max_calls", sa.Integer(), nullable=False),
        sa.Column("calls_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_cost", ExactDecimal(), nullable=True),
        sa.Column("cost_spent", ExactDecimal(), nullable=False, server_default="0"),
        sa.Column("cost_currency", sa.String(8), nullable=False, server_default=""),
        sa.Column("cost_source", sa.String(40), nullable=False,
                  server_default="EXPLICIT_TENANT_INPUT"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_by", sa.String(80), nullable=False, server_default=""),
        sa.Column(
            "provenance", sa.JSON(), nullable=False, server_default=sa.text("'{}'")
        ),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_intel_budget_org_id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
    )

    op.create_table(
        "intelligence_tool_calls",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("tool_name", sa.String(80), nullable=False),
        sa.Column("authorized_scope", sa.String(60), nullable=False),
        sa.Column("query_digest", sa.String(64), nullable=False, server_default=""),
        sa.Column("sources", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("access_date", sa.String(20), nullable=False, server_default=""),
        sa.Column("content_role", sa.String(40), nullable=False, server_default="EVIDENCE_ONLY"),
        sa.Column("injection_scan", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("result_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("actor_id", sa.String(80), nullable=False, server_default=""),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_tool_call_org_id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
    )
    op.create_index(
        "ix_tool_calls_org_created", "intelligence_tool_calls", ["organization_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_tool_calls_org_created", table_name="intelligence_tool_calls")
    op.drop_table("intelligence_tool_calls")
    op.drop_table("intelligence_budgets")
    op.drop_index("ix_inference_runs_task", table_name="intelligence_inference_runs")
    op.drop_index("ix_inference_runs_org_created", table_name="intelligence_inference_runs")
    op.drop_table("intelligence_inference_runs")
