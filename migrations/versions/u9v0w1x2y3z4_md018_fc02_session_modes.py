"""MD018-FINAL-CLOSURE FC02: eight user modes + resumable lifecycle on discovery sessions.

Adds the ``mode`` column to ``discovery_sessions`` (server default EXPLORE, one of the
eight validated SESSION_MODES). Status transitions remain enforced in the application
fail-closed (ACTIVE <-> PAUSED, terminal COMPLETED/STOPPED with justification).

Revision ID: u9v0w1x2y3z4
Revises: s2a3b4c5d6e7
Create Date: 2026-12-13 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "u9v0w1x2y3z4"
down_revision: str | None = "s2a3b4c5d6e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("discovery_sessions") as batch:
        batch.add_column(
            sa.Column(
                "mode", sa.String(24), nullable=False, server_default="EXPLORE"
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("discovery_sessions") as batch:
        batch.drop_column("mode")
