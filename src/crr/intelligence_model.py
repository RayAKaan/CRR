"""MD018 G04 — durable, isolated model execution persistence.

Tables for the intelligence execution layer:
- intelligence_inference_runs: one immutable-per-append row per inference run
  (tenant-scoped; provider/model/revision pinned; status; latency; cost with an
  explicit cost source — costs are NEVER invented, only explicit scenario
  inputs or provider-reported values are recorded; input/output digests;
  provenance incl. injection scan; cancellation flag).
- intelligence_budgets: per-tenant inference budgets (call-count and optional
  explicit cost ceiling) with an atomic consume ledger.
- intelligence_tool_calls: authorized research/retrieval tool invocations with
  full provenance (tool, query digest, sources, access date, untrusted-content
  scan result).

All tables are tenant-scoped and carry provenance. Amounts use ExactDecimal.
"""

from __future__ import annotations

from sqlalchemy import (
    JSON,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base, ExactDecimal


class InferenceRun(Base):
    """One durable record of a single bounded inference run (append-only)."""

    __tablename__ = "intelligence_inference_runs"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_inference_run_org_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        Index("ix_inference_runs_org_created", "organization_id", "created_at"),
        Index("ix_inference_runs_task", "organization_id", "task_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    request_id: Mapped[str] = mapped_column(String(80), nullable=False)
    task_id: Mapped[str] = mapped_column(String(100), nullable=False)
    task_version: Mapped[int] = mapped_column(Integer, nullable=False)
    provider_id: Mapped[str] = mapped_column(String(80), nullable=False)
    model_id: Mapped[str] = mapped_column(String(120), nullable=False)
    model_revision: Mapped[str] = mapped_column(String(120), nullable=False)  # pinned
    status: Mapped[str] = mapped_column(String(40), nullable=False)  # AdvisoryStatus value
    input_digest: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    output_digest: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    latency_ms: Mapped[float | None] = mapped_column(nullable=True)
    cost_amount: Mapped[str | None] = mapped_column(ExactDecimal, nullable=True)
    cost_currency: Mapped[str] = mapped_column(String(8), nullable=False, default="")
    cost_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default="NONE_RECORDED"
    )  # EXPLICIT_INPUT | PROVIDER_REPORTED | NONE_RECORDED — never invented
    budget_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    cancelled: Mapped[bool] = mapped_column(nullable=False, default=False)
    provenance: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    diagnostics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    synthetic_labeled: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[str] = mapped_column(AwareDateTime, nullable=False)


class IntelligenceBudget(Base):
    """Per-tenant inference budget: call count plus optional explicit cost ceiling."""

    __tablename__ = "intelligence_budgets"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_intel_budget_org_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    max_calls: Mapped[int] = mapped_column(Integer, nullable=False)
    calls_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_cost: Mapped[str | None] = mapped_column(ExactDecimal, nullable=True)
    cost_spent: Mapped[str] = mapped_column(ExactDecimal, nullable=False, default="0")
    cost_currency: Mapped[str] = mapped_column(String(8), nullable=False, default="")
    cost_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default="EXPLICIT_TENANT_INPUT"
    )
    active: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    provenance: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[str] = mapped_column(AwareDateTime, nullable=False)
    updated_at: Mapped[str] = mapped_column(AwareDateTime, nullable=False)


class IntelligenceToolCall(Base):
    """One authorized research/retrieval tool invocation with provenance."""

    __tablename__ = "intelligence_tool_calls"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_tool_call_org_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        Index("ix_tool_calls_org_created", "organization_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(80), nullable=False)
    authorized_scope: Mapped[str] = mapped_column(String(60), nullable=False)
    query_digest: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    sources: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    access_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    content_role: Mapped[str] = mapped_column(
        String(40), nullable=False, default="EVIDENCE_ONLY"
    )
    injection_scan: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    result_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    actor_id: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    created_at: Mapped[str] = mapped_column(AwareDateTime, nullable=False)
