"""SQLAlchemy persistence for saved CRR Value Scan comparisons.

Each saved scan is an immutable snapshot of inputs + result with a scenario
digest and calculation version. A newer scan for the same lot supersedes an
older one (the older row is marked SUPERSEDED and stale, never deleted), so a
stale response can never overwrite a newer decision.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base


class ValueScan(Base):
    __tablename__ = "value_scans"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        Index("ix_value_scans_organization_lot", "organization_id", "lot_id", "created_at"),
        Index("ix_value_scans_organization_status", "organization_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    lot_id: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    scenario_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    scenario_id: Mapped[str] = mapped_column(String(40), nullable=False)
    calculation_version: Mapped[str] = mapped_column(String(40), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    inputs: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    winner: Mapped[str] = mapped_column(String(64), nullable=False)
    uplift: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    stale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    supersedes_id: Mapped[str | None] = mapped_column(String(80))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
