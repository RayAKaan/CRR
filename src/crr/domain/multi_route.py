"""MD011 bounded depth-two transformation routing (read-only, derived only).

A route is a derived computational object, never a canonical physical outcome.
Depth policy (MD011-B): direct (0), single transformation (1), two transformations
(2, new in MD011). Conservative cycle policy: a route may not repeat a
transformation identifier and may not return to the source state type
(A -> B -> A and self loops are excluded); such pathways are disclosed in
provenance as excluded by policy, not proven physically impossible.

All quantity arithmetic is exact (Fraction); all constraint evaluation reuses the
same deterministic semantics as the single-hop router.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Any

from crr.domain.capability import Capability, CapabilityStatus
from crr.domain.demand import Demand, DemandStatus
from crr.domain.errors import DomainError, TenantBoundaryError
from crr.domain.quantity import Quantity, UnitRegistry
from crr.domain.resource_state import ResourceState
from crr.domain.routing import Rejection, RouteCandidate, RouteLeg, RouteStatus, _reject
from crr.domain.transformation import Transformation, TransformationStatus

MAX_ROUTE_DEPTH = 2

# Conservative cycle policy: repeated transformation ids and revisiting the source
# state type are excluded. Disclosed, not claimed physically impossible.
CYCLE_POLICY = (
    "no repeated transformation id; no return to the source state type "
    "(A->B->A and self loops excluded by conservative policy)"
)


def _spec_state_types(specifications: tuple[dict[str, Any], ...] | dict[str, Any]) -> list[str]:
    values: list[str] = []
    items = specifications.values() if isinstance(specifications, dict) else specifications
    for spec in items:
        if isinstance(spec, dict):
            value = spec.get("state_type")
            if isinstance(value, str) and value:
                values.append(value)
    return values


def _spec_keys(specifications, field: str) -> set[str]:
    """Optional declared quality keys in spec dicts (fail-closed only when declared)."""
    keys: set[str] = set()
    items = specifications.values() if isinstance(specifications, dict) else specifications
    for spec in items:
        if isinstance(spec, dict):
            raw = spec.get(field)
            if isinstance(raw, list):
                keys.update(k for k in raw if isinstance(k, str) and k)
    return keys


def _established_keys(transformation: Transformation) -> set[str]:
    keys = _spec_keys(transformation.output_specifications, "established_quality_keys")
    effects = transformation.quality_effects
    if isinstance(effects, dict):
        raw = effects.get("established_keys")
        if isinstance(raw, list):
            keys.update(k for k in raw if isinstance(k, str) and k)
    return keys


def intermediate_state_type(first: Transformation, second: Transformation) -> str | None:
    """The output state of ``first`` that is a valid input state of ``second``."""
    outputs = set(_spec_state_types(first.output_specifications))
    for state_type in _spec_state_types(second.input_specifications):
        if state_type in outputs:
            return state_type
    return None


def guaranteed_output(available: Decimal, *transformations: Transformation) -> Fraction:
    """Exact chained minimum-guaranteed output: input x prod(yield_min)."""
    value = Fraction(available)
    for transformation in transformations:
        value = value * Fraction(transformation.yield_min)
    return value


def required_input_for(target: Fraction, *transformations: Transformation) -> Fraction:
    """Exact inverse-yield required input: target / prod(yield_target)."""
    value = Fraction(target)
    for transformation in reversed(transformations):
        if transformation.yield_target <= 0:
            raise DomainError("Transformation target yield must be positive.")
        value = value / Fraction(transformation.yield_target)
    return value


def evaluate_depth_two_route(
    *,
    source: ResourceState,
    demand: Demand,
    first: Transformation,
    first_capability: Capability,
    second: Transformation,
    second_capability: Capability,
    available: Quantity,
    unit_registry: UnitRegistry,
    start_at: datetime,
) -> RouteCandidate:
    """Evaluate a two-transformation route; derived only, no mutation."""
    if start_at.tzinfo is None or start_at.utcoffset() is None:
        raise DomainError("Route start time must include a timezone.")
    start = start_at.astimezone(UTC)
    org = source.organization_id
    if demand.organization_id != org:
        raise TenantBoundaryError("Routing source and target must share an organization.")
    for obj in (first, second, first_capability, second_capability):
        if obj.organization_id != org:
            raise TenantBoundaryError(f"{obj.__class__.__name__} belongs to another organization.")

    rejections: list[Rejection] = []
    if demand.status is not DemandStatus.ACTIVE:
        rejections.append(_reject("DEMAND_EXPIRED", demand.id, "Demand is not ACTIVE."))
    if available.value <= 0:
        rejections.append(
            _reject("INSUFFICIENT_QUANTITY", source.id, "Zero quantity is not routing supply.")
        )

    mid = intermediate_state_type(first, second)
    if mid is None:
        rejections.append(
            _reject(
                "STATE_MISMATCH",
                second.id,
                "No first-transformation output state satisfies the second transformation input.",
            )
        )
    if first.id == second.id:
        rejections.append(
            _reject("CYCLE_EXCLUDED", first.id, "Repeated transformation id excluded by policy.")
        )
    if mid is not None and mid == source.state_type:
        rejections.append(
            _reject(
                "CYCLE_EXCLUDED",
                source.id,
                "Intermediate state equals the source state; excluded by policy.",
            )
        )
    if demand.required_state == source.state_type:
        rejections.append(
            _reject(
                "CYCLE_EXCLUDED",
                demand.id,
                "Two-step route returns to the source state type (A->B->A); excluded by policy.",
            )
        )
    if source.state_type not in _spec_state_types(first.input_specifications):
        rejections.append(
            _reject(
                "STATE_MISMATCH",
                first.id,
                "Source state does not satisfy first transformation input.",
            )
        )
    if demand.required_state not in _spec_state_types(second.output_specifications):
        rejections.append(
            _reject(
                "STATE_MISMATCH",
                demand.id,
                "Demand state does not satisfy second transformation output.",
            )
        )

    # CP05 (MD012): a matching state type is NOT sufficient when mandatory quality
    # keys are declared but unresolved. Fail closed only where contracts declare
    # keys; undeclared quality makes no claim either way (disclosed limitation).
    required_mid = _spec_keys(second.input_specifications, "required_quality_keys")
    established_mid = _spec_keys(
        first.output_specifications, "established_quality_keys"
    ) | _established_keys(first)
    unresolved_mid = sorted(required_mid - established_mid)
    if unresolved_mid:
        rejections.append(
            _reject(
                "INTERMEDIATE_QUALITY_UNRESOLVED",
                second.id,
                "Second transformation requires intermediate quality keys not established "
                "by the first transformation: " + ", ".join(unresolved_mid),
            )
        )
    demand_requirements = demand.quality_requirements
    required_final: set[str] = set()
    if isinstance(demand_requirements, dict):
        raw = demand_requirements.get("required_keys")
        if isinstance(raw, list):
            required_final = {k for k in raw if isinstance(k, str) and k}
    established_final = _spec_keys(
        second.output_specifications, "established_quality_keys"
    ) | _established_keys(second)
    unresolved_final = sorted(required_final - established_final)
    if unresolved_final:
        rejections.append(
            _reject(
                "QUALITY_UNRESOLVED",
                demand.id,
                "Demand-required quality keys not established by the final transformation "
                "output: " + ", ".join(unresolved_final),
            )
        )

    for transformation, capability, step in (
        (first, first_capability, "first"),
        (second, second_capability, "second"),
    ):
        label = f"{step} transformation"
        if transformation.status is not TransformationStatus.ACTIVE:
            rejections.append(
                _reject("TRANSFORMATION_UNAVAILABLE", transformation.id, f"{label} is not ACTIVE.")
            )
        if capability.status is not CapabilityStatus.ACTIVE:
            rejections.append(
                _reject("CAPABILITY_INACTIVE", capability.id, f"{label} capability is not ACTIVE.")
            )
        if transformation.id not in capability.transformation_ids:
            rejections.append(
                _reject(
                    "TRANSFORMATION_UNAVAILABLE",
                    transformation.id,
                    f"{label} capability is not registered for this transformation.",
                )
            )
        if capability.id not in transformation.eligible_capability_ids:
            rejections.append(
                _reject(
                    "CAPABILITY_INACTIVE", capability.id, f"{label} capability is not eligible."
                )
            )
        if capability.location_id not in transformation.eligible_location_ids:
            rejections.append(
                _reject(
                    "LOCATION_INFEASIBLE",
                    capability.location_id,
                    f"{label} capability location not eligible.",
                )
            )

    # Multi-site chaining is not modeled: both steps must run at the source location.
    if first_capability.location_id != source.location_id:
        rejections.append(
            _reject(
                "LOCATION_INFEASIBLE",
                source.location_id,
                "First-step capability location does not match source location.",
            )
        )
    if mid is not None and second_capability.location_id != first_capability.location_id:
        rejections.append(
            _reject(
                "LOCATION_INFEASIBLE",
                second_capability.location_id,
                "Second-step capability must share the first-step location; "
                "multi-site legs are not modeled.",
            )
        )

    end1 = start + timedelta(seconds=first.duration_seconds)
    end2 = end1 + timedelta(seconds=second.duration_seconds)
    for capability, leg_start, leg_end, step in (
        (first_capability, start, end1, "first"),
        (second_capability, end1, end2, "second"),
    ):
        if not (
            capability.operating_window_start <= leg_start
            and leg_end <= capability.operating_window_end
        ):
            rejections.append(
                _reject(
                    "TIME_WINDOW_CONFLICT",
                    capability.id,
                    f"{step} step does not fit the capability operating window.",
                )
            )
    if start < demand.timing_start or end2 > demand.timing_end:
        rejections.append(
            _reject(
                "TIME_WINDOW_CONFLICT",
                demand.id,
                "Two-step route does not fit the demand timing window.",
            )
        )

    try:
        unit_registry.validate(available)
        unit_registry.validate(first_capability.capacity)
        unit_registry.validate(second_capability.capacity)
        unit_registry.validate(first.capacity)
        unit_registry.validate(second.capacity)
        available_in_first_cap = unit_registry.convert(available, first_capability.capacity.unit)
        mid_guaranteed = guaranteed_output(available.value, first)
        mid_in_second_cap = unit_registry.convert(
            Quantity(
                # guaranteed intermediate mass in the source unit
                _fraction_to_decimal_safe(mid_guaranteed),
                available.unit,
                available.unit_registry_version,
            ),
            second_capability.capacity.unit,
        )
        demand_min_in_source = unit_registry.convert(demand.quantity_min, available.unit)
    except DomainError as exc:
        rejections.append(_reject("UNIT_INCOMPATIBLE", source.id, str(exc)))
    else:
        if available_in_first_cap.value > first_capability.capacity.value:
            rejections.append(
                _reject(
                    "CAPACITY_INSUFFICIENT",
                    first_capability.id,
                    "Source quantity exceeds first-step capability capacity.",
                )
            )
        if available_in_first_cap.value > first.capacity.value:
            rejections.append(
                _reject(
                    "CAPACITY_INSUFFICIENT",
                    first.id,
                    "Source quantity exceeds first transformation capacity.",
                )
            )
        if (
            first_capability.minimum_batch is not None
            and available_in_first_cap.value < first_capability.minimum_batch.value
        ):
            rejections.append(
                _reject(
                    "CAPACITY_INSUFFICIENT",
                    first_capability.id,
                    "Source quantity is below the first-step minimum batch.",
                )
            )
        if mid_in_second_cap.value > second_capability.capacity.value:
            rejections.append(
                _reject(
                    "CAPACITY_INSUFFICIENT",
                    second_capability.id,
                    "Intermediate quantity exceeds second-step capability capacity.",
                )
            )
        if (
            second_capability.minimum_batch is not None
            and mid_in_second_cap.value < second_capability.minimum_batch.value
        ):
            rejections.append(
                _reject(
                    "CAPACITY_INSUFFICIENT",
                    second_capability.id,
                    "Intermediate quantity is below the second-step minimum batch.",
                )
            )
        if mid_in_second_cap.value > second.capacity.value:
            rejections.append(
                _reject(
                    "CAPACITY_INSUFFICIENT",
                    second.id,
                    "Intermediate quantity exceeds second transformation capacity.",
                )
            )
        final_guaranteed = guaranteed_output(available.value, first, second)
        if final_guaranteed < Fraction(demand_min_in_source.value):
            rejections.append(
                _reject(
                    "INSUFFICIENT_QUANTITY",
                    second.id,
                    "Chained minimum guaranteed output is below the demand minimum.",
                )
            )

    status = RouteStatus.INFEASIBLE if rejections else RouteStatus.FEASIBLE
    mid_type = mid if mid is not None else "?"
    return RouteCandidate(
        id=f"route_{source.id}_{first.id}_{second.id}_{demand.id}",
        organization_id=org,
        source_resource_state_id=source.id,
        target_demand_id=demand.id,
        legs=(
            RouteLeg("TRANSFORMATION", first.id, source.state_type, mid_type),
            RouteLeg("TRANSFORMATION", second.id, mid_type, demand.required_state),
        ),
        status=status,
        rejections=tuple(rejections),
        source_version=source.version,
        target_version=demand.version,
        evaluated_at=start,
        provenance={
            "source": "CRR_DETERMINISTIC_ROUTER",
            "route_depth": 2,
            "cycle_policy": CYCLE_POLICY,
            "first_transformation_version": first.version,
            "second_transformation_version": second.version,
            "first_capability_version": first_capability.version,
            "second_capability_version": second_capability.version,
            "limitation": "single-site chaining only; intermediate transport legs are not modeled",
        },
    )


def _fraction_to_decimal_safe(value: Fraction) -> Decimal:
    from crr.domain.quantity import _fraction_to_decimal

    return _fraction_to_decimal(value)


@dataclass(frozen=True, slots=True)
class RouteStepEconomics:
    """Per-step exact economics inputs for a multi-step route."""

    required_input: Fraction  # in source unit
    step_inputs: tuple[
        Fraction, ...
    ]  # input to each step, in source unit (same-unit chain assumption)
