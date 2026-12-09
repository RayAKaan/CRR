"""add synthetic catalogue definitions and bindings"""

import sqlalchemy as sa
from alembic import op

from crr.models import AwareDateTime

revision: str = "06ca7a10a9e1"
down_revision: str | None = "n5c6d7e8f9a0"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "catalogue_definitions",
        sa.Column("organization_id", sa.String(length=80), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("definition_id", sa.String(length=80), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("record_id", sa.String(length=80), nullable=False),
        sa.Column("specification", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint("kind IN ('material', 'quality')", name="ck_catalogue_definition_kind"),
        sa.CheckConstraint("revision > 0", name="ck_catalogue_definition_revision"),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("organization_id", "kind", "definition_id", "revision"),
        sa.UniqueConstraint("record_id"),
    )
    op.create_table(
        "catalogue_bindings",
        sa.Column("id", sa.String(length=80), nullable=False),
        sa.Column("organization_id", sa.String(length=80), nullable=False),
        sa.Column("resource_state_id", sa.String(length=80), nullable=True),
        sa.Column("demand_id", sa.String(length=80), nullable=True),
        sa.Column("capability_id", sa.String(length=80), nullable=True),
        sa.Column("target_revision", sa.Integer(), nullable=False),
        sa.Column("material_kind", sa.String(length=16), server_default="material", nullable=False),
        sa.Column("material_id", sa.String(length=80), nullable=False),
        sa.Column("material_revision", sa.Integer(), nullable=False),
        sa.Column("quality_kind", sa.String(length=16), server_default="quality", nullable=False),
        sa.Column("quality_id", sa.String(length=80), nullable=True),
        sa.Column("quality_revision", sa.Integer(), nullable=True),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("created_at", AwareDateTime(), nullable=False),
        sa.CheckConstraint(
            "material_kind = 'material' AND quality_kind = 'quality' AND "
            "((quality_id IS NULL AND quality_revision IS NULL) OR "
            "(quality_id IS NOT NULL AND quality_revision IS NOT NULL))",
            name="ck_catalogue_binding_definition_types",
        ),
        sa.CheckConstraint(
            "(CASE WHEN resource_state_id IS NULL THEN 0 ELSE 1 END + "
            "CASE WHEN demand_id IS NULL THEN 0 ELSE 1 END + "
            "CASE WHEN capability_id IS NULL THEN 0 ELSE 1 END) = 1",
            name="ck_catalogue_binding_target",
        ),
        sa.CheckConstraint("target_revision > 0", name="ck_catalogue_binding_revision"),
        sa.ForeignKeyConstraint(
            ["organization_id", "capability_id"],
            ["capabilities.organization_id", "capabilities.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "demand_id"],
            ["demands.organization_id", "demands.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "material_kind", "material_id", "material_revision"],
            [
                "catalogue_definitions.organization_id",
                "catalogue_definitions.kind",
                "catalogue_definitions.definition_id",
                "catalogue_definitions.revision",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "quality_kind", "quality_id", "quality_revision"],
            [
                "catalogue_definitions.organization_id",
                "catalogue_definitions.kind",
                "catalogue_definitions.definition_id",
                "catalogue_definitions.revision",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "resource_state_id"],
            ["resource_states.organization_id", "resource_states.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "capability_id", "target_revision"),
        sa.UniqueConstraint("organization_id", "demand_id", "target_revision"),
        sa.UniqueConstraint("organization_id", "resource_state_id", "target_revision"),
    )


def downgrade() -> None:
    op.drop_table("catalogue_bindings")
    op.drop_table("catalogue_definitions")
