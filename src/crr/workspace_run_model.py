"""Durable persistence for saved Workspace assessment runs.

An authoritative saved run must survive application restart and remain
immutable (historical reports never change silently). Rows are append-only:
the payload (calculation inputs, assumptions, candidates, economics, coverage,
provenance) is written once and never updated.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base


class WorkspaceRun(Base):
    __tablename__ = "workspace_runs"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_workspace_runs_org_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
            name="fk_workspace_runs_org_actor",
        ),
        Index("ix_workspace_runs_org_created", "organization_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    subject_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
