"""MD018 G07 — Advanced Core and Industrial Economic Computation.

Exact Decimal/Fraction arithmetic only (binary floats are rejected). Every
computed result carries explicit invariants and optimality boundaries:

- cost-per-conforming-output economics for a transformation stage;
- qualification / quality / rejection / conversion / transition-cost models;
- participant-specific industrial economics (buyer vs supplier perspective);
- uncertainty-aware scenario analysis (declared intervals, never invented
  probabilities) and robust (min-max regret) optimization over scenarios;
- competing opportunity portfolios with exact 0/1 selection under capacity;
- shared-capacity allocation with conservation invariants;
- bounded infrastructure capability-gap economics;
- supported multi-stage transformation computation with conservation of mass
  across stages (loss/residual accounting) — a transformation definition never
  proves execution happened;
- reference oracles: brute-force checks for every optimizer.

Transformed accounting / reservations / execution contracts remain
BLOCKED_DECISION (B1–B6) — this module computes economics only and never
creates or mutates contracts, reservations, or executions.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from typing import Any

from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity, exact_decimal


class IndustrialEconomicsError(DomainError):
    """Invalid industrial-economics input or invariant violation."""


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _money(value: Any, name: str) -> Decimal:
    d = exact_decimal(value) if not isinstance(value, Decimal) else value
    if d < 0:
        raise IndustrialEconomicsError(f"{name} must be non-negative (got {d}).")
    return d


def _fraction(value: Any, name: str) -> Fraction:
    """Exact rate in [0, 1]; strings like '0.92' or '23/25' accepted; no floats."""
    if isinstance(value, bool) or isinstance(value, float):
        raise IndustrialEconomicsError(f"{name} must be an exact decimal/fraction string.")
    try:
        f = Fraction(str(value))
    except (ValueError, ZeroDivisionError) as exc:
        raise IndustrialEconomicsError(f"{name} is not an exact rate: {value!r}.") from exc
    if f < 0 or f > 1:
        raise IndustrialEconomicsError(f"{name} must lie in [0, 1] (got {f}).")
    return f


def _quantity(value: Any, name: str) -> Decimal:
    if isinstance(value, Quantity):
        return value.value
    return _money(value, name)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise IndustrialEconomicsError(message)


# ---------------------------------------------------------------------------
# 1. cost per conforming output
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class StageEconomics:
    """Economics of one transformation stage for a given input quantity."""

    input_amount: Decimal
    conforming_output: Decimal
    rejected_output: Decimal
    residual_output: Decimal
    total_stage_cost: Decimal
    cost_per_conforming_unit: Decimal | None
    effective_yield: Fraction


def cost_per_conforming_output(
    *,
    input_amount: Any,
    yield_rate: Any,
    rejection_rate: Any = "0",
    stage_cost: Any,
    residual_rate: Any = "0",
) -> StageEconomics:
    """Cost per CONFORMING output unit, exact.

    conforming = input * yield_rate * (1 - rejection_rate)
    residual   = input * residual_rate   (loss/residual semantics)
    Conservation: conforming + rejected + residual <= input (mass is never
    created); any gap is unaccounted input and is reported, not hidden.
    cost_per_conforming = stage_cost / conforming  (None when conforming == 0,
    i.e. the stage produces nothing conforming — reported as infinite, not 0).
    """
    inp = _quantity(input_amount, "input_amount")
    if inp <= 0:
        raise IndustrialEconomicsError("input_amount must be positive.")
    y = _fraction(yield_rate, "yield_rate")
    rej = _fraction(rejection_rate, "rejection_rate")
    res = _fraction(residual_rate, "residual_rate")
    cost = _money(stage_cost, "stage_cost")
    _require(
        rej + res <= 1,
        "rejection_rate + residual_rate must not exceed 1 (mass conservation).",
    )
    conforming = inp * Decimal(y.numerator) / Decimal(y.denominator)
    conforming = conforming * (1 - Decimal(rej.numerator) / Decimal(rej.denominator))
    rejected = (
        inp
        * Decimal(rej.numerator)
        / Decimal(rej.denominator)
        * (Decimal(y.numerator) / Decimal(y.denominator))
    )
    residual = inp * Decimal(res.numerator) / Decimal(res.denominator)
    accounted = conforming + rejected + residual
    _require(
        accounted <= inp,
        f"mass conservation violated: accounted {accounted} > input {inp}.",
    )
    cpc = (cost / conforming) if conforming > 0 else None
    return StageEconomics(
        input_amount=inp,
        conforming_output=conforming,
        rejected_output=rejected,
        residual_output=residual,
        total_stage_cost=cost,
        cost_per_conforming_unit=cpc,
        effective_yield=y * (1 - rej),
    )


# ---------------------------------------------------------------------------
# 2. qualification / quality / rejection / conversion / transition costs
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class QualityEconomics:
    """Expected per-unit economics under declared quality/qualification rates."""

    qualification_rate: Fraction
    quality_pass_rate: Fraction
    rejection_rate: Fraction
    conversion_rate: Fraction
    expected_conforming_per_input: Fraction
    expected_cost_per_conforming: Decimal | None
    qualification_cost: Decimal
    rejection_cost_per_unit: Decimal
    transition_cost: Decimal


def quality_and_transition_economics(
    *,
    input_amount: Any,
    stage_cost: Any,
    qualification_rate: Any,
    quality_pass_rate: Any,
    rejection_rate: Any = "0",
    conversion_rate: Any = "1",
    qualification_cost: Any = "0",
    rejection_cost_per_unit: Any = "0",
    transition_cost: Any = "0",
) -> QualityEconomics:
    """Combine declared rates multiplicatively (exact) into expected conforming
    output and expected cost per conforming unit, including qualification,
    rejection and transition costs. Rates are declared inputs — never invented.
    """
    inp = _quantity(input_amount, "input_amount")
    if inp <= 0:
        raise IndustrialEconomicsError("input_amount must be positive.")
    q = _fraction(qualification_rate, "qualification_rate")
    qp = _fraction(quality_pass_rate, "quality_pass_rate")
    rej = _fraction(rejection_rate, "rejection_rate")
    conv = _fraction(conversion_rate, "conversion_rate")
    cost = _money(stage_cost, "stage_cost")
    qcost = _money(qualification_cost, "qualification_cost")
    rcost = _money(rejection_cost_per_unit, "rejection_cost_per_unit")
    tcost = _money(transition_cost, "transition_cost")

    expected_conforming = q * qp * (1 - rej) * conv
    expected_rejected = q * qp * rej + (1 - q * qp)  # failed qualification or quality
    expected_rejected = min(expected_rejected, Fraction(1))
    conforming_qty = (
        inp * Decimal(expected_conforming.numerator) / Decimal(expected_conforming.denominator)
    )
    rejected_qty = (
        inp * Decimal(expected_rejected.numerator) / Decimal(expected_rejected.denominator)
    )
    total_cost = cost + qcost + rcost * rejected_qty + tcost
    cpc = (total_cost / conforming_qty) if conforming_qty > 0 else None
    return QualityEconomics(
        qualification_rate=q,
        quality_pass_rate=qp,
        rejection_rate=rej,
        conversion_rate=conv,
        expected_conforming_per_input=expected_conforming,
        expected_cost_per_conforming=cpc,
        qualification_cost=qcost,
        rejection_cost_per_unit=rcost,
        transition_cost=tcost,
    )


# ---------------------------------------------------------------------------
# 3. participant-specific industrial economics
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ParticipantEconomics:
    perspective: str
    revenue: Decimal
    cost: Decimal
    margin: Decimal
    margin_ratio: Fraction | None
    cost_per_conforming_unit: Decimal | None


def participant_economics(
    *,
    perspective: str,
    conforming_output: Any,
    price_per_unit: Any,
    unit_cost: Any,
    fixed_cost: Any = "0",
) -> ParticipantEconomics:
    """Buyer vs supplier perspective on the same conforming output.

    perspective='SUPPLIER': revenue = price*output, cost = unit_cost*output + fixed,
    margin = revenue - cost. perspective='BUYER': cost = price*output (+fixed),
    revenue = avoided_cost (declared) — here revenue is the declared value of the
    conforming output to the buyer; margin = value - price paid - fixed costs.
    """
    p = str(perspective).upper()
    if p not in ("BUYER", "SUPPLIER"):
        raise IndustrialEconomicsError("perspective must be BUYER or SUPPLIER.")
    out = _quantity(conforming_output, "conforming_output")
    if out < 0:
        raise IndustrialEconomicsError("conforming_output must be non-negative.")
    price = _money(price_per_unit, "price_per_unit")
    ucost = _money(unit_cost, "unit_cost")
    fixed = _money(fixed_cost, "fixed_cost")
    gross = price * out
    if p == "SUPPLIER":
        revenue, cost = gross, ucost * out + fixed
    else:
        # buyer: unit_cost is the avoided cost per unit (declared value)
        revenue, cost = ucost * out, gross + fixed
    margin = revenue - cost
    ratio = (Fraction(margin) / Fraction(revenue)) if revenue != 0 else None
    cpc = (cost / out) if out > 0 else None
    return ParticipantEconomics(
        perspective=p,
        revenue=revenue,
        cost=cost,
        margin=margin,
        margin_ratio=ratio,
        cost_per_conforming_unit=cpc,
    )


# ---------------------------------------------------------------------------
# 4. uncertainty-aware scenarios + robust (min-max regret) optimization
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Scenario:
    name: str
    # declared parameter overrides, exact values; NO probabilities are required
    # or invented — robust optimization is probability-free.
    params: dict[str, Any] = field(default_factory=dict)


def scenario_analysis(
    *,
    base_params: dict[str, Any],
    scenarios: Sequence[Scenario],
    evaluate: Any,
) -> dict[str, Any]:
    """Evaluate a declared base case plus named uncertainty scenarios.

    Returns per-scenario results, the spread (max-min), and the worst case.
    Probabilities are never invented; scenario likelihoods stay UNKNOWN unless
    the caller declares them (and then they must sum to exactly 1 — see
    genesis_voi.checked_distribution). Bounds are reported as bounds, not EVSI.
    """
    _require(bool(scenarios), "at least one scenario is required.")
    results: dict[str, Any] = {"base": evaluate(dict(base_params))}
    for sc in scenarios:
        merged = dict(base_params)
        merged.update(sc.params)
        results[sc.name] = evaluate(merged)
    values = [r for r in results.values() if isinstance(r, Decimal)]
    return {
        "results": results,
        "best_case": max(values) if values else None,
        "worst_case": min(values) if values else None,
        "spread": (max(values) - min(values)) if values else None,
        "note": "scenario bounds are conservative ranges, NOT EVSI; no probabilities invented",
    }


def robust_optimize(
    *,
    choices: Sequence[str],
    scenarios: Sequence[Scenario],
    payoff: Any,
) -> dict[str, Any]:
    """Min-max-regret selection, exact and probability-free.

    payoff(choice, scenario_params) -> Decimal. For each choice compute the
    regret per scenario (best payoff in that scenario minus the choice's payoff);
    choose the choice minimizing the maximum regret. Ties broken by declared
    choice order. Optimality boundary: optimal only against the DECLARED
    scenario set — explicitly not a guarantee outside it.
    """
    _require(bool(choices) and bool(scenarios), "choices and scenarios are required.")
    payoffs: dict[str, dict[str, Decimal]] = {}
    for choice in choices:
        payoffs[choice] = {}
        for sc in scenarios:
            v = payoff(choice, sc.params)
            if not isinstance(v, Decimal):
                v = exact_decimal(v)
            payoffs[choice][sc.name] = v
    best_per_scenario = {sc.name: max(payoffs[c][sc.name] for c in choices) for sc in scenarios}
    regrets = {
        c: {sc.name: best_per_scenario[sc.name] - payoffs[c][sc.name] for sc in scenarios}
        for c in choices
    }
    max_regret = {c: max(r.values()) for c, r in regrets.items()}
    best = min(choices, key=lambda c: (max_regret[c], choices.index(c)))
    return {
        "chosen": best,
        "max_regret": str(max_regret[best]),
        "payoffs": {c: {k: str(v) for k, v in d.items()} for c, d in payoffs.items()},
        "regrets": {c: {k: str(v) for k, v in d.items()} for c, d in regrets.items()},
        "optimality_boundary": "min-max-regret optimal only over the DECLARED scenario set",
    }


# ---------------------------------------------------------------------------
# 5. competing opportunity portfolios (exact 0/1 selection under capacity)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class OpportunityItem:
    id: str
    value: Decimal
    capacity_required: Decimal
    min_allocation: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        # Accept exact decimal strings; reject floats/bools (no binary drift).
        object.__setattr__(self, "value", exact_decimal(self.value))
        object.__setattr__(self, "capacity_required", exact_decimal(self.capacity_required))
        object.__setattr__(self, "min_allocation", exact_decimal(self.min_allocation))


def select_opportunity_portfolio(
    *,
    items: Sequence[OpportunityItem],
    capacity: Any,
    max_items: int | None = None,
) -> dict[str, Any]:
    """Exact 0/1 knapsack by brute force (reference-oracle grade).

    Selects a subset with total capacity <= capacity maximizing total value;
    items are all-or-nothing (min_allocation must be 0 for a pure 0/1 problem,
    otherwise the item is fractional and rejected here). Optional max_items cap.
    Optimality boundary: exact optimum for the declared items/capacity; the
    search space is 2^n, so n is capped (default 24) to keep the oracle honest.
    Values are incremental. Keeping the current arrangement uses no additional
    capacity and wins ties at zero.
    """
    cap = _money(capacity, "capacity")
    _require(len(items) <= 24, "portfolio oracle supports at most 24 items (2^24 subsets).")
    ids = [it.id for it in items]
    _require(
        all(isinstance(i, str) and i.strip() for i in ids) and len(set(ids)) == len(ids),
        "Opportunity IDs must be non-empty and unique.",
    )
    _require(
        max_items is None or (type(max_items) is int and max_items >= 0),
        "max_items must be a non-negative integer.",
    )
    for it in items:
        _require(it.capacity_required > 0, f"item {it.id} capacity_required must be positive.")
        _require(
            it.min_allocation == 0,
            f"item {it.id} uses fractional allocation; the 0/1 oracle rejects it.",
        )
    best_subset: tuple[str, ...] = ()
    best_value = Decimal("0")
    n = len(items)
    for mask in range(1, 1 << n):
        if max_items is not None and bin(mask).count("1") > max_items:
            continue
        subset = tuple(ids[i] for i in range(n) if mask & (1 << i))
        used = sum_exact(items[i].capacity_required for i in range(n) if mask & (1 << i))
        if used > cap:
            continue
        value = sum_exact(items[i].value for i in range(n) if mask & (1 << i))
        if value > best_value:
            best_value, best_subset = value, subset
    return {
        "selected": list(best_subset),
        "total_value": str(best_value),
        "capacity_used": str(
            sum_exact(it.capacity_required for it in items if it.id in best_subset)
        ),
        "capacity": str(cap),
        "oracle": "exhaustive 2^n enumeration (exact optimum for declared inputs)",
    }


def sum_exact(values: Sequence[Decimal]) -> Decimal:
    from crr.domain.quantity import sum_exact_decimals

    return sum_exact_decimals(values)


# ---------------------------------------------------------------------------
# 6. shared capacity allocation with conservation invariants
# ---------------------------------------------------------------------------


def allocate_shared_capacity(
    *,
    capacity: Any,
    demands: Sequence[dict[str, Any]],
    priority: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Allocate a shared capacity across competing demands.

    Demands: {'id', 'required'}. Allocation is greedy by declared priority order
    (or demand order). Conservation invariant: total allocated <= capacity and
    allocated never exceeds any demand. Unallocated remainder is reported.
    """
    cap = _money(capacity, "capacity")
    order = list(priority) if priority else [d["id"] for d in demands]
    by_id = {d["id"]: _money(d["required"], f"demand.{d['id']}.required") for d in demands}
    _require(
        all(i in by_id for i in order),
        "priority list must reference declared demand ids only.",
    )
    remaining = cap
    allocation: dict[str, Decimal] = {}
    for did in order:
        give = min(by_id[did], remaining)
        allocation[did] = give
        remaining -= give
    _require(
        sum_exact(allocation.values()) <= cap,
        "conservation invariant violated: allocated exceeds capacity.",
    )
    return {
        "allocation": {k: str(v) for k, v in allocation.items()},
        "total_allocated": str(sum_exact(allocation.values())),
        "unallocated": str(cap - sum_exact(allocation.values())),
        "capacity": str(cap),
        "invariant": "sum(allocated) <= capacity; allocated[d] <= demand[d]; remainder explicit",
    }


# ---------------------------------------------------------------------------
# 7. bounded infrastructure capability-gap economics
# ---------------------------------------------------------------------------


def capability_gap_economics(
    *,
    required_capability: Any,
    current_capability: Any,
    upgrade_cost: Any,
    benefit_per_unit_gap_closed: Any,
    horizon_units: Any,
) -> dict[str, Any]:
    """Bounded economics of closing an infrastructure capability gap.

    gap = max(0, required - current); benefit over horizon = benefit_per_unit *
    gap * horizon_units; net = benefit - upgrade_cost. The computation is bounded:
    it compares ONE declared upgrade against the declared horizon only and does
    not claim global optimality.
    """
    req = _money(required_capability, "required_capability")
    cur = _money(current_capability, "current_capability")
    uc = _money(upgrade_cost, "upgrade_cost")
    bpu = _money(benefit_per_unit_gap_closed, "benefit_per_unit_gap_closed")
    hz = _money(horizon_units, "horizon_units")
    gap = req - cur if req > cur else Decimal("0")
    benefit = bpu * gap * hz
    return {
        "gap": str(gap),
        "upgrade_cost": str(uc),
        "expected_benefit": str(benefit),
        "net": str(benefit - uc),
        "worth_upgrading": benefit >= uc,
        "boundary": "single declared upgrade vs declared horizon; not a global optimum claim",
    }


# ---------------------------------------------------------------------------
# 8. multi-stage transformation computation with conservation
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Stage:
    name: str
    yield_rate: Any
    rejection_rate: Any = "0"
    residual_rate: Any = "0"
    stage_cost: Any = "0"

    def __post_init__(self) -> None:
        object.__setattr__(self, "yield_rate", _fraction(self.yield_rate, "yield_rate"))
        object.__setattr__(self, "rejection_rate", _fraction(self.rejection_rate, "rejection_rate"))
        object.__setattr__(self, "residual_rate", _fraction(self.residual_rate, "residual_rate"))
        object.__setattr__(self, "stage_cost", _money(self.stage_cost, "stage_cost"))


def multi_stage_transformation(
    *,
    input_amount: Any,
    stages: Sequence[Stage],
    input_unit: str = "t",
) -> dict[str, Any]:
    """Chain declared transformation stages with exact mass conservation.

    Each stage consumes the previous stage's CONFORMING + REJECTED stream is
    NOT recycled (conservation: only conforming output feeds the next stage;
    rejected and residual leave the chain and are reported). Conservation
    invariant: final conforming + sum(rejected) + sum(residual) + unaccounted
    == input. A transformation definition never proves execution happened.
    """
    inp = _quantity(input_amount, "input_amount")
    if inp <= 0:
        raise IndustrialEconomicsError("input_amount must be positive.")
    _require(bool(stages), "at least one stage is required.")
    current = inp
    total_cost = Decimal("0")
    rejected_total = Decimal("0")
    residual_total = Decimal("0")
    trace = []
    for st in stages:
        y = (
            st.yield_rate
            if isinstance(st.yield_rate, Fraction)
            else _fraction(st.yield_rate, f"stage.{st.name}.yield_rate")
        )
        rej = (
            st.rejection_rate
            if isinstance(st.rejection_rate, Fraction)
            else _fraction(st.rejection_rate, f"stage.{st.name}.rejection_rate")
        )
        res = (
            st.residual_rate
            if isinstance(st.residual_rate, Fraction)
            else _fraction(st.residual_rate, f"stage.{st.name}.residual_rate")
        )
        _require(rej + res <= 1, f"stage {st.name}: rejection + residual must be <= 1.")
        conforming = current * Decimal(y.numerator) / Decimal(y.denominator)
        rejected = current * Decimal(rej.numerator) / Decimal(rej.denominator)
        residual = current * Decimal(res.numerator) / Decimal(res.denominator)
        accounted = conforming + rejected + residual
        _require(
            accounted <= current,
            f"stage {st.name}: mass conservation violated ({accounted} > {current}).",
        )
        unaccounted = current - accounted
        rejected_total += rejected
        residual_total += residual
        total_cost += _money(st.stage_cost, f"stage.{st.name}.stage_cost")
        trace.append(
            {
                "stage": st.name,
                "input": str(current),
                "conforming": str(conforming),
                "rejected": str(rejected),
                "residual": str(residual),
                "unaccounted": str(unaccounted),
                "stage_cost": str(_money(st.stage_cost, f"stage.{st.name}.stage_cost")),
            }
        )
        current = conforming  # only conforming output advances
    final = current
    accounted_total = final + rejected_total + residual_total
    _require(
        accounted_total <= inp,
        "global conservation violated across stages.",
    )
    return {
        "input": str(inp),
        "input_unit": input_unit,
        "final_conforming_output": str(final),
        "total_rejected": str(rejected_total),
        "total_residual": str(residual_total),
        "unaccounted_total": str(inp - accounted_total),
        "total_cost": str(total_cost),
        "cost_per_final_conforming_unit": (str(total_cost / final) if final > 0 else None),
        "effective_yield": str(Fraction(final) / Fraction(inp) if inp > 0 else Fraction(0)),
        "stages": trace,
        "conservation_invariant": ("final + rejected + residual + unaccounted == input (exact)"),
        "disclaimer": "a transformation definition never proves execution happened",
    }
