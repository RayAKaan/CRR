"""Append-only synthetic catalogue definitions and revision-specific declarations."""

from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base


class CatalogueDefinition(Base):
    __tablename__ = "catalogue_definitions"
    __table_args__ = (
        CheckConstraint("kind IN ('material', 'quality')", name="ck_catalogue_definition_kind"),
        CheckConstraint("revision > 0", name="ck_catalogue_definition_revision"),
        ForeignKeyConstraint(
            ["organization_id", "created_by"], ["actors.organization_id", "actors.id"]
        ),
    )

    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    definition_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_id: Mapped[str] = mapped_column(String(80), unique=True)
    specification: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(AwareDateTime())


class CatalogueBinding(Base):
    __tablename__ = "catalogue_bindings"
    __table_args__ = (
        CheckConstraint(
            "(CASE WHEN resource_state_id IS NULL THEN 0 ELSE 1 END + "
            "CASE WHEN demand_id IS NULL THEN 0 ELSE 1 END + "
            "CASE WHEN capability_id IS NULL THEN 0 ELSE 1 END) = 1",
            name="ck_catalogue_binding_target",
        ),
        CheckConstraint("target_revision > 0", name="ck_catalogue_binding_revision"),
        CheckConstraint(
            "material_kind = 'material' AND quality_kind = 'quality' AND "
            "((quality_id IS NULL AND quality_revision IS NULL) OR "
            "(quality_id IS NOT NULL AND quality_revision IS NOT NULL))",
            name="ck_catalogue_binding_definition_types",
        ),
        UniqueConstraint("organization_id", "resource_state_id", "target_revision"),
        UniqueConstraint("organization_id", "demand_id", "target_revision"),
        UniqueConstraint("organization_id", "capability_id", "target_revision"),
        ForeignKeyConstraint(
            ["organization_id", "resource_state_id"],
            ["resource_states.organization_id", "resource_states.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "demand_id"], ["demands.organization_id", "demands.id"]
        ),
        ForeignKeyConstraint(
            ["organization_id", "capability_id"],
            ["capabilities.organization_id", "capabilities.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "material_kind", "material_id", "material_revision"],
            [
                "catalogue_definitions.organization_id",
                "catalogue_definitions.kind",
                "catalogue_definitions.definition_id",
                "catalogue_definitions.revision",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "quality_kind", "quality_id", "quality_revision"],
            [
                "catalogue_definitions.organization_id",
                "catalogue_definitions.kind",
                "catalogue_definitions.definition_id",
                "catalogue_definitions.revision",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "created_by"], ["actors.organization_id", "actors.id"]
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"))
    resource_state_id: Mapped[str | None] = mapped_column(String(80))
    demand_id: Mapped[str | None] = mapped_column(String(80))
    capability_id: Mapped[str | None] = mapped_column(String(80))
    target_revision: Mapped[int] = mapped_column(Integer)
    material_kind: Mapped[str] = mapped_column(String(16), server_default="material")
    material_id: Mapped[str] = mapped_column(String(80))
    material_revision: Mapped[int] = mapped_column(Integer)
    quality_kind: Mapped[str] = mapped_column(String(16), server_default="quality")
    quality_id: Mapped[str | None] = mapped_column(String(80))
    quality_revision: Mapped[int | None] = mapped_column(Integer)
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(AwareDateTime())
