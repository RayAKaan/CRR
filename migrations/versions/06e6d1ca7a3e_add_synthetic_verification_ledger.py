"""add synthetic verification ledger"""

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "06e6d1ca7a3e"
down_revision: str | None = "06ca7a10a9e1"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "synthetic_verification_records",
        sa.Column("organization_id", sa.String(length=80), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("record_id", sa.String(length=80), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("previous_revision", sa.Integer(), nullable=True),
        sa.Column("report_id", sa.String(length=80), nullable=False),
        sa.Column("event_subject_id", sa.String(length=80), nullable=False),
        sa.Column("request_body", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "(kind = 'admission' AND revision > 0 AND previous_revision IS NULL) OR "
            "(kind <> 'admission' AND ((revision = 1 AND previous_revision IS NULL) OR "
            "(revision > 1 AND previous_revision IS NOT NULL AND "
            "previous_revision = revision - 1)))",
            name="ck_synthetic_verification_predecessor",
        ),
        sa.CheckConstraint(
            "kind IN ('exhibit', 'admission', 'claim', 'determination', 'reconciliation')",
            name="ck_synthetic_verification_kind",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "kind", "record_id", "previous_revision"],
            [
                "synthetic_verification_records.organization_id",
                "synthetic_verification_records.kind",
                "synthetic_verification_records.record_id",
                "synthetic_verification_records.revision",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "report_id"],
            ["execution_operations.organization_id", "execution_operations.id"],
        ),
        sa.PrimaryKeyConstraint("organization_id", "kind", "record_id", "revision"),
        sa.UniqueConstraint("event_subject_id"),
    )


def downgrade() -> None:
    op.drop_table("synthetic_verification_records")
