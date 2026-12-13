"""MD018 G01 hardening: tenant-scoped reservation idempotency, receipt revision binding

Revision ID: p7e8f9a0b1c2
Revises: o6d7e8f9a0b1
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import sqlite


def _is_sqlite() -> bool:
    return op.get_bind().dialect.name == sqlite.dialect.name


revision: str = "p7e8f9a0b1c2"
down_revision: str | Sequence[str] | None = "o6d7e8f9a0b1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # tenant-scope the idempotency key and bind reservations to actor/operation/request
    if _is_sqlite():
        # SQLite cannot ALTER constraints: recreate the table (batch mode)
        with op.batch_alter_table("budget_reservations") as batch:
            batch.drop_constraint("uq_reservations_idempotency_key", type_="unique")
            batch.add_column(
                sa.Column("actor_id", sa.String(80), nullable=False, server_default="")
            )
            batch.add_column(
                sa.Column("operation", sa.String(40), nullable=False, server_default="")
            )
            batch.add_column(
                sa.Column("request_digest", sa.String(64), nullable=False, server_default="")
            )
            batch.create_unique_constraint(
                "uq_reservations_org_key", ["organization_id", "idempotency_key"]
            )
    else:
        op.drop_constraint("uq_reservations_idempotency_key", "budget_reservations", type_="unique")
        op.add_column(
            "budget_reservations",
            sa.Column("actor_id", sa.String(80), nullable=False, server_default=""),
        )
        op.add_column(
            "budget_reservations",
            sa.Column("operation", sa.String(40), nullable=False, server_default=""),
        )
        op.add_column(
            "budget_reservations",
            sa.Column("request_digest", sa.String(64), nullable=False, server_default=""),
        )
        op.create_unique_constraint(
            "uq_reservations_org_key", "budget_reservations", ["organization_id", "idempotency_key"]
        )
    # decision receipts pin the exact applicable knowledge revision
    op.add_column(
        "decision_receipts",
        sa.Column(
            "applicable_knowledge_revision", sa.String(80), nullable=False, server_default=""
        ),
    )


def downgrade() -> None:
    if _is_sqlite():
        with op.batch_alter_table("budget_reservations") as batch:
            batch.drop_constraint("uq_reservations_org_key", type_="unique")
            batch.drop_column("request_digest")
            batch.drop_column("operation")
            batch.drop_column("actor_id")
            batch.create_unique_constraint("uq_reservations_idempotency_key", ["idempotency_key"])
    else:
        op.drop_constraint("uq_reservations_org_key", "budget_reservations", type_="unique")
        op.drop_column("budget_reservations", "request_digest")
        op.drop_column("budget_reservations", "operation")
        op.drop_column("budget_reservations", "actor_id")
        op.create_unique_constraint(
            "uq_reservations_idempotency_key", "budget_reservations", ["idempotency_key"]
        )
    op.drop_column("decision_receipts", "applicable_knowledge_revision")
