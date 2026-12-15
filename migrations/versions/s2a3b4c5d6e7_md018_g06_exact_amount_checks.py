"""MD018 G06: exact numeric CHECK constraints for decimal-text columns.

In SQLite the amount columns are stored as exact decimal TEXT (ExactDecimal),
so a bare ``reserved_amount + consumed_amount <= total_amount`` applies TEXT
affinity to the numeric sum and compares lexically ('5' > '100'), wrongly
rejecting valid updates. CAST(... AS NUMERIC) makes the check numeric on both
SQLite and PostgreSQL (where the columns are NUMERIC and the cast is a no-op).

Revision ID: s2a3b4c5d6e7
Revises: r1a2b3c4d5e6
Create Date: 2026-12-10 18:30:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "s2a3b4c5d6e7"
down_revision: str | None = "r1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_BUDGETS_CHECK = (
    "CAST(total_amount AS NUMERIC) >= 0 AND CAST(reserved_amount AS NUMERIC) >= 0 "
    "AND CAST(consumed_amount AS NUMERIC) >= 0 "
    "AND CAST(reserved_amount AS NUMERIC) + CAST(consumed_amount AS NUMERIC) "
    "<= CAST(total_amount AS NUMERIC)"
)
_RESERVATIONS_CHECK = "CAST(amount AS NUMERIC) > 0"


def upgrade() -> None:
    with op.batch_alter_table("investigation_budgets") as batch:
        batch.drop_constraint("ck_budgets_amounts", type_="check")
        batch.create_check_constraint("ck_budgets_amounts", _BUDGETS_CHECK)
    with op.batch_alter_table("budget_reservations") as batch:
        batch.drop_constraint("ck_reservations_amount_positive", type_="check")
        batch.create_check_constraint("ck_reservations_amount_positive", _RESERVATIONS_CHECK)


def downgrade() -> None:
    with op.batch_alter_table("budget_reservations") as batch:
        batch.drop_constraint("ck_reservations_amount_positive", type_="check")
        batch.create_check_constraint(
            "ck_reservations_amount_positive", "amount > 0"
        )
    with op.batch_alter_table("investigation_budgets") as batch:
        batch.drop_constraint("ck_budgets_amounts", type_="check")
        batch.create_check_constraint(
            "ck_budgets_amounts",
            "total_amount >= 0 AND reserved_amount >= 0 AND consumed_amount >= 0 "
            "AND reserved_amount + consumed_amount <= total_amount",
        )
