"""MD018 Genesis persistence layer.

Canonical tables for the unified economic discovery infrastructure:
industrial intents, discovery sessions, opportunity hypotheses, investigation
actions and budgets (with an atomic reservation ledger), opportunity
programmes, decision receipts, learning episodes and the value ledger.

All tables are tenant-scoped (organization_id) and carry provenance. Amounts
use ExactDecimal so money stays exact on PostgreSQL NUMERIC and SQLite text.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crr.models import AwareDateTime, Base, ExactDecimal


class IndustrialIntent(Base):
    """MD018 Package 08: a persistent standing economic objective.

    An intention is NOT a commercial commitment; it declares objectives,
    constraints, validity, data permissions and investigation budgets.
    """

    __tablename__ = "industrial_intents"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
            name="fk_intents_org_actor",
        ),
        Index("ix_intents_org_status", "organization_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    objective_text: Mapped[str] = mapped_column(Text, nullable=False)
    economic_perspective: Mapped[str] = mapped_column(String(16), nullable=False, default="BUYER")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="SAR")
    time_horizon_days: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    scope: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    hard_constraints: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    investigation_budget: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    data_permissions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    valid_from: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    valid_until: Mapped[datetime | None] = mapped_column(AwareDateTime(), nullable=True)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class DiscoverySession(Base):
    """MD018 Package 05: a persistent, resumable discovery session."""

    __tablename__ = "discovery_sessions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
            name="fk_sessions_org_actor",
        ),
        Index("ix_sessions_org_status", "organization_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    intent_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    objective: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    bounds: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    knowledge_revision: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    mode: Mapped[str] = mapped_column(
        String(24), nullable=False, default="EXPLORE", server_default="EXPLORE"
    )
    state: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    coverage_disclosure: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class OpportunityHypothesis(Base):
    """One bounded industrial hypothesis evaluated by Core during discovery."""

    __tablename__ = "opportunity_hypotheses"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_hypotheses_org_session",
        ),
        Index("ix_hypotheses_session", "organization_id", "session_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str] = mapped_column(String(80), nullable=False)
    hypothesis_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    subject: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="SPECULATIVE")
    evaluation: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    blockers: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class InvestigationBudget(Base):
    """MD018 Package 06: budget with separated total/reserved/consumed/remaining."""

    __tablename__ = "investigation_budgets"
    __table_args__ = (
        # ExactDecimal stores decimal text in SQLite; CAST keeps the check numeric
        # there (lexical text comparison would wrongly reject e.g. reserved 5 of 100).
        CheckConstraint(
            "CAST(total_amount AS NUMERIC) >= 0 AND CAST(reserved_amount AS NUMERIC) >= 0 "
            "AND CAST(consumed_amount AS NUMERIC) >= 0 "
            "AND CAST(reserved_amount AS NUMERIC) + CAST(consumed_amount AS NUMERIC) "
            "<= CAST(total_amount AS NUMERIC)",
            name="ck_budgets_amounts",
        ),
        CheckConstraint("status IN ('OPEN', 'CLOSED')", name="ck_budgets_status"),
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["actors.organization_id", "actors.id"],
            name="fk_budgets_org_actor",
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    total_amount: Mapped[str] = mapped_column(ExactDecimal(), nullable=False)
    reserved_amount: Mapped[str] = mapped_column(ExactDecimal(), nullable=False, default="0")
    consumed_amount: Mapped[str] = mapped_column(ExactDecimal(), nullable=False, default="0")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class BudgetReservation(Base):
    """Atomic reservation ledger entry; idempotency_key is globally unique so a
    retry can never silently duplicate a reservation (or an external spend)."""

    __tablename__ = "budget_reservations"
    __table_args__ = (
        CheckConstraint("CAST(amount AS NUMERIC) > 0", name="ck_reservations_amount_positive"),
        CheckConstraint(
            "status IN ('RESERVED', 'CONSUMED', 'RELEASED')", name="ck_reservations_status"
        ),
        # Idempotency keys are tenant-scoped: a key from another tenant is simply
        # not visible here, so probing keys cannot leak cross-tenant existence.
        UniqueConstraint("organization_id", "idempotency_key", name="uq_reservations_org_key"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "budget_id"],
            ["investigation_budgets.organization_id", "investigation_budgets.id"],
            name="fk_reservations_org_budget",
        ),
        Index("ix_reservations_budget", "organization_id", "budget_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    budget_id: Mapped[str] = mapped_column(String(80), nullable=False)
    action_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    operation: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    amount: Mapped[str] = mapped_column(ExactDecimal(), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="RESERVED")
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class InvestigationAction(Base):
    """MD018 Package 06: a discrete investigation action with cost and result."""

    __tablename__ = "investigation_actions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_actions_org_session",
        ),
        Index("ix_actions_session", "organization_id", "session_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str] = mapped_column(String(80), nullable=False)
    action_type: Mapped[str] = mapped_column(String(40), nullable=False)
    prerequisites: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    authority: Mapped[str] = mapped_column(String(40), nullable=False, default="PLATFORM")
    cost_amount: Mapped[str] = mapped_column(ExactDecimal(), nullable=False, default="0")
    cost_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="SAR")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PROPOSED")
    result: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class OpportunityProgramme(Base):
    """MD018 Package 05: the attributable output of a discovery session."""

    __tablename__ = "opportunity_programmes"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_programmes_org_session",
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str] = mapped_column(String(80), nullable=False)
    ranked_opportunities: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    rejected: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    unresolved: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    coverage_disclosure: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="DRAFT")
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class DecisionReceipt(Base):
    """MD018 Package 05: an attributable human decision over a programme.

    Only an authorized human actor can issue a receipt; Genesis prepares but
    never approves autonomously.
    """

    __tablename__ = "decision_receipts"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_receipts_org_session",
        ),
        ForeignKeyConstraint(
            ["organization_id", "programme_id"],
            ["opportunity_programmes.organization_id", "opportunity_programmes.id"],
            name="fk_receipts_org_programme",
        ),
        ForeignKeyConstraint(
            ["organization_id", "approver_actor_id"],
            ["actors.organization_id", "actors.id"],
            name="fk_receipts_org_actor",
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str] = mapped_column(String(80), nullable=False)
    programme_id: Mapped[str] = mapped_column(String(80), nullable=False)
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    applicable_knowledge_revision: Mapped[str] = mapped_column(
        String(80), nullable=False, default=""
    )
    approver_actor_id: Mapped[str] = mapped_column(String(80), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class LearningEpisode(Base):
    """MD018 Package 08: a recorded discovery/investigation episode for learning."""

    __tablename__ = "learning_episodes"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        ForeignKeyConstraint(
            ["organization_id", "session_id"],
            ["discovery_sessions.organization_id", "discovery_sessions.id"],
            name="fk_episodes_org_session",
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    session_id: Mapped[str] = mapped_column(String(80), nullable=False)
    initial_state: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    actions: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    costs: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    outcome: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    stopping_reason: Mapped[str] = mapped_column(String(80), nullable=False, default="COMPLETED")
    rejected_alternatives: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    reuse_permissions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


class ValueRecord(Base):
    """MD018 Package 08: the value ledger. Stages are distinct and never merged."""

    __tablename__ = "value_records"
    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        Index("ix_value_org_stage", "organization_id", "stage"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    opportunity_ref: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    stage: Mapped[str] = mapped_column(String(24), nullable=False, default="IDENTIFIED")
    amount: Mapped[str] = mapped_column(ExactDecimal(), nullable=False, default="0")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="SAR")
    baseline: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    time_horizon_days: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
