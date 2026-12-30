"""Private synthetic intake drafts, separate from submitted assessments and events."""

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision = "z3e4f5a6b7c8"
down_revision = "y2d3e4f5a6b7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workspace_drafts",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("organization_id", sa.String(80), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("actor_id", sa.String(80), sa.ForeignKey("actors.id"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("updated_at", AwareDateTime(), nullable=False),
    )
    op.create_index("ix_draft_owner", "workspace_drafts", ["organization_id", "actor_id", "updated_at"])


def downgrade() -> None:
    op.drop_table("workspace_drafts")
