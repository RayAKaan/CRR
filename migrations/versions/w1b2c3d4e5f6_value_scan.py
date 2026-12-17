"""P20 Launch: CRR Value Scan saved comparisons

Revision ID: w1b2c3d4e5f6
Revises: v0a1b2c3d4e5
Create Date: 2026-12-17
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "w1b2c3d4e5f6"
down_revision: Union[str, None] = "v0a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "value_scans",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("organization_id", sa.String(80), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("lot_id", sa.String(120), nullable=False),
        sa.Column("scenario_digest", sa.String(64), nullable=False),
        sa.Column("scenario_id", sa.String(40), nullable=False),
        sa.Column("calculation_version", sa.String(40), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("winner", sa.String(64), nullable=False),
        sa.Column("uplift", sa.String(80), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("stale", sa.Boolean(), nullable=False),
        sa.Column("supersedes_id", sa.String(80), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_value_scans_org_id"),
    )
    op.create_index(
        "ix_value_scans_organization_lot",
        "value_scans",
        ["organization_id", "lot_id", "created_at"],
    )
    op.create_index(
        "ix_value_scans_organization_status",
        "value_scans",
        ["organization_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_value_scans_organization_status", table_name="value_scans")
    op.drop_index("ix_value_scans_organization_lot", table_name="value_scans")
    op.drop_table("value_scans")
