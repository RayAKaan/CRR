"""MD011 bounded read-only planning optimizer (MD011-D).

Derived planning artifacts only: nothing here mutates canonical state, reserves
resources, commits capacity or authorizes anything.

Declared model (bounded, disclosed):
- decision variables: planned output quantity per candidate route (continuous,
  nonnegative, bounded by the route's declared max output);
- objective: maximize total contribution (or minimize total delivered cost),
  linear in planned output;
- ONE shared capacity constraint (declared capability, capacity units consumed
  per planned output unit via a per-route coefficient) and optionally the source
  availability constraint (input units per planned output unit).

With a single binding shared constraint, sorting by exact objective-per-constraint-
ratio and allocating greedily is provably optimal (fractional knapsack) — the
implementation uses exact Fraction arithmetic and post-validates every plan.
When the source constraint also binds, the plan is feasible but NOT proven optimal
and is reported as such. No solver dependency is introduced.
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
    INFEASIBLE = "INFEASIBLE"
    TRUNCATED_CANDIDATES = "TRUNCATED_CANDIDATES"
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


def optimize(
    *,
    routes: list[PlanRouteInput],
    objective: Objective,
    shared_capacity: Fraction | None = None,
    source_available: Fraction | None = None,
    unit_registry: UnitRegistry | None = None,
    candidate_truncated: bool = False,
) -> OptimizationResult:
    """Exact greedy under one shared capacity constraint; source constraint optional.

    Post-validation is exact: every returned plan satisfies nonnegativity, route
    maxima, the shared capacity and (if declared) source availability. If the
    source constraint binds before capacity, optimality is not claimed.
    """
    if len(routes) > MAX_OPTIMIZATION_CANDIDATES:
        raise DomainError(
            f"Optimization candidate count exceeds the server bound {MAX_OPTIMIZATION_CANDIDATES}."
        )
    if not routes:
        return OptimizationResult(
            status=OptimizationStatus.EMPTY,
            objective=objective,
            planned=(),
            total_value=Fraction(0),
            source_used=Fraction(0),
            capacity_used=Fraction(0),
            unused_source=source_available,
            source_binding=False,
            capacity_binding=False,
            candidate_count=0,
            truncated=candidate_truncated,
            provenance={
                "model": "bounded linear planning, exact Fraction arithmetic",
                "limitations": "no candidates; nothing planned; derived output only",
            },
        )

    sign = Fraction(1) if objective is Objective.MAXIMIZE_CONTRIBUTION else Fraction(-1)
    # ratio = objective value per unit of the binding shared constraint
    if shared_capacity is not None:
        ordered = sorted(
            routes,
            key=lambda r: (
                -(sign * r.value_per_output) / r.capacity_per_output
                if r.capacity_per_output > 0
                else None,
                r.candidate_id,
            ),
        )
        # routes with zero capacity consumption are unbounded by capacity: handle after
        zero_cap = [r for r in ordered if r.capacity_per_output == 0]
        ordered = [r for r in ordered if r.capacity_per_output > 0]
    else:
        zero_cap = []
        ordered = sorted(
            routes,
            key=lambda r: (
                -(sign * r.value_per_output) / r.input_per_output
                if r.input_per_output > 0
                else None,
                r.candidate_id,
            ),
        )
        ordered = [r for r in ordered if r.input_per_output > 0] + [
            r for r in ordered if r.input_per_output == 0
        ]

    remaining_capacity = Fraction(shared_capacity) if shared_capacity is not None else None
    remaining_source = Fraction(source_available) if source_available is not None else None
    planned: list[PlannedRoute] = []
    total = Fraction(0)
    source_binding = False

    def allocate(route: PlanRouteInput) -> None:
        nonlocal remaining_capacity, remaining_source, total, source_binding
        cap = remaining_capacity if remaining_capacity is not None else None
        limit = route.max_output
        if cap is not None:
            if route.capacity_per_output > 0:
                limit = min(limit, cap / route.capacity_per_output)
        if remaining_source is not None and route.input_per_output > 0:
            src_limit = remaining_source / route.input_per_output
            if src_limit < limit:
                limit = src_limit
                source_binding = True
        if limit <= 0:
            return
        out = limit
        planned.append(
            PlannedRoute(
                candidate_id=route.candidate_id,
                planned_output=out,
                required_input=out * route.input_per_output,
                capacity_used=out * route.capacity_per_output,
                value=sign * route.value_per_output * out,
            )
        )
        total += sign * route.value_per_output * out
        if remaining_capacity is not None:
            remaining_capacity -= out * route.capacity_per_output
        if remaining_source is not None:
            remaining_source -= out * route.input_per_output

    for route in ordered + zero_cap:
        allocate(route)

    capacity_used = sum((p.capacity_used for p in planned), Fraction(0))
    source_used = sum((p.required_input for p in planned), Fraction(0))
    capacity_binding = (
        remaining_capacity is not None and remaining_capacity == 0 and shared_capacity is not None
    )
    if shared_capacity is None:
        status = (
            OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
            if not source_binding
            else OptimizationStatus.FEASIBLE_PLAN_NOT_PROVEN
        )
    else:
        status = (
            OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
            if capacity_binding and not source_binding
            else (
                OptimizationStatus.FEASIBLE_PLAN_NOT_PROVEN
                if planned
                else OptimizationStatus.INFEASIBLE
            )
        )
    if not planned:
        status = OptimizationStatus.INFEASIBLE
    if candidate_truncated:
        status = (
            OptimizationStatus.TRUNCATED_CANDIDATES
            if status is OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
            else status
        )

    # exact post-validation
    assert all(p.planned_output >= 0 for p in planned)
    if shared_capacity is not None:
        assert capacity_used <= shared_capacity, "post-validation failed: capacity"
    if source_available is not None:
        assert source_used <= source_available, "post-validation failed: source"
    planned_ids = {q.candidate_id for q in planned}
    for p, r in zip(planned, [r for r in routes if r.candidate_id in planned_ids], strict=True):
        assert p.planned_output <= r.max_output

    return OptimizationResult(
        status=status,
        objective=objective,
        planned=tuple(planned),
        total_value=total,
        source_used=source_used,
        capacity_used=capacity_used,
        unused_source=(source_available - source_used) if source_available is not None else None,
        source_binding=source_binding,
        capacity_binding=capacity_binding,
        candidate_count=len(routes),
        truncated=candidate_truncated,
        provenance={
            "model": (
                "bounded linear planning; exact Fraction arithmetic; greedy exact "
                "under a single binding shared constraint"
            ),
            "constraints": "shared capability capacity (optional) + source availability (optional)",
            "limitations": (
                "linear economics only; fixed charges, batches and indivisible lots are "
                "outside this model; when the source constraint also binds the plan is "
                "feasible but not proven optimal; derived planning output only — "
                "reserves nothing, commits nothing, authorizes nothing"
            ),
        },
    )
