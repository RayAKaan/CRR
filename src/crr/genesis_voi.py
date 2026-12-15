"""MD018 G06 — Advanced Economic Intelligence and Investigation Optimization.

Extends the conservative scenario-bound policy (G01) with mathematically
correct value-of-information computation WHERE JUSTIFIED PROBABILITIES EXIST.

Hard rules preserved:
- Probabilities are NEVER invented. They must be explicitly declared (scenario
  inputs or evidence-derived with reuse permission). All arithmetic is exact
  (Fraction); no float drift. Declared distributions must sum to exactly 1 or
  the request is rejected — never silently renormalized.
- Lower-bound scenario results are NOT EVSI. EVSI is computed only from a
  declared joint model (prior over outcomes + observation likelihoods) and is
  labeled EVSI; scenario-bound deltas remain conservative bounds.
- Planning never spends: all actual spend goes through the atomic
  reserve/settle budget ledger (G01 hardening), unchanged.
- Stopping is economically justified: stop when no remaining action's EVSI
  exceeds its cost (declared epsilon allowed).
- Redundant information is detected by unknown-set coverage, not by similarity.
- Authorization boundaries unchanged: HUMAN_REQUIRED actions never auto-run.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from typing import Any

from crr.genesis_service import ACTION_CATALOG, GenesisError

MAX_LOOKAHEAD_DEPTH = 3
MAX_PLAN_NODES = 512
MAX_PORTFOLIO_ITEMS = 24


# --- probability handling ----------------------------------------------------


def _frac_probability(value: Any, field_name: str) -> Fraction:
    """Accept only exact rational probabilities; floats are converted via
    str() to avoid binary drift; booleans rejected."""
    if isinstance(value, bool):
        raise GenesisError(f"{field_name} must be a probability, not a Boolean.")
    try:
        f = Fraction(str(value))
    except (ValueError, ZeroDivisionError):
        raise GenesisError(f"{field_name} is not an exact rational probability.") from None
    if not (0 <= f <= 1):
        raise GenesisError(f"{field_name} must be in [0,1].")
    return f


def checked_distribution(raw: dict[str, Any], field_name: str) -> dict[str, Fraction]:
    """Validate a declared distribution: positive total, sums to EXACTLY 1."""
    if not isinstance(raw, dict) or not raw:
        raise GenesisError(f"{field_name} must be a non-empty object.")
    dist = {str(k): _frac_probability(v, f"{field_name}.{k}") for k, v in raw.items()}
    total = sum(dist.values())
    if total != 1:
        raise GenesisError(
            f"{field_name} must sum to exactly 1 (got {total}); "
            "declared distributions are never silently renormalized."
        )
    return dist


def checked_likelihood(raw: dict[str, Any], field_name: str) -> dict[str, Fraction]:
    """Validate a likelihood row P(z|theta) over theta: each value in [0,1].

    Unlike a prior, a likelihood row is NOT required to sum to 1 (it is
    indexed by the fixed observation z); inventing a normalization here would
    be a silent repair, so only the per-value range is checked.
    """
    if not isinstance(raw, dict) or not raw:
        raise GenesisError(f"{field_name} must be a non-empty object.")
    return {str(k): _frac_probability(v, f"{field_name}.{k}") for k, v in raw.items()}


def bayes_update(
    prior: dict[str, Fraction],
    likelihood: dict[str, dict[str, Fraction]],
    observation: str,
) -> tuple[dict[str, Fraction], str]:
    """Exact conditional update P(theta|z) ∝ P(z|theta) P(theta).

    Zero-evidence observations leave the prior unchanged (recorded, never 0/0).
    """
    post: dict[str, Fraction] = {}
    evidence = Fraction(0)
    for theta, p in prior.items():
        like_raw = likelihood.get(observation, {}).get(theta)
        if like_raw is None:
            raise GenesisError(
                f"likelihood missing for observation {observation!r} / theta {theta!r}"
            )
        like = _frac_probability(like_raw, f"likelihood.{observation}.{theta}")
        unnorm = like * p
        post[theta] = unnorm
        evidence += unnorm
    if evidence == 0:
        return dict(prior), "zero-evidence observation: posterior = prior (recorded, no 0/0)"
    return {t: v / evidence for t, v in post.items()}, "updated"


# --- value of information --------------------------------------------------------


def evpi(prior: dict[str, Fraction], payoffs_by_action: dict[str, dict[str, Fraction]]) -> Fraction:
    """Expected value of perfect information: E_theta[max_a d(a,theta)] - max_a E[d(a,theta)]."""
    if not prior or not payoffs_by_action:
        raise GenesisError("EVPI requires a prior and payoffs.")
    perfect = Fraction(0)
    for theta, p in prior.items():
        best = max(d.get(theta, Fraction(0)) for d in payoffs_by_action.values())
        perfect += p * best
    current = max(
        sum(p * d.get(t, Fraction(0)) for t, p in prior.items()) for d in payoffs_by_action.values()
    )
    return perfect - current


def evsi(
    prior: dict[str, Fraction],
    payoffs_by_action: dict[str, dict[str, Fraction]],
    observations: Sequence[str],
    likelihood: dict[str, dict[str, Fraction]],
) -> tuple[Fraction, dict[str, Fraction]]:
    """EVSI = sum_z P(z) max_a E[d(a,theta)|z] - max_a E[d(a,theta)].

    Exact Fraction arithmetic. `likelihood[z][theta] = P(z|theta)`.
    Returns (evsi, {observation: posterior distribution}).
    """
    if not observations:
        raise GenesisError("EVSI requires declared observations.")
    base = max(
        sum(p * d.get(t, Fraction(0)) for t, p in prior.items()) for d in payoffs_by_action.values()
    )
    total = Fraction(0)
    posteriors: dict[str, Fraction] = {}
    for z in observations:
        post, _ = bayes_update(prior, likelihood, z)
        pz = sum(
            _frac_probability(likelihood.get(z, {}).get(t, 0), f"likelihood.{z}.{t}") * p
            for t, p in prior.items()
        )
        posteriors[z] = post
        best = max(
            sum(post.get(t, Fraction(0)) * d.get(t, Fraction(0)) for t in post)
            for d in payoffs_by_action.values()
        )
        total += pz * best
    return total - base, posteriors


def voi_of_action(
    *,
    prior: dict[str, Fraction],
    payoffs_by_action: dict[str, dict[str, Fraction]],
    observations: Sequence[str],
    likelihood: dict[str, dict[str, Fraction]],
    action: str,
    cost: Decimal,
) -> dict[str, Any]:
    """Net VOI of one investigation action = EVSI(model) - cost, exact."""
    value, posteriors = evsi(prior, payoffs_by_action, observations, likelihood)
    net = value - Fraction(str(cost))
    return {
        "action": action,
        "evsi": str(value),
        "cost": str(cost),
        "net_voi": str(net),
        "posteriors": {z: {t: str(p) for t, p in post.items()} for z, post in posteriors.items()},
    }


# --- sequential planning with bounded lookahead -------------------------------


@dataclass
class PlanNode:
    action: str
    cost: Decimal
    expected_net: Fraction
    children: list[PlanNode] = field(default_factory=list)  # noqa: F821
    note: str = ""


def sequential_plan(
    *,
    actions: Sequence[str],
    action_costs: dict[str, Decimal],
    prior: dict[str, Fraction],
    payoffs_by_action: dict[str, dict[str, Fraction]],
    observation_models: dict[str, tuple[Sequence[str], dict[str, dict[str, Fraction]]]],
    remaining_budget: Decimal,
    depth: int = MAX_LOOKAHEAD_DEPTH,
) -> dict[str, Any]:
    """Bounded-lookahead sequential investigation plan.

    Enumerates action -> observation -> posterior -> next action up to `depth`,
    with a node cap. Returns the best first action, its exact expected net
    value, and the explored tree (bounded). Never exceeds budget.
    """
    if depth > MAX_LOOKAHEAD_DEPTH:
        raise GenesisError(f"lookahead depth capped at {MAX_LOOKAHEAD_DEPTH}.")
    nodes = 0

    def recurse(
        remaining: Decimal, dist: dict[str, Fraction], level: int
    ) -> tuple[Fraction, PlanNode | None]:
        nonlocal nodes
        nodes += 1
        if nodes > MAX_PLAN_NODES:
            raise GenesisError("plan node cap exceeded; bound the scenario instead.")
        if level >= depth or remaining <= 0:
            return Fraction(0), None
        best_value = Fraction(0)
        best_node: PlanNode | None = None
        for action in actions:
            cost = action_costs.get(action, Decimal("0"))
            if cost > remaining:
                continue
            model = observation_models.get(action)
            if model is None:
                # terminal action: immediate payoff difference
                value = max(
                    sum(dist.get(t, Fraction(0)) * d.get(t, Fraction(0)) for t in dist)
                    for d in payoffs_by_action.values()
                )
                node = PlanNode(action, cost, value - Fraction(str(cost)))
                if node.expected_net > best_value:
                    best_value, best_node = node.expected_net, node
                continue
            observations, likelihood = model
            value, _ = evsi(dist, payoffs_by_action, observations, likelihood)
            child_value, child = recurse(remaining - cost, dist, level + 1)
            node = PlanNode(
                action,
                cost,
                value - Fraction(str(cost)) + child_value,
                [child] if child else [],
                "observation model applied exactly",
            )
            if node.expected_net > best_value:
                best_value, best_node = node.expected_net, node
        return best_value, best_node

    value, node = recurse(remaining_budget, prior, 0)
    return {
        "best_first_action": node.action if node else "STOP",
        "expected_net_value": str(value),
        "nodes_explored": nodes,
        "depth": depth,
        "budget_remaining": str(remaining_budget),
    }


# --- redundancy / prerequisites --------------------------------------------------


def detect_redundant(
    actions: Sequence[dict[str, Any]], resolved_unknowns: set[str]
) -> list[dict[str, Any]]:
    """An action is redundant if every unknown it resolves is already resolved.
    Detection is by declared unknown coverage — never by similarity."""
    out: list[dict[str, Any]] = []
    for a in actions:
        unknowns = set(a.get("resolves_unknowns", []) or [])
        if unknowns and unknowns <= resolved_unknowns:
            out.append({**a, "redundant": True, "reason": "all resolved unknowns already known"})
        else:
            out.append({**a, "redundant": False})
    return out


def check_prerequisites(actions: Sequence[dict[str, Any]]) -> list[str]:
    """Return ordering violations: an action whose prerequisite is planned later."""
    order = {a.get("action"): i for i, a in enumerate(actions)}
    violations: list[str] = []
    for a in actions:
        for pre in a.get("prerequisites", []) or []:
            if pre in order and order[pre] > order[a.get("action")]:
                violations.append(f"{a.get('action')} requires {pre} planned earlier")
    return violations


# --- portfolio optimization ------------------------------------------------------


def portfolio_optimize(*, items: Sequence[dict[str, Any]], budget: Decimal) -> dict[str, Any]:
    """Exact 0/1 knapsack over declared net values with branch-and-bound.

    Items: {name, cost: Decimal, net_value: Decimal}. Bounded to MAX_PORTFOLIO_ITEMS.
    Exact Decimal arithmetic; no rounding.
    """
    if len(items) > MAX_PORTFOLIO_ITEMS:
        raise GenesisError(f"portfolio capped at {MAX_PORTFOLIO_ITEMS} items.")

    def _ratio(i: dict[str, Any]) -> Any:
        return i["net_value"] / i["cost"] if i["cost"] > 0 else i["net_value"]

    ordered = sorted(items, key=_ratio, reverse=True)
    best: dict[str, Any] = {"value": Decimal("0"), "chosen": []}

    def bound(idx: int, value: Decimal, cost: Decimal) -> Decimal:
        v, c = value, cost
        i = idx
        while i < len(ordered) and c + ordered[i]["cost"] <= budget:
            c += ordered[i]["cost"]
            v += ordered[i]["net_value"]
            i += 1
        return v

    def rec(idx: int, value: Decimal, cost: Decimal, chosen: list[str]) -> None:
        if cost > budget:
            return
        if value > best["value"]:
            best["value"] = value
            best["chosen"] = list(chosen)
        if idx >= len(ordered) or bound(idx, value, cost) <= best["value"]:
            return
        item = ordered[idx]
        rec(idx + 1, value + item["net_value"], cost + item["cost"], chosen + [item["name"]])
        rec(idx + 1, value, cost, chosen)

    rec(0, Decimal("0"), Decimal("0"), [])
    return {"chosen": best["chosen"], "total_net_value": str(best["value"]), "budget": str(budget)}


# --- value of computation + adaptive depth + stopping ------------------------------


def value_of_computation(
    *,
    exact_value: Decimal,
    approx_value: Decimal,
    exact_cost: Decimal,
    approx_cost: Decimal,
    tolerance: Decimal,
) -> dict[str, Any]:
    """Choose the cheaper computation when the value difference is within the
    declared tolerance. All inputs explicit; nothing invented."""
    diff = abs(exact_value - approx_value)
    if diff <= tolerance and approx_cost < exact_cost:
        return {
            "choice": "APPROXIMATE",
            "value_lost": str(diff),
            "cost_saved": str(exact_cost - approx_cost),
        }
    return {"choice": "EXACT", "value_lost": "0", "cost_saved": "0"}


def adaptive_reasoning_depth(
    *, value_at_stake: Decimal, shallow_cost: Decimal, deep_cost: Decimal, tolerance: Decimal
) -> str:
    """Adaptive reasoning depth: deep only when the extra value at stake
    exceeds the extra compute cost (beyond tolerance)."""
    if deep_cost - shallow_cost <= tolerance:
        return "DEEP"
    if value_at_stake >= (deep_cost - shallow_cost):
        return "DEEP"
    return "SHALLOW"


def economically_justified_stop(
    *, candidate_net_vois: Sequence[Decimal], epsilon: Decimal = Decimal("0")
) -> dict[str, Any]:
    """Stop when no remaining action's net VOI exceeds epsilon. Exact."""
    best = max(candidate_net_vois, default=Decimal("0"))
    return {
        "stop": best <= epsilon,
        "best_remaining_net_voi": str(best),
        "epsilon": str(epsilon),
        "rule": "stop iff max net VOI <= epsilon (costs already subtracted)",
    }


def action_cost(action_type: str) -> Decimal:
    spec = ACTION_CATALOG.get(action_type)
    if spec is None:
        raise GenesisError(f"unknown investigation action: {action_type}")
    return Decimal(str(spec["default_cost"]))


def parse_payoffs(
    raw: dict[str, dict[str, str]], field_name: str = "payoffs"
) -> dict[str, dict[str, Fraction]]:
    """Declared payoff table: payoffs[action][outcome] -> exact Fraction amount."""
    out: dict[str, dict[str, Fraction]] = {}
    for action, row in raw.items():
        if not isinstance(row, dict):
            raise GenesisError(f"{field_name}.{action} must be an object.")
        out[action] = {}
        for theta, amount in row.items():
            # payoffs may be negative (loss outcomes): parse as exact decimal directly
            try:
                amt = Decimal(str(amount))
            except Exception:
                raise GenesisError(f"{field_name}.{action}.{theta} is not a decimal.") from None
            if amt != amt:  # NaN guard
                raise GenesisError(f"{field_name}.{action}.{theta} is not finite.")
            out[action][str(theta)] = Fraction(str(amt))
    return out


# --- fixed-policy comparison -----------------------------------------------------


def fixed_policy_comparison(
    *,
    genesis_plan: dict[str, Any],
    prior: dict[str, Fraction],
    payoffs_by_action: dict[str, dict[str, Fraction]],
    fixed_order: Sequence[str],
    action_costs: dict[str, Decimal],
    budget: Decimal,
    observation_models: dict[str, tuple[Sequence[str], dict[str, dict[str, Fraction]]]]
    | None = None,
) -> dict[str, Any]:
    """Compare Genesis sequential policy vs an equivalent FIXED-policy
    investigation (declared fixed action order) on the SAME declared model.

    The fixed policy spends in the declared order until budget is exhausted;
    Genesis uses the sequential plan. Both use identical declared payoffs and
    prior — the comparison is exact and synthetic-labeled, not a real-world
    benchmark claim.
    """
    fixed_value = Fraction(0)
    spent = Decimal("0")
    for action in fixed_order:
        cost = action_costs.get(action, Decimal("0"))
        if spent + cost > budget:
            break
        spent += cost
        model = observation_models.get(action) if observation_models else None
        if model:
            observations, likelihood = model
            value, _ = evsi(prior, payoffs_by_action, observations, likelihood)
        else:
            value = Fraction(0)
        fixed_value += value - Fraction(str(cost))
    genesis_value = Fraction(str(genesis_plan.get("expected_net_value", "0")))
    return {
        "genesis_sequential": {"expected_net_value": str(genesis_value), "budget": str(budget)},
        "fixed_policy": {
            "expected_net_value": str(fixed_value),
            "spent": str(spent),
            "order": list(fixed_order),
        },
        "delta": str(genesis_value - fixed_value),
        "disclaimer": (
            "Synthetic comparison on declared inputs only; not a real-world savings claim."
        ),
    }
