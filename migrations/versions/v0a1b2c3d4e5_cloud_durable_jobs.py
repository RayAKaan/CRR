"""R06: durable Cloud jobs (PostgreSQL-backed execution with fencing)

Revision ID: v0a1b2c3d4e5
Revises: u9v0w1x2y3z4
Create Date: 2026-12-15
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "v0a1b2c3d4e5"
down_revision: Union[str, None] = "u9v0w1x2y3z4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "cloud_jobs",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("lease_owner", sa.String(120), nullable=True),
        sa.Column("lease_expires_at", AwareDateTime(), nullable=True),
        sa.Column("fencing_token", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(255), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "idempotency_key", name="uq_cloud_jobs_idem"),
        sa.CheckConstraint("attempts >= 0", name="ck_cloud_jobs_attempts"),
        sa.CheckConstraint("fencing_token >= 0", name="ck_cloud_jobs_fencing"),
        sa.CheckConstraint(
            "status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED')",
            name="ck_cloud_jobs_status",
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
    )
    op.create_index("ix_cloud_jobs_claim", "cloud_jobs", ["status", "kind", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_cloud_jobs_claim", table_name="cloud_jobs")
    op.drop_table("cloud_jobs")
