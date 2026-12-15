"""Pydantic contracts for the read-only MVP-7 assessment API (additive, v1)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from crr.domain.quantity import exact_decimal


def _exact_non_negative(value: object, field_name: str) -> object:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a decimal string.")
    parsed = exact_decimal(value)
    if parsed < 0:
        raise ValueError(f"{field_name} cannot be negative.")
    return value


class MoneyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str = Field(min_length=1, max_length=40)
    currency: str = Field(min_length=3, max_length=3)

    @field_validator("value")
    @classmethod
    def exact_amount(cls, value: str) -> str:
        return str(_exact_non_negative(value, "value"))  # type: ignore[return-value]

    @field_validator("currency")
    @classmethod
    def upper_currency(cls, value: str) -> str:
        if not value.isalpha() or value != value.upper():
            raise ValueError("Currency must be a three-letter uppercase code.")
        return value


class PerUnitCostInput(MoneyInput):
    model_config = ConfigDict(extra="forbid")

    unit: str = Field(min_length=1, max_length=80)

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        if value.strip() != value:
            raise ValueError("Unit code must not have surrounding whitespace.")
        return value


class FixedCostInput(MoneyInput):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=80)


class EconomicsInput(BaseModel):
    """Explicit assessment economics; omitted components are disclosed, never zero."""

    model_config = ConfigDict(extra="forbid")

    currency: str = Field(min_length=3, max_length=3)
    perspective: Literal["BUYER", "SUPPLIER", "PROCESSOR"] | None = None  # MD011-C
    transport_cost_per_unit: PerUnitCostInput | None = None
    fixed_costs: list[FixedCostInput] = Field(default_factory=list, max_length=10)
    # Explicitly justify an omission; an omitted applicable cost is PARTIAL, never zero.
    transport_applicable: bool = True
    fixed_costs_applicable: bool = True
    # MD011-C: declared input acquisition cost; required for the PROCESSOR
    # perspective and never inferred by the engine.
    acquisition_cost_per_unit: PerUnitCostInput | None = None

    @field_validator("currency")
    @classmethod
    def upper_currency(cls, value: str) -> str:
        if not value.isalpha() or value != value.upper():
            raise ValueError("Currency must be a three-letter uppercase code.")
        return value

    @field_validator("fixed_costs")
    @classmethod
    def unique_labels(cls, value: list[FixedCostInput]) -> list[FixedCostInput]:
        labels = [item.label for item in value]
        if len(set(labels)) != len(labels):
            raise ValueError("Fixed cost labels must be unique.")
        return value


class LimitsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_demands: int | None = Field(default=None, ge=1, le=10000)
    max_sources: int | None = Field(default=None, ge=1, le=10000)
    max_capabilities: int | None = Field(default=None, ge=1, le=10000)
    max_transformations: int | None = Field(default=None, ge=1, le=10000)
    max_evaluated_routes: int | None = Field(default=None, ge=1, le=10000)
    max_returned: int | None = Field(default=None, ge=1, le=10000)
    # MD011-B: bounded route depth; server caps at 2. Default 1 = accepted baseline.
    max_depth: int | None = Field(default=None, ge=1, le=2)


class ResourceAssessmentInput(BaseModel):
    """Resource-first: given this resource state, what opportunities exist?"""

    model_config = ConfigDict(extra="forbid")

    resource_state_id: str = Field(min_length=1, max_length=80)
    limits: LimitsInput | None = None
    economics: EconomicsInput | None = None


class DemandAssessmentInput(BaseModel):
    """Demand-first: given this requirement, what resources and pathways satisfy it?"""

    model_config = ConfigDict(extra="forbid")

    demand_id: str = Field(min_length=1, max_length=80)
    limits: LimitsInput | None = None
    economics: EconomicsInput | None = None


class QuantityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str = Field(min_length=1, max_length=40)
    unit: str = Field(min_length=1, max_length=80)

    @field_validator("value")
    @classmethod
    def exact_amount(cls, value: str) -> str:
        return str(_exact_non_negative(value, "value"))  # type: ignore[return-value]

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        if value.strip() != value:
            raise ValueError("Unit code must not have surrounding whitespace.")
        return value


class CapacityOverrideInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capability_id: str = Field(min_length=1, max_length=80)
    quantity: QuantityInput


class HypotheticalInput(BaseModel):
    """Explicitly hypothetical overrides for a scenario (counterfactual) assessment.

    Every field is optional, but at least one override must be supplied. Overrides
    apply to in-memory copies only: no canonical state is mutated, nothing is
    persisted, and no override authorizes operations or establishes verified
    knowledge.
    """

    model_config = ConfigDict(extra="forbid")

    additional_quantity: QuantityInput | None = None
    established_quality_keys: list[str] = Field(default_factory=list, max_length=20)
    transport_cost_per_unit: PerUnitCostInput | None = None
    # MD011-E bounded additional overrides (all hypothetical, in-memory only):
    demand_target_overrides: dict[str, QuantityInput] = Field(default_factory=dict, max_length=10)
    output_price_per_unit: MoneyInput | None = None
    acquisition_cost_per_unit: PerUnitCostInput | None = None
    processing_cost_per_unit: PerUnitCostInput | None = None
    additional_capacity: list[CapacityOverrideInput] = Field(default_factory=list, max_length=10)
    disable_transformation_ids: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("established_quality_keys")
    @classmethod
    def clean_keys(cls, value: list[str]) -> list[str]:
        cleaned = [key.strip() for key in value]
        if any(not key for key in cleaned):
            raise ValueError("Quality keys must be non-empty.")
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("Quality keys must be unique.")
        return cleaned


class ScenarioCompareInput(BaseModel):
    """Baseline vs hypothetical scenario comparison (read-only, non-mutating)."""

    model_config = ConfigDict(extra="forbid")

    resource_state_id: str = Field(min_length=1, max_length=80)
    hypothetical: HypotheticalInput
    limits: LimitsInput | None = None
    economics: EconomicsInput | None = None


class OptimizationInput(BaseModel):
    """MD011-D bounded read-only planning optimization over assessment candidates."""

    model_config = ConfigDict(extra="forbid")

    resource_state_id: str = Field(min_length=1, max_length=80)
    objective: Literal["MAXIMIZE_CONTRIBUTION", "MINIMIZE_DELIVERED_COST"] = "MAXIMIZE_CONTRIBUTION"
    # Optional declared shared capability whose capacity constrains the plan.
    shared_capability_id: str | None = Field(default=None, max_length=80)
    # Optional declared planning budget for that capability; when supplied it must
    # not exceed the capability's declared capacity. Disclosed in provenance.
    shared_capacity_override: QuantityInput | None = None
    # Optional minimum total planned output (exact decimal string); required for a
    # non-degenerate MINIMIZE_DELIVERED_COST request, otherwise UNSUPPORTED_MODEL.
    min_total_output: str | None = Field(default=None, max_length=40)
    limits: LimitsInput | None = None
    # Required: the objective is meaningless without declared economics.
    economics: EconomicsInput


class ScenarioAssessmentInput(BaseModel):
    """Resource-first scenario: what would change under hypothetical overrides?"""

    model_config = ConfigDict(extra="forbid")

    resource_state_id: str = Field(min_length=1, max_length=80)
    hypothetical: HypotheticalInput
    limits: LimitsInput | None = None
    economics: EconomicsInput | None = None
