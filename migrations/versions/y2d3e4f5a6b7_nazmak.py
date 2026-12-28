"""Nazmak account links and browser sessions. No changes to API keys."""

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision = "y2d3e4f5a6b7"
down_revision = "x1c2d3e4f5a6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "nazmak_memberships",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("issuer", sa.String(255), nullable=False),
        sa.Column("subject", sa.String(36), nullable=False),
        sa.Column("organization_id", sa.String(80), nullable=False),
        sa.Column("actor_id", sa.String(80), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.UniqueConstraint("issuer", "subject"),
        sa.UniqueConstraint("organization_id", "actor_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "actor_id"], ["actors.organization_id", "actors.id"]
        ),
    )
    op.create_table(
        "browser_sessions",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("binding", sa.String(64), nullable=False),
        sa.Column("expires_at", AwareDateTime(), nullable=False),
    )
    for field in ("binding", "expires_at"):
        op.create_index("ix_browser_sessions_" + field, "browser_sessions", [field])


def downgrade():
    op.drop_table("browser_sessions")
    op.drop_table("nazmak_memberships")
