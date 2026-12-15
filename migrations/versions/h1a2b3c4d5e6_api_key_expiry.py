"""add nullable api_keys.expires_at (MD008-F credential lifecycle; additive, fail-closed)"""

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "h1a2b3c4d5e6"
down_revision: str | None = "06e6d1ca7a3e"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "api_keys",
        sa.Column("expires_at", AwareDateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("api_keys", "expires_at")
