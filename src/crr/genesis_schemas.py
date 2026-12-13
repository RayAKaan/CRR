"""MD018 Genesis API schemas (versioned input contracts)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class IntentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    objective_text: str = Field(min_length=1, max_length=4000)
    economic_perspective: str = Field(default="BUYER", pattern="^(BUYER|SUPPLIER)$")
    currency: str = Field(default="SAR", min_length=3, max_length=3)
    time_horizon_days: int = Field(default=90, ge=1, le=3650)
    scope: dict[str, Any] = Field(default_factory=dict)
    hard_constraints: dict[str, Any] = Field(default_factory=dict)
    investigation_budget: dict[str, Any] = Field(default_factory=dict)
    data_permissions: dict[str, Any] = Field(default_factory=dict)
    valid_until: str | None = Field(default=None, max_length=40)


class SessionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    intent_id: str | None = Field(default=None, max_length=80)
    objective: dict[str, Any] | None = None
    objective_text: str | None = Field(default=None, max_length=4000)
    bounds: dict[str, Any] = Field(default_factory=dict)
    mode: str = Field(default="EXPLORE", max_length=24)


class SessionTransitionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(default="", max_length=2000)
    economic_justification: str = Field(default="", max_length=2000)


class ScenarioInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=80)
    decision_value_after: str = Field(min_length=1, max_length=40)
    decision_value_before: str = Field(min_length=1, max_length=40)


class PlanInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actions: list[str] = Field(min_length=1, max_length=12)
    scenarios: list[ScenarioInput] = Field(default_factory=list)
    budget_id: str | None = Field(default=None, max_length=80)


class BudgetInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    currency: str = Field(default="SAR", min_length=3, max_length=3)
    total_amount: str = Field(min_length=1, max_length=40)
    session_id: str | None = Field(default=None, max_length=80)


class ReserveInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: str = Field(min_length=1, max_length=40)
    action_id: str | None = Field(default=None, max_length=80)


class SettleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: str = Field(min_length=1, max_length=120)
    consume: bool = True


class ReceiptInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    decision: str = Field(pattern="^(APPROVED|REJECTED|DEFERRED)$")
    rationale: str = Field(min_length=1, max_length=4000)


class SequentialPlanInput(BaseModel):
    """MD018 G06: declared joint model for exact VOI computation.

    Probabilities are DECLARED inputs only — never invented. Each distribution
    must sum to exactly 1 or the request is rejected.
    """

    model_config = ConfigDict(extra="forbid")

    prior: dict[str, str] = Field(min_length=1)
    payoffs: dict[str, dict[str, str]] = Field(min_length=1)
    actions: list[str] = Field(min_length=1, max_length=12)
    observation_models: dict[str, dict[str, Any]] = Field(default_factory=dict)
    depth: int = Field(default=2, ge=0, le=3)
    budget_id: str | None = Field(default=None, max_length=80)


class CompareInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prior: dict[str, str] = Field(min_length=1)
    payoffs: dict[str, dict[str, str]] = Field(min_length=1)
    fixed_order: list[str] = Field(min_length=1, max_length=12)
    observation_models: dict[str, dict[str, Any]] = Field(default_factory=dict)
    budget_amount: str = Field(min_length=1, max_length=40)
