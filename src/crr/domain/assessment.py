"""Read-only MVP-7 resource opportunity assessment engine (advisory only).

This module composes the existing deterministic evaluators with scoped
availability resolution, delivered-economics comparison and blocker
aggregation. It performs no persistence, no canonical mutation and no
commercial authorization. Both query directions share one evaluation path so
equivalent physical facts produce consistent feasibility results.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from fractions import Fraction
from typing import Any

from crr.domain.capability import Capability
from crr.domain.demand import Demand
from crr.domain.economics import Money
from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity, UnitRegistry, _fraction_to_decimal
from crr.domain.regulatory import evaluate_regulatory_eligibility
from crr.domain.reservation import Reservation, active_reserved_quantity
from crr.domain.resource_state import ResourceState
from crr.domain.routing import (
    Rejection,
    RouteCandidate,
    RouteStatus,
    evaluate_direct_route,
    evaluate_transformation_route,
)
from crr.domain.transformation import Transformation

ASSESSMENT_CONTRACT_VERSION = "assessment-0.1"


class AssessmentDirection(StrEnum):
    RESOURCE_FIRST = "RESOURCE_FIRST"
    DEMAND_FIRST = "DEMAND_FIRST"


class EconomicPerspectiveChoice(StrEnum):
    BUYER = "BUYER"
    SUPPLIER = "SUPPLIER"


class EconomicsStatus(StrEnum):
    COMPARABLE = "COMPARABLE"  # all applicable cost components supplied
    PARTIAL = "PARTIAL"  # mandatory supplied, applicable component omitted
    UNKNOWN = "UNKNOWN"  # mandatory component missing
    INCOMPARABLE = "INCOMPARABLE"  # currency/unit conflict
    NOT_APPLICABLE = "NOT_APPLICABLE"  # economics not requested


def _validate_currency(currency: str) -> None:
    if len(currency) != 3 or not currency.isalpha() or currency != currency.upper():
        raise DomainError("Currency must be a three-letter uppercase code.")


def _terminates(value: Fraction) -> bool:
    rest = value.denominator
    while rest % 2 == 0:
        rest //= 2
    while rest % 5 == 0:
        rest //= 5
    return rest == 1


@dataclass(frozen=True, slots=True)
class AssessmentLimits:
    """Deterministic bounds for candidate scanning, evaluation and results."""

    max_demands: int = 50
    max_sources: int = 50
    max_capabilities: int = 100
    max_transformations: int = 100
    max_evaluated_routes: int = 500
    max_returned: int = 100

    def __post_init__(self) -> None:
        for name in (
            "max_demands",
            "max_sources",
            "max_capabilities",
            "max_transformations",
            "max_evaluated_routes",
            "max_returned",
        ):
            if not 1 <= getattr(self, name) <= 10000:
                raise DomainError(f"{name} must be between 1 and 10000.")


@dataclass(frozen=True, slots=True)
class PerUnitCost:
    """An exact, explicit cost per quantity unit; never inferred or defaulted."""

    amount: Decimal
    currency: str
    unit: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise DomainError("Per-unit cost must be a finite exact decimal.")
        if self.amount < 0:
            raise DomainError("Per-unit cost cannot be negative.")
        _validate_currency(self.currency)
        if not self.unit or self.unit.strip() != self.unit:
            raise DomainError("Per-unit cost requires a canonical unit code.")


@dataclass(frozen=True, slots=True)
class FixedCost:
    label: str
    amount: Money

    def __post_init__(self) -> None:
        if not self.label.strip():
            raise DomainError("Fixed cost label is required.")


@dataclass(frozen=True, slots=True)
class EconomicAssumptions:
    """Explicit assessment economics. Omitted components are disclosed, never zero."""

    currency: str
    perspective: EconomicPerspectiveChoice
    transport_cost_per_unit: PerUnitCost | None = None
    fixed_costs: tuple[FixedCost, ...] = ()
    transport_applicable: bool = True
    fixed_costs_applicable: bool = True

    def __post_init__(self) -> None:
        _validate_currency(self.currency)
        if self.transport_cost_per_unit is not None and not self.transport_applicable:
            raise DomainError("A supplied transport cost is applicable by definition.")
        if self.transport_cost_per_unit is not None:
            if self.transport_cost_per_unit.currency != self.currency:
                raise DomainError("Transport cost currency must match the assessment currency.")
        labels = [item.label for item in self.fixed_costs]
        if len(set(labels)) != len(labels):
            raise DomainError("Fixed cost labels must be unique.")
        for item in self.fixed_costs:
            if item.amount.currency != self.currency:
                raise DomainError("Fixed cost currency must match the assessment currency.")


def available_quantity(
    *,
    state: ResourceState,
    reservations: Sequence[Reservation],
    now: datetime,
) -> Quantity:
    """Current head quantity minus active, unexpired holds — exact arithmetic."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise DomainError("Availability evaluation requires a timezone-aware time.")
    reserved = active_reserved_quantity(
        list(reservations),
        now=now,
        unit=state.quantity.unit,
        unit_registry_version=state.quantity.unit_registry_version,
    )
    remaining = _fraction_to_decimal(Fraction(state.quantity.value) - Fraction(reserved.value))
    if remaining < 0:
        # Reservation invariants make this unreachable; fail closed rather than
        # inventing negative availability.
        raise DomainError("Active reservations exceed the ResourceState quantity.")
    return Quantity(remaining, state.quantity.unit, state.quantity.unit_registry_version)


_BLOCKER_CATEGORIES: dict[str, str] = {
    "INSUFFICIENT_QUANTITY": "QUANTITY_SHORTFALL",
    "STATE_MISMATCH": "MATERIAL_OR_STATE_INCOMPATIBLE",
    "UNIT_INCOMPATIBLE": "UNIT_INCOMPATIBLE",
    "DEMAND_EXPIRED": "EXPIRED_OR_INACTIVE_DEMAND",
    "CAPACITY_INSUFFICIENT": "CAPACITY_SHORTFALL",
    "CAPABILITY_INACTIVE": "CAPABILITY_UNAVAILABLE",
    "TRANSFORMATION_UNAVAILABLE": "TRANSFORMATION_UNAVAILABLE",
    "LOCATION_INFEASIBLE": "LOCATION_INFEASIBLE",
    "TIME_WINDOW_CONFLICT": "TIME_WINDOW_CONFLICT",
    "REGULATORY_BLOCK": "REGULATORY_BLOCKED",
    "SAFETY_BLOCK": "SAFETY_BLOCKED",
}

# Static, category-level hints about what information or change could resolve a
# blocker. They are advisory only: resolving a blocker never guarantees
# feasibility, and no hint authorizes any physical or commercial operation.
_REMEDIATION_HINTS: dict[str, str] = {
    "QUANTITY_SHORTFALL": (
        "Additional available quantity of the source state, or a lower demand minimum, "
        "would be required before this route can be feasible."
    ),
    "MATERIAL_OR_STATE_INCOMPATIBLE": (
        "A supported transformation from the source state to the demanded state, or a "
        "demand accepting the source state, would be required."
    ),
    "UNIT_INCOMPATIBLE": (
        "A versioned unit-registry conversion between the incompatible units would be "
        "required; units are never silently equated."
    ),
    "EXPIRED_OR_INACTIVE_DEMAND": (
        "The demand must be reactivated by its owner before it can be assessed."
    ),
    "CAPACITY_SHORTFALL": (
        "Additional declared capacity on the eligible capability, or a smaller demand "
        "quantity, would be required."
    ),
    "CAPABILITY_UNAVAILABLE": (
        "The processing capability must be active and eligible for the transformation."
    ),
    "TRANSFORMATION_UNAVAILABLE": (
        "A supported transformation definition covering this input state would be required."
    ),
    "LOCATION_INFEASIBLE": (
        "A demand location matching the source location, or an applicable logistics leg "
        "(not currently represented), would be required."
    ),
    "TIME_WINDOW_CONFLICT": (
        "Overlapping timing windows between source availability and demand timing would "
        "be required."
    ),
    "REGULATORY_BLOCKED": (
        "Qualified regulatory review of the route is required; CRR never treats a route "
        "as regulatorily eligible without it."
    ),
    "SAFETY_BLOCKED": (
        "Qualified safety review of the route is required; CRR never treats a route as "
        "safe without it."
    ),
    "AVAILABILITY_UNKNOWN": (
        "Consistent canonical units for the resource state and its active reservations "
        "would be required to determine availability reliably."
    ),
    "OTHER_CONSTRAINT": (
        "Review the rejection code and message; the underlying constraint must be "
        "resolved by its owner."
    ),
}


@dataclass(frozen=True, slots=True)
class Blocker:
    """An actionable reason a potential opportunity is not currently feasible."""

    category: str
    code: str
    object_id: str
    message: str
    quantified_requirement: str | None = None
    remediation: str | None = None


@dataclass(frozen=True, slots=True)
class CandidateEconomics:
    status: EconomicsStatus
    perspective: EconomicPerspectiveChoice
    currency: str
    basis: Quantity | None
    total: Money | None
    per_output_unit: Fraction | None
    components: tuple[tuple[str, Money], ...]
    missing: tuple[str, ...]
    not_included: tuple[str, ...]
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AssessedCandidate:
    candidate: RouteCandidate
    route_kind: str
    available_quantity: Quantity
    economics: CandidateEconomics | None
    mandatory_unknowns: tuple[str, ...]
    blockers: tuple[Blocker, ...]
    rank: int | None = None


@dataclass(frozen=True, slots=True)
class RankedCandidate:
    candidate_id: str
    rank: int
    per_output_unit: Fraction
    total: Money


@dataclass(frozen=True, slots=True)
class AssessmentResult:
    direction: AssessmentDirection
    organization_id: str
    subject_id: str
    evaluated_at: datetime
    available_quantity: Quantity | None
    candidates: tuple[AssessedCandidate, ...]
    blockers: tuple[Blocker, ...]
    ranking: tuple[RankedCandidate, ...]
    excluded_candidate_ids: tuple[str, ...]
    evaluated_routes: int
    truncated: bool
    limits: AssessmentLimits
    provenance: dict[str, Any]


def _demand_price_per_unit(demand: Demand) -> tuple[Decimal, str] | None:
    """Read the declared acquisition price convention from pricing_constraints."""
    constraints = demand.pricing_constraints
    raw = constraints.get("price_per_unit") if isinstance(constraints, dict) else None
    if not isinstance(raw, dict):
        return None
    value = raw.get("value")
    currency = raw.get("currency")
    if not isinstance(value, str) or not isinstance(currency, str):
        return None
    try:
        amount = Decimal(value)
    except ValueError:
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return amount, currency


def _capability_processing_per_unit(capability: Capability) -> tuple[Decimal, str, str] | None:
    """Read the declared processing cost convention from processing_cost."""
    raw = capability.processing_cost.get("per_input_unit")
    if not isinstance(raw, dict):
        return None
    value = raw.get("value")
    currency = raw.get("currency")
    unit = raw.get("unit", "input")
    if not isinstance(value, str) or not isinstance(currency, str) or not isinstance(unit, str):
        return None
    try:
        amount = Decimal(value)
    except ValueError:
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return amount, currency, unit


def _mandatory_unknowns(source: ResourceState, demand: Demand) -> tuple[str, ...]:
    """Assessment-level unknown mandatory quality attributes (never silently passed)."""
    requirements = demand.quality_requirements
    raw = requirements.get("required_keys") if isinstance(requirements, dict) else None
    if not isinstance(raw, list):
        return ()
    missing = sorted(
        key for key in raw if isinstance(key, str) and key and key not in source.quality
    )
    if not missing:
        return ()
    return (
        "UNKNOWN_QUALITY: source ResourceState quality lacks required attributes: "
        + ", ".join(missing),
    )


def _candidate_economics(
    *,
    route_kind: str,
    source: ResourceState,
    demand: Demand,
    transformation: Transformation | None,
    capability: Capability | None,
    assumptions: EconomicAssumptions,
    unit_registry: UnitRegistry,
) -> CandidateEconomics:
    perspective = assumptions.perspective
    currency = assumptions.currency
    basis = demand.quantity_target
    missing: list[str] = []
    reasons: list[str] = []
    not_included: list[str] = []

    def result(
        status: EconomicsStatus,
        total: Money | None = None,
        per_unit: Fraction | None = None,
        components: tuple[tuple[str, Money], ...] = (),
    ) -> CandidateEconomics:
        return CandidateEconomics(
            status,
            perspective,
            currency,
            basis,
            total,
            per_unit,
            components,
            tuple(missing),
            tuple(not_included),
            tuple(reasons),
        )

    try:
        target_in_source = unit_registry.convert(demand.quantity_target, source.quantity.unit)
    except DomainError as exc:
        reasons.append(f"Demand target unit cannot be converted to the source unit: {exc}")
        return result(EconomicsStatus.INCOMPARABLE)

    # Required input quantity in the source unit (exact; yield uses target yield).
    required_input = Fraction(target_in_source.value)
    if route_kind == "TRANSFORMATION":
        if transformation is None:
            raise DomainError("A transformation route requires its transformation definition.")
        if transformation.yield_target <= 0:
            reasons.append("Transformation target yield must be positive.")
            return result(EconomicsStatus.UNKNOWN)
        required_input = required_input / Fraction(transformation.yield_target)
        if not _terminates(required_input):
            missing.append("required_input_quantity")
            reasons.append(
                "Required input = target output / target yield is non-terminating; "
                "an explicit versioned rounding policy is required before comparison."
            )
            return result(EconomicsStatus.UNKNOWN)

    price = _demand_price_per_unit(demand)
    if price is None:
        missing.append("material_price_per_unit (demand.pricing_constraints.price_per_unit)")
    elif price[1] != currency:
        reasons.append(f"Declared material price currency {price[1]} does not match {currency}.")

    components: list[tuple[str, Money]] = []
    material_money: Money | None = None
    if price is not None and price[1] == currency:
        material_money = Money(price[0] * demand.quantity_target.value, currency)
        components.append(("material_acquisition", material_money))

    if route_kind == "TRANSFORMATION":
        processing = _capability_processing_per_unit(capability) if capability is not None else None
        if processing is None:
            missing.append(
                "processing_cost_per_input_unit (capability.processing_cost.per_input_unit)"
            )
        else:
            amount, cost_currency, cost_unit = processing
            if cost_currency != currency:
                reasons.append(
                    f"Processing cost currency {cost_currency} does not match {currency}."
                )
            elif cost_unit != "input" and cost_unit != source.quantity.unit:
                reasons.append(
                    f"Processing cost unit {cost_unit!r} is neither the source unit "
                    f"{source.quantity.unit!r} nor the generic input basis."
                )
            else:
                components.append(
                    ("processing", Money(amount * _fraction_to_decimal(required_input), currency))
                )
    else:
        not_included.append("processing (direct route)")

    if assumptions.transport_cost_per_unit is None:
        if assumptions.transport_applicable:
            not_included.append("transport (applicable, not supplied)")
        else:
            not_included.append("transport (declared not applicable)")
    elif assumptions.transport_cost_per_unit.unit != source.quantity.unit:
        reasons.append(
            f"Transport cost unit {assumptions.transport_cost_per_unit.unit!r} "
            f"does not match source unit {source.quantity.unit!r}."
        )
    else:
        components.append(
            (
                "transport",
                Money(
                    assumptions.transport_cost_per_unit.amount
                    * _fraction_to_decimal(required_input),
                    currency,
                ),
            )
        )

    for fixed in assumptions.fixed_costs:
        components.append((f"fixed:{fixed.label}", fixed.amount))
    if not assumptions.fixed_costs:
        if assumptions.fixed_costs_applicable:
            not_included.append("fixed_costs (applicable, not supplied)")
        else:
            not_included.append("fixed_costs (declared not applicable)")

    # Partial totals are disclosed over the supplied components only; the PARTIAL
    # status + not_included list make clear the total is incomplete, never zero-filled.
    total = Money(Decimal("0"), currency)
    for _label, money in components:
        total = total.add(money)

    if missing:
        return result(EconomicsStatus.UNKNOWN, components=tuple(components))
    if reasons:
        return result(EconomicsStatus.INCOMPARABLE, components=tuple(components))
    if any("applicable, not supplied" in item for item in not_included):
        # Never let an incomplete applicable cost set receive a complete ranking.
        return result(
            EconomicsStatus.PARTIAL,
            total=total,
            per_unit=Fraction(total.amount) / Fraction(demand.quantity_target.value),
            components=tuple(components),
        )
    if perspective is EconomicPerspectiveChoice.SUPPLIER:
        # Contract semantics (CRR_ASSESSMENT_CONTRACT.md): supplier net recovery =
        # material revenue - (processing + transport + fixed costs). The previous
        # implementation computed total - non_material, which silently dropped the
        # supplier-borne costs and returned the gross material price as "net".
        if material_money is None:
            # Unreachable when status is COMPARABLE (missing price -> UNKNOWN earlier),
            # but fail closed rather than invent a net.
            return result(EconomicsStatus.UNKNOWN, components=tuple(components))
        cost_total = Money(Decimal("0"), currency)
        for label, money in components:
            if label != "material_acquisition":
                cost_total = cost_total.add(money)
        net = Money(
            _fraction_to_decimal(Fraction(material_money.amount) - Fraction(cost_total.amount)),
            currency,
        )
        return result(
            EconomicsStatus.COMPARABLE,
            total=net,
            per_unit=Fraction(net.amount) / Fraction(demand.quantity_target.value),
            components=tuple(components),
        )
    return result(
        EconomicsStatus.COMPARABLE,
        total=total,
        per_unit=Fraction(total.amount) / Fraction(demand.quantity_target.value),
        components=tuple(components),
    )


def _blockers_for(
    candidate: RouteCandidate,
    *,
    available: Quantity,
    demand: Demand,
    source: ResourceState,
    unit_registry: UnitRegistry,
) -> tuple[Blocker, ...]:
    blockers: list[Blocker] = []
    for rejection in candidate.rejections:
        category = _BLOCKER_CATEGORIES.get(rejection.code, "OTHER_CONSTRAINT")
        quantified: str | None = None
        if rejection.code == "INSUFFICIENT_QUANTITY" and candidate.legs[0].kind == "DIRECT":
            try:
                demand_min = unit_registry.convert(demand.quantity_min, source.quantity.unit)
                shortfall = _fraction_to_decimal(
                    Fraction(demand_min.value) - Fraction(available.value)
                )
                if shortfall > 0:
                    quantified = f"quantity shortfall: {shortfall} {source.quantity.unit}"
            except DomainError:
                quantified = None
        blockers.append(
            Blocker(
                category,
                rejection.code,
                rejection.object_id,
                rejection.message,
                quantified,
                _REMEDIATION_HINTS.get(category),
            )
        )
    return tuple(blockers)


def _transformations_by_input_state(
    transformations: Sequence[Transformation],
) -> dict[str, list[Transformation]]:
    """Index transformations once by input state type (identical matching semantics).

    Previously the same ``any(spec state_type == source.state_type)`` scan ran for
    every evaluated source; indexing it removes the repeated O(T) scan per source
    without changing which transformations match.
    """
    index: dict[str, list[Transformation]] = {}
    for item in transformations:
        for spec in item.input_specifications:
            if isinstance(spec, dict) and isinstance(spec.get("state_type"), str):
                index.setdefault(spec["state_type"], []).append(item)
    return index


class _Budget:
    def __init__(self, limits: AssessmentLimits) -> None:
        self.limits = limits
        self.evaluated = 0
        self.truncated = False

    def spend(self) -> bool:
        if self.evaluated >= self.limits.max_evaluated_routes:
            self.truncated = True
            return False
        self.evaluated += 1
        return True


def _assessed(
    candidate: RouteCandidate,
    route_kind: str,
    source: ResourceState,
    demand: Demand,
    available: Quantity,
    transformation: Transformation | None,
    capability: Capability | None,
    economics: EconomicAssumptions | None,
    unit_registry: UnitRegistry,
) -> AssessedCandidate:
    if economics is None:
        candidate_economics = CandidateEconomics(
            EconomicsStatus.NOT_APPLICABLE,
            EconomicPerspectiveChoice.BUYER,
            "",
            None,
            None,
            None,
            (),
            (),
            ("economics not requested",),
            (),
        )
    else:
        candidate_economics = _candidate_economics(
            route_kind=route_kind,
            source=source,
            demand=demand,
            transformation=transformation,
            capability=capability,
            assumptions=economics,
            unit_registry=unit_registry,
        )
    unknowns = _mandatory_unknowns(source, demand)
    blockers = _blockers_for(
        candidate, available=available, demand=demand, source=source, unit_registry=unit_registry
    )
    return AssessedCandidate(
        candidate=candidate,
        route_kind=route_kind,
        available_quantity=available,
        economics=candidate_economics,
        mandatory_unknowns=unknowns,
        blockers=blockers,
    )


def _evaluate_pair(
    *,
    source: ResourceState,
    demand: Demand,
    available: Quantity,
    capabilities: Sequence[Capability],
    matching_transformations: Sequence[Transformation],
    unit_registry: UnitRegistry,
    budget: _Budget,
    economics: EconomicAssumptions | None,
    now: datetime,
) -> list[AssessedCandidate]:
    """One shared evaluation path for both query directions."""
    evaluated_source = replace(source, quantity=available)
    results: list[AssessedCandidate] = []
    capability_by_id = {item.id: item for item in capabilities}

    if budget.spend():
        direct = evaluate_direct_route(
            source_id=source.id,
            source_version=source.version,
            source_organization_id=source.organization_id,
            source_state_type=source.state_type,
            source_quantity=available,
            demand_id=demand.id,
            demand_version=demand.version,
            demand_organization_id=demand.organization_id,
            demand_state_type=demand.required_state,
            demand_min=demand.quantity_min,
            demand_max=demand.quantity_max,
            demand_active=demand.status.value == "ACTIVE",
            unit_registry=unit_registry,
            evaluated_at=now,
        )
        location_id = demand.location_constraints.get("location_id")
        if isinstance(location_id, str) and location_id and location_id != source.location_id:
            direct = replace(
                direct,
                status=RouteStatus.INFEASIBLE,
                rejections=direct.rejections
                + (
                    Rejection(
                        "LOCATION_INFEASIBLE",
                        source.location_id,
                        "Source location does not satisfy demand location.",
                    ),
                ),
            )
        results.append(
            _assessed(
                direct, "DIRECT", source, demand, available, None, None, economics, unit_registry
            )
        )

    for transformation in sorted(matching_transformations, key=lambda item: item.id):
        for capability_id in sorted(transformation.eligible_capability_ids):
            if not budget.spend():
                break
            capability = capability_by_id.get(capability_id)
            if capability is None:
                continue
            start_at = max(demand.timing_start, source.effective_at).astimezone(UTC)
            candidate = evaluate_transformation_route(
                source=evaluated_source,
                demand=demand,
                capability=capability,
                transformation=transformation,
                unit_registry=unit_registry,
                start_at=start_at,
            )
            regulatory = evaluate_regulatory_eligibility(
                demand=demand, capability=capability, transformation=transformation
            )
            if regulatory:
                candidate = replace(
                    candidate,
                    status=RouteStatus.INFEASIBLE,
                    rejections=candidate.rejections + regulatory,
                )
            results.append(
                _assessed(
                    candidate,
                    "TRANSFORMATION",
                    source,
                    demand,
                    available,
                    transformation,
                    capability,
                    economics,
                    unit_registry,
                )
            )
    return results


def _rank(
    assessed: list[AssessedCandidate],
    economics: EconomicAssumptions | None,
) -> tuple[tuple[RankedCandidate, ...], tuple[str, ...], list[AssessedCandidate]]:
    if economics is None:
        return (), tuple(item.candidate.id for item in assessed), assessed
    triples: list[tuple[AssessedCandidate, Fraction, Money]] = []
    for item in assessed:
        eco = item.economics
        if (
            item.candidate.status is RouteStatus.FEASIBLE
            and not item.mandatory_unknowns
            and eco is not None
            and eco.status is EconomicsStatus.COMPARABLE
            and eco.per_output_unit is not None
            and eco.total is not None
        ):
            triples.append((item, eco.per_output_unit, eco.total))
    supplier = economics.perspective is EconomicPerspectiveChoice.SUPPLIER
    triples.sort(key=lambda triple: (-triple[1] if supplier else triple[1], triple[0].candidate.id))
    ranked = tuple(
        RankedCandidate(
            candidate_id=item.candidate.id,
            rank=index + 1,
            per_output_unit=per_unit,
            total=total,
        )
        for index, (item, per_unit, total) in enumerate(triples)
    )
    rank_by_id = {entry.candidate_id: entry.rank for entry in ranked}
    comparable_ids = set(rank_by_id)
    excluded = tuple(
        item.candidate.id
        for item in assessed
        if item.candidate.status is RouteStatus.FEASIBLE and item.candidate.id not in comparable_ids
    )
    updated = [replace(item, rank=rank_by_id.get(item.candidate.id)) for item in assessed]
    return ranked, excluded, updated


def _aggregate_blockers(candidates: Sequence[AssessedCandidate]) -> tuple[Blocker, ...]:
    seen: dict[tuple[str, str, str], Blocker] = {}
    for item in candidates:
        for blocker in item.blockers:
            key = (blocker.category, blocker.code, blocker.object_id)
            if key not in seen:
                seen[key] = blocker
    return tuple(seen[key] for key in sorted(seen))


def _finalize(
    *,
    direction: AssessmentDirection,
    organization_id: str,
    subject_id: str,
    evaluated_at: datetime,
    available: Quantity | None,
    assessed: list[AssessedCandidate],
    budget: _Budget,
    limits: AssessmentLimits,
    economics: EconomicAssumptions | None,
    extra_provenance: dict[str, Any],
) -> AssessmentResult:
    ranked, excluded, assessed = _rank(assessed, economics)
    ordered = sorted(
        assessed,
        key=lambda item: (item.candidate.status is not RouteStatus.FEASIBLE, item.candidate.id),
    )
    returned = ordered[: limits.max_returned]
    truncated = budget.truncated or len(ordered) > limits.max_returned
    provenance = {
        "source": "CRR_ASSESSMENT_ENGINE",
        "assessment_contract_version": ASSESSMENT_CONTRACT_VERSION,
        "economics_limitations": [
            "single transport leg assumed between source and capability location; "
            "multi-leg logistics are not represented",
            "ranking covers comparable feasible candidates only; "
            "it is not network-wide optimization",
        ],
        "direction": direction.value,
        "evaluated_routes": budget.evaluated,
        "truncated": truncated,
        "limits": {
            "max_demands": limits.max_demands,
            "max_sources": limits.max_sources,
            "max_capabilities": limits.max_capabilities,
            "max_transformations": limits.max_transformations,
            "max_evaluated_routes": limits.max_evaluated_routes,
            "max_returned": limits.max_returned,
        },
        **extra_provenance,
    }
    return AssessmentResult(
        direction=direction,
        organization_id=organization_id,
        subject_id=subject_id,
        evaluated_at=evaluated_at.astimezone(UTC),
        available_quantity=available,
        candidates=tuple(returned),
        blockers=_aggregate_blockers(assessed),
        ranking=ranked,
        excluded_candidate_ids=excluded,
        evaluated_routes=budget.evaluated,
        truncated=truncated,
        limits=limits,
        provenance=provenance,
    )


def assess_resource_first(
    *,
    source: ResourceState,
    demands: Sequence[Demand],
    capabilities: Sequence[Capability],
    transformations: Sequence[Transformation],
    reservations: Sequence[Reservation],
    unit_registry: UnitRegistry,
    limits: AssessmentLimits,
    economics: EconomicAssumptions | None,
    now: datetime,
) -> AssessmentResult:
    """Given an available resource, discover and assess authorized demands."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise DomainError("Assessment time must be timezone-aware.")
    evaluated_at = now.astimezone(UTC)
    budget = _Budget(limits)
    assessed: list[AssessedCandidate] = []
    scanned = 0
    # Index the same truncated list the evaluator used before, so matching
    # semantics are byte-identical to the pre-index implementation.
    transformation_index = _transformations_by_input_state(
        transformations[: limits.max_transformations]
    )
    try:
        available = available_quantity(state=source, reservations=reservations, now=evaluated_at)
    except DomainError as exc:
        result = _finalize(
            direction=AssessmentDirection.RESOURCE_FIRST,
            organization_id=source.organization_id,
            subject_id=source.id,
            evaluated_at=evaluated_at,
            available=None,
            assessed=[],
            budget=budget,
            limits=limits,
            economics=economics,
            extra_provenance={
                "unit_registry_version": unit_registry.version,
                "scanned_demands": 0,
                "availability_error": str(exc),
                "subject_versions": {"resource_state_version": source.version},
            },
        )
        return replace(
            result,
            blockers=(
                Blocker(
                    "AVAILABILITY_UNKNOWN",
                    "AVAILABILITY_UNKNOWN",
                    source.id,
                    f"Available quantity could not be determined reliably: {exc}",
                    _REMEDIATION_HINTS["AVAILABILITY_UNKNOWN"],
                ),
            )
            + result.blockers,
        )
    matching_transformations = transformation_index.get(source.state_type, [])
    for demand in sorted(demands, key=lambda item: item.id)[: limits.max_demands]:
        if demand.organization_id != source.organization_id:
            continue
        scanned += 1
        assessed.extend(
            _evaluate_pair(
                source=source,
                demand=demand,
                available=available,
                capabilities=capabilities[: limits.max_capabilities],
                matching_transformations=matching_transformations,
                unit_registry=unit_registry,
                budget=budget,
                economics=economics,
                now=evaluated_at,
            )
        )
        if budget.truncated:
            break
    return _finalize(
        direction=AssessmentDirection.RESOURCE_FIRST,
        organization_id=source.organization_id,
        subject_id=source.id,
        evaluated_at=evaluated_at,
        available=available,
        assessed=assessed,
        budget=budget,
        limits=limits,
        economics=economics,
        extra_provenance={
            "unit_registry_version": unit_registry.version,
            "scanned_demands": scanned,
            "reserved_quantity": {
                "value": str(
                    _fraction_to_decimal(
                        Fraction(source.quantity.value) - Fraction(available.value)
                    )
                ),
                "unit": source.quantity.unit,
            },
            "subject_versions": {"resource_state_version": source.version},
        },
    )


def assess_demand_first(
    *,
    demand: Demand,
    sources: Sequence[tuple[ResourceState, Sequence[Reservation]]],
    capabilities: Sequence[Capability],
    transformations: Sequence[Transformation],
    unit_registry: UnitRegistry,
    limits: AssessmentLimits,
    economics: EconomicAssumptions | None,
    now: datetime,
) -> AssessmentResult:
    """Given an industrial requirement, discover and assess authorized sources."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise DomainError("Assessment time must be timezone-aware.")
    evaluated_at = now.astimezone(UTC)
    budget = _Budget(limits)
    assessed: list[AssessedCandidate] = []
    scanned = 0
    subject_availability: list[dict[str, Any]] = []
    transformation_index = _transformations_by_input_state(
        transformations[: limits.max_transformations]
    )
    for source, reservations in sorted(sources, key=lambda pair: pair[0].id)[: limits.max_sources]:
        if source.organization_id != demand.organization_id:
            continue
        scanned += 1
        try:
            available = available_quantity(
                state=source, reservations=reservations, now=evaluated_at
            )
        except DomainError:
            # Fail closed: an unreliable balance is an explicit blocker, not zero.
            subject_availability.append(
                {
                    "resource_state_id": source.id,
                    "resource_state_version": source.version,
                    "available_quantity": None,
                    "availability_error": "active holds use an incompatible canonical unit",
                }
            )
            continue
        subject_availability.append(
            {
                "resource_state_id": source.id,
                "resource_state_version": source.version,
                "available_quantity": {
                    "value": str(available.value),
                    "unit": available.unit,
                },
            }
        )
        assessed.extend(
            _evaluate_pair(
                source=source,
                demand=demand,
                available=available,
                capabilities=capabilities[: limits.max_capabilities],
                matching_transformations=transformation_index.get(source.state_type, []),
                unit_registry=unit_registry,
                budget=budget,
                economics=economics,
                now=evaluated_at,
            )
        )
        if budget.truncated:
            break
    return _finalize(
        direction=AssessmentDirection.DEMAND_FIRST,
        organization_id=demand.organization_id,
        subject_id=demand.id,
        evaluated_at=evaluated_at,
        available=None,
        assessed=assessed,
        budget=budget,
        limits=limits,
        economics=economics,
        extra_provenance={
            "unit_registry_version": unit_registry.version,
            "scanned_sources": scanned,
            "subject_versions": {"demand_version": demand.version},
            "source_availability": subject_availability,
        },
    )


@dataclass(frozen=True, slots=True)
class HypotheticalOverrides:
    """Explicitly hypothetical changes applied to in-memory copies only.

    A scenario assessment never mutates canonical state, never persists anything,
    never authorizes physical or commercial operations, and never converts a
    hypothetical condition into verified knowledge.
    """

    additional_quantity: Quantity | None = None
    established_quality_keys: tuple[str, ...] = ()
    transport_cost_per_unit: PerUnitCost | None = None

    def is_empty(self) -> bool:
        return (
            self.additional_quantity is None
            and not self.established_quality_keys
            and self.transport_cost_per_unit is None
        )

    def describe(self) -> dict[str, Any]:
        return {
            "additional_quantity": (
                None
                if self.additional_quantity is None
                else {
                    "value": str(self.additional_quantity.value),
                    "unit": self.additional_quantity.unit,
                }
            ),
            "established_quality_keys": list(self.established_quality_keys),
            "transport_cost_per_unit": (
                None
                if self.transport_cost_per_unit is None
                else {
                    "amount": str(self.transport_cost_per_unit.amount),
                    "currency": self.transport_cost_per_unit.currency,
                    "unit": self.transport_cost_per_unit.unit,
                }
            ),
        }


HYPOTHETICAL_QUALITY_MARKER = "HYPOTHETICAL_ESTABLISHED_NOT_VERIFIED"


def assess_resource_first_hypothetical(
    *,
    source: ResourceState,
    overrides: HypotheticalOverrides,
    unit_registry: UnitRegistry,
    **kwargs: Any,
) -> AssessmentResult:
    """Resource-first assessment under explicitly hypothetical overrides.

    The overrides are applied to in-memory copies of the source state and the
    economic assumptions. Nothing is persisted; the canonical source, its
    reservations and all stored records are untouched. The result provenance
    marks the assessment as hypothetical and lists every override applied.
    """
    if overrides.is_empty():
        raise DomainError("A scenario assessment requires at least one hypothetical override.")
    hypothetical_source = source
    if overrides.additional_quantity is not None:
        additional = unit_registry.convert(overrides.additional_quantity, source.quantity.unit)
        total = _fraction_to_decimal(Fraction(source.quantity.value) + Fraction(additional.value))
        hypothetical_source = replace(
            hypothetical_source,
            quantity=Quantity(total, source.quantity.unit, source.quantity.unit_registry_version),
            provenance={
                **dict(source.provenance),
                "hypothetical_additional_quantity": {
                    "value": str(additional.value),
                    "unit": additional.unit,
                },
            },
        )
    if overrides.established_quality_keys:
        merged_quality = dict(source.quality)
        for key in overrides.established_quality_keys:
            merged_quality[key] = HYPOTHETICAL_QUALITY_MARKER
        hypothetical_source = replace(hypothetical_source, quality=merged_quality)
    hypothetical_economics = kwargs.get("economics")
    if overrides.transport_cost_per_unit is not None:
        if hypothetical_economics is None:
            raise DomainError(
                "A transport-cost override requires economics to be requested in the scenario."
            )
        hypothetical_economics = replace(
            hypothetical_economics, transport_cost_per_unit=overrides.transport_cost_per_unit
        )
        kwargs["economics"] = hypothetical_economics
    result = assess_resource_first(
        source=hypothetical_source, unit_registry=unit_registry, **kwargs
    )
    return replace(
        result,
        provenance={
            **result.provenance,
            "hypothetical": {
                "active": True,
                "overrides": overrides.describe(),
                "mutates_canonical_state": False,
                "authorizes_operations": False,
                "establishes_verified_knowledge": False,
                "note": (
                    "Scenario results are computed from explicitly hypothetical inputs. "
                    "They do not establish feasibility, suitability, safety, regulatory "
                    "eligibility or any real-world outcome."
                ),
            },
        },
    )
