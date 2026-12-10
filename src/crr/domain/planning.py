"""MD011 bounded read-only planning optimizer (MD011-D), audited under MD012 CP02-04.

Derived planning artifacts only: nothing here mutates canonical state, reserves
resources, commits capacity or authorizes anything.

Declared model (bounded, disclosed):
- decision variables: planned output quantity per candidate route (continuous,
  nonnegative, bounded by the route's declared max output and by an optional
  per-group — typically per-demand — bound);
- objective: maximize total contribution or minimize total delivered cost,
  linear in planned output;
- ONE shared capacity constraint (declared capability, capacity units consumed
  per planned output unit via a per-route coefficient) and optionally the source
  availability constraint (input units per planned output unit);
- optionally a minimum total output requirement (needed for a non-degenerate
  minimization).

Honesty rules (MD012 CP04):
- With a single binding shared constraint, no group bound and no source binding,
  sorting by exact objective-per-capacity-ratio and allocating greedily is
  provably optimal (fractional knapsack) -> OPTIMAL_WITHIN_DECLARED_MODEL.
- Negative-value routes under MAXIMIZE_CONTRIBUTION are allocated zero (CP03-E
  defect correction); minimization without a fulfillment requirement is
  UNSUPPORTED_MODEL; more than one shared constraint is UNSUPPORTED_MODEL;
  fixed costs / indivisible batches / minimum batches are UNSUPPORTED_MODEL
  (outside the linear model); when the source constraint or a group bound also
  binds, the plan is FEASIBLE_PLAN_NOT_PROVEN (or BEST_OBSERVED_PLAN for
  minimization). No solver dependency is introduced; arithmetic is exact Fraction.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction

from crr.domain.errors import DomainError
from crr.domain.quantity import UnitRegistry


class OptimizationStatus(StrEnum):
    OPTIMAL_WITHIN_DECLARED_MODEL = "OPTIMAL_WITHIN_DECLARED_MODEL"
    FEASIBLE_PLAN_NOT_PROVEN = "FEASIBLE_PLAN_NOT_PROVEN"
    BEST_OBSERVED_PLAN = "BEST_OBSERVED_PLAN"
    INFEASIBLE_WITHIN_DECLARED_MODEL = "INFEASIBLE_WITHIN_DECLARED_MODEL"
    TRUNCATED_CANDIDATES = "TRUNCATED_CANDIDATES"
    UNSUPPORTED_MODEL = "UNSUPPORTED_MODEL"
    EMPTY = "EMPTY"


class Objective(StrEnum):
    MAXIMIZE_CONTRIBUTION = "MAXIMIZE_CONTRIBUTION"
    MINIMIZE_DELIVERED_COST = "MINIMIZE_DELIVERED_COST"


@dataclass(frozen=True, slots=True)
class PlanRouteInput:
    """One candidate route in the planning model."""

    candidate_id: str
    # objective value per planned output unit (exact)
    value_per_output: Fraction
    # input units consumed per planned output unit (exact, 1 / chained target yield)
    input_per_output: Fraction
    # shared-capacity units consumed per planned output unit (declared basis)
    capacity_per_output: Fraction
    # maximum plannable output (demand max, converted)
    max_output: Fraction
    # optional group (e.g. demand) this route serves; group bounds cap the sum
    group_id: str | None = None
    # features outside the linear model (fixed costs, indivisible lots, batches)
    unsupported_features: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PlannedRoute:
    candidate_id: str
    planned_output: Fraction
    required_input: Fraction
    capacity_used: Fraction
    value: Fraction


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    status: OptimizationStatus
    objective: Objective
    planned: tuple[PlannedRoute, ...]
    total_value: Fraction
    source_used: Fraction
    capacity_used: Fraction
    unused_source: Fraction | None
    source_binding: bool
    capacity_binding: bool
    candidate_count: int
    truncated: bool
    provenance: dict[str, str]


MAX_OPTIMIZATION_CANDIDATES = 24  # server-side bound, disclosed

_MODEL_LIMITATIONS = (
    "linear per-unit economics only; fixed charges, indivisible lots and minimum "
    "batches are outside this model and classify the request UNSUPPORTED_MODEL; "
    "only ONE shared constraint is supported; when the source constraint or a "
    "group bound also binds, the plan is feasible but not proven optimal; derived "
    "planning output only — reserves nothing, commits nothing, authorizes nothing"
)


def _result(
    *,
    status: OptimizationStatus,
    objective: Objective,
    planned: tuple[PlannedRoute, ...],
    total_value: Fraction,
    source_used: Fraction,
    capacity_used: Fraction,
    source_available: Fraction | None,
    source_binding: bool,
    capacity_binding: bool,
    candidate_count: int,
    truncated: bool,
    model: str,
) -> OptimizationResult:
    return OptimizationResult(
        status=status,
        objective=objective,
        planned=planned,
        total_value=total_value,
        source_used=source_used,
        capacity_used=capacity_used,
        unused_source=((source_available - source_used) if source_available is not None else None),
        source_binding=source_binding,
        capacity_binding=capacity_binding,
        candidate_count=candidate_count,
        truncated=truncated,
        provenance={"model": model, "limitations": _MODEL_LIMITATIONS},
    )


def optimize(
    *,
    routes: list[PlanRouteInput],
    objective: Objective,
    shared_capacity: Fraction | None = None,
    source_available: Fraction | None = None,
    unit_registry: UnitRegistry | None = None,
    candidate_truncated: bool = False,
    group_bounds: dict[str, Fraction] | None = None,
    min_output_required: Fraction | None = None,
    extra_shared_constraint_count: int = 0,
) -> OptimizationResult:
    """Exact bounded planning; claims optimality only where provable (see module docstring).

    Post-validation is exact: every returned plan satisfies nonnegativity, route
    maxima, group bounds, the shared capacity and (if declared) source availability.
    """
    if len(routes) > MAX_OPTIMIZATION_CANDIDATES:
        raise DomainError(
            f"Optimization candidate count exceeds the server bound {MAX_OPTIMIZATION_CANDIDATES}."
        )
    model = (
        "bounded linear planning; exact Fraction arithmetic; greedy exact under a "
        "single binding shared constraint with no competing group/source binding"
    )

    # CP03-B/H: constraints or features the declared model cannot represent.
    if extra_shared_constraint_count > 0:
        return _result(
            status=OptimizationStatus.UNSUPPORTED_MODEL,
            objective=objective,
            planned=(),
            total_value=Fraction(0),
            source_used=Fraction(0),
            capacity_used=Fraction(0),
            source_available=source_available,
            source_binding=False,
            capacity_binding=False,
            candidate_count=len(routes),
            truncated=candidate_truncated,
            model=model + "; REJECTED: more than one shared constraint requested",
        )
    unsupported = sorted({f for r in routes for f in r.unsupported_features})
    if unsupported:
        return _result(
            status=OptimizationStatus.UNSUPPORTED_MODEL,
            objective=objective,
            planned=(),
            total_value=Fraction(0),
            source_used=Fraction(0),
            capacity_used=Fraction(0),
            source_available=source_available,
            source_binding=False,
            capacity_binding=False,
            candidate_count=len(routes),
            truncated=candidate_truncated,
            model=model + "; REJECTED unsupported features: " + ", ".join(unsupported),
        )
    if objective is Objective.MINIMIZE_DELIVERED_COST and min_output_required is None:
        return _result(
            status=OptimizationStatus.UNSUPPORTED_MODEL,
            objective=objective,
            planned=(),
            total_value=Fraction(0),
            source_used=Fraction(0),
            capacity_used=Fraction(0),
            source_available=source_available,
            source_binding=False,
            capacity_binding=False,
            candidate_count=len(routes),
            truncated=candidate_truncated,
            model=model + "; REJECTED: minimization without a declared minimum fulfillment "
            "requirement is degenerate (empty plan)",
        )
    if not routes:
        return _result(
            status=OptimizationStatus.EMPTY,
            objective=objective,
            planned=(),
            total_value=Fraction(0),
            source_used=Fraction(0),
            capacity_used=Fraction(0),
            source_available=source_available,
            source_binding=False,
            capacity_binding=False,
            candidate_count=0,
            truncated=candidate_truncated,
            model=model + "; no candidates; nothing planned; derived output only",
        )

    sign = Fraction(1) if objective is Objective.MAXIMIZE_CONTRIBUTION else Fraction(-1)

    if objective is Objective.MAXIMIZE_CONTRIBUTION:
        # CP03-E correction: negative or zero contribution routes must not consume
        # capacity under maximization.
        eligible = [r for r in routes if r.value_per_output > 0]
        excluded_negative = sorted(r.candidate_id for r in routes if r.value_per_output <= 0)
    else:
        # Minimization: meet the declared minimum output with the cheapest routes
        # first; routes with non-positive cost are always worth maxing. Reported as
        # best-observed, never as proven optimal (knapsack with a lower bound).
        eligible = list(routes)
        excluded_negative = []

    if shared_capacity is not None:

        def ratio(r: PlanRouteInput) -> Fraction:
            if r.capacity_per_output > 0:
                return (sign * r.value_per_output) / r.capacity_per_output
            return Fraction(10**18) * sign  # unconstrained by capacity: handle first

        ordered = sorted(eligible, key=lambda r: (-ratio(r), r.candidate_id))
    else:

        def ratio(r: PlanRouteInput) -> Fraction:
            if r.input_per_output > 0:
                return (sign * r.value_per_output) / r.input_per_output
            return Fraction(10**18) * sign

        ordered = sorted(eligible, key=lambda r: (-ratio(r), r.candidate_id))

    remaining_capacity = Fraction(shared_capacity) if shared_capacity is not None else None
    remaining_source = Fraction(source_available) if source_available is not None else None
    planned: list[PlannedRoute] = []
    total = Fraction(0)
    source_binding = False
    group_used: dict[str, Fraction] = {}
    group_limited = False  # a route actually wanted more than its group bound allowed

    for route in ordered:
        limit = route.max_output
        if route.group_id is not None and group_bounds is not None:
            group_cap = group_bounds.get(route.group_id)
            if group_cap is not None:
                remaining_group = group_cap - group_used.get(route.group_id, Fraction(0))
                if max(remaining_group, Fraction(0)) < limit:
                    group_limited = True
                limit = min(limit, max(remaining_group, Fraction(0)))
        if remaining_capacity is not None and route.capacity_per_output > 0:
            limit = min(limit, max(remaining_capacity / route.capacity_per_output, Fraction(0)))
        if remaining_source is not None and route.input_per_output > 0:
            src_limit = remaining_source / route.input_per_output
            if src_limit < limit:
                limit = src_limit
                source_binding = True
        if objective is Objective.MINIMIZE_DELIVERED_COST and min_output_required is not None:
            # stop once the fulfillment requirement is met and remaining routes
            # only add cost
            if sum((p.planned_output for p in planned), Fraction(0)) >= min_output_required:
                if route.value_per_output > 0:
                    continue
        if limit <= 0:
            continue
        planned.append(
            PlannedRoute(
                candidate_id=route.candidate_id,
                planned_output=limit,
                required_input=limit * route.input_per_output,
                capacity_used=limit * route.capacity_per_output,
                value=sign * route.value_per_output * limit,
            )
        )
        total += sign * route.value_per_output * limit
        if route.group_id is not None:
            group_used[route.group_id] = group_used.get(route.group_id, Fraction(0)) + limit
        if remaining_capacity is not None:
            remaining_capacity -= limit * route.capacity_per_output
        if remaining_source is not None:
            remaining_source -= limit * route.input_per_output

    # CP03-F: per-group (per-demand) bounds enforced during allocation above.
    group_binding = group_limited

    capacity_used = sum((p.capacity_used for p in planned), Fraction(0))
    source_used = sum((p.required_input for p in planned), Fraction(0))
    capacity_binding = (
        remaining_capacity is not None and remaining_capacity == 0 and shared_capacity is not None
    )

    by_id = {r.candidate_id: r for r in routes}
    all_maxed = len(planned) == len(eligible) and all(
        p.planned_output == by_id[p.candidate_id].max_output for p in planned
    )
    if not planned:
        status = OptimizationStatus.INFEASIBLE_WITHIN_DECLARED_MODEL
    elif candidate_truncated:
        status = OptimizationStatus.TRUNCATED_CANDIDATES
    elif objective is Objective.MINIMIZE_DELIVERED_COST:
        status = OptimizationStatus.BEST_OBSERVED_PLAN
    elif not source_binding and not group_binding and (capacity_binding or all_maxed):
        # capacity binding => fractional-knapsack optimal; all positive routes at
        # their maxima with nothing else binding => trivially optimal
        status = OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
    else:
        status = OptimizationStatus.FEASIBLE_PLAN_NOT_PROVEN

    # exact post-validation
    assert all(p.planned_output >= 0 for p in planned)
    for p in planned:
        assert p.planned_output <= by_id[p.candidate_id].max_output
    if shared_capacity is not None:
        assert capacity_used <= shared_capacity, "post-validation failed: capacity"
    if source_available is not None:
        assert source_used <= source_available, "post-validation failed: source"
    if group_bounds is not None:
        sums: dict[str, Fraction] = {}
        for p in planned:
            gid = by_id[p.candidate_id].group_id
            if gid is not None:
                sums[gid] = sums.get(gid, Fraction(0)) + p.planned_output
        for gid, s in sums.items():
            assert s <= group_bounds[gid], "post-validation failed: group bound"

    provenance_model = model
    if excluded_negative:
        provenance_model += (
            "; zero/negative-value routes excluded under maximization: "
            + ", ".join(excluded_negative)
        )
    if group_binding:
        provenance_model += "; group bound binding -> optimality not claimed"

    result = _result(
        status=status,
        objective=objective,
        planned=tuple(planned),
        total_value=total,
        source_used=source_used,
        capacity_used=capacity_used,
        source_available=source_available,
        source_binding=source_binding,
        capacity_binding=capacity_binding,
        candidate_count=len(routes),
        truncated=candidate_truncated,
        model=provenance_model,
    )
    return result
