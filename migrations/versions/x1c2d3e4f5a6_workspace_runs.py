"""MD020-C: durable Workspace assessment runs (append-only)

Revision ID: x1c2d3e4f5a6
Revises: v0a1b2c3d4e5
Create Date: 2026-12-16
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "x1c2d3e4f5a6"
down_revision: Union[str, None] = "v0a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "workspace_runs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("mode", sa.String(32), nullable=False),
        sa.Column("subject_id", sa.String(80), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_workspace_runs_org_id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
            name="fk_workspace_runs_org_actor",
        ),
    )
    op.create_index(
        "ix_workspace_runs_org_created", "workspace_runs", ["organization_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_workspace_runs_org_created", table_name="workspace_runs")
    op.drop_table("workspace_runs")
