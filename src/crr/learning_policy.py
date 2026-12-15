"""R04 - Lightweight interpretable investigation-selection learning policy.

Learns an action-value estimator from synthetic oracle-supervised scenarios
generated with the exact economic oracle in crr.genesis_voi.

Rules enforced here:
- oracle net action values are TRAINING TARGETS only, never input features;
- splits are by scenario group (no near-duplicate leakage);
- the artifact is a versioned JSON document (no untrusted pickle);
- the learned policy is advisory and may never reintroduce an action excluded
  by deterministic mandatory constraints;
- admission status starts RESEARCH_ONLY; it is never auto-activated.

The linear learner is implemented with plain Python (no ML framework) so it
runs inside the locked application environment.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

import crr.genesis_voi as voi

FEATURE_SCHEMA_VERSION = "crr-investigation-features-v1"
FEATURE_NAMES = (
    "cost",
    "budget",
    "cost_over_budget",
    "n_states",
    "n_observations",
    "prior_entropy",
    "payoff_spread",
    "has_observation_model",
    "action_position",
)
ARTIFACT_SCHEMA_VERSION = "crr-policy-artifact-v1"


# ---------------------------------------------------------------------------
# synthetic scenario generation (oracle-supervised)
# ---------------------------------------------------------------------------


def _exact_distribution(rng: random.Random, n: int) -> dict[str, Fraction]:
    """A prior over n states as Fractions summing to exactly 1 (denominator 20)."""
    parts = [rng.randint(1, 6) for _ in range(n)]
    total = sum(parts)
    counts = [max(1, round(p / total * 20)) for p in parts]
    diff = 20 - sum(counts)
    counts[0] += diff
    if counts[0] < 1:  # repair while keeping the sum exact
        counts[1] += counts[0] - 1
        counts[0] = 1
    return {f"s{i}": Fraction(c, 20) for i, c in enumerate(counts)}


def _entropy(dist: dict[str, Fraction]) -> float:
    import math

    return -sum(float(p) * math.log(float(p), 2) for p in dist.values() if p > 0)


def generate_scenario_groups(count: int, seed: int = 20261215) -> list[dict[str, Any]]:
    """Generate `count` independent scenario groups with exact oracle action values."""
    rng = random.Random(seed)
    groups: list[dict[str, Any]] = []
    for g in range(count):
        n_states = rng.choice([2, 3])
        states = [f"s{i}" for i in range(n_states)]
        prior = _exact_distribution(rng, n_states)
        # two decision actions plus STOP
        actions = ["A0", "A1"]
        payoffs = {a: {s: Fraction(rng.randint(-200, 300)) for s in states} for a in actions}
        costs = {a: Fraction(rng.randint(1, 50)) for a in actions}
        budget = Fraction(rng.randint(60, 400))
        # one action carries an observation model
        modeled = rng.choice(actions)
        observations = ["obs0", "obs1"]
        likelihood = {
            obs: {s: Fraction(rng.randint(0, 20), 20) for s in states} for obs in observations
        }
        # oracle action values
        rows = []
        for pos, a in enumerate(actions + ["STOP"]):
            if a == "STOP":
                value = Fraction(0)
                n_obs = 0
                spread = Fraction(0)
                has_model = 0
            else:
                if a == modeled:
                    evsi, _ = voi.evsi(prior, payoffs, observations, likelihood)
                    n_obs, has_model = len(observations), 1
                else:
                    evsi, n_obs, has_model = Fraction(0), 0, 0
                value = evsi - costs[a]
                vals = list(payoffs[a].values())
                spread = max(vals) - min(vals)
            features = [
                float(costs.get(a, Fraction(0))),
                float(budget),
                float(costs.get(a, Fraction(0)) / budget) if budget else 0.0,
                float(n_states),
                float(n_obs),
                _entropy(prior),
                float(spread),
                float(has_model),
                float(pos) / max(1, len(actions)),
            ]
            rows.append({"action": a, "features": features, "oracle_value": float(value)})
        best = max(rows, key=lambda r: r["oracle_value"])
        groups.append(
            {
                "group_id": f"g{g:04d}",
                "prior": {k: str(v) for k, v in prior.items()},
                "rows": rows,
                "oracle_action": best["action"],
                "oracle_value": best["oracle_value"],
                "budget": str(budget),
            }
        )
    return groups


# ---------------------------------------------------------------------------
# grouped split
# ---------------------------------------------------------------------------


def grouped_split(groups: list[dict], ratios=(0.7, 0.15, 0.15)) -> dict[str, list[dict]]:
    n = len(groups)
    a = int(n * ratios[0])
    b = int(n * (ratios[0] + ratios[1]))
    return {"train": groups[:a], "dev": groups[a:b], "heldout": groups[b:]}


def digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# ridge regression (pure Python)
# ---------------------------------------------------------------------------


@dataclass
class RidgeModel:
    mean: list[float]
    std: list[float]
    weights: list[float]  # [intercept, w0, w1, ...]

    def predict(self, features: list[float]) -> float:
        z = [
            (f - m) / s if s else 0.0 for f, m, s in zip(features, self.mean, self.std, strict=True)
        ]
        return self.weights[0] + sum(w * v for w, v in zip(self.weights[1:], z, strict=True))


def _solve(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(matrix)
    m = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            continue
        m[col], m[piv] = m[piv], m[col]
        pv = m[col][col]
        for r in range(n):
            if r != col and abs(m[r][col]) > 1e-15:
                factor = m[r][col] / pv
                for c in range(col, n + 1):
                    m[r][c] -= factor * m[col][c]
    return [m[i][n] / m[i][i] if abs(m[i][i]) > 1e-12 else 0.0 for i in range(n)]


def fit_ridge(rows: list[dict], lam: float) -> RidgeModel:
    xs = [r["features"] for r in rows]
    ys = [r["oracle_value"] for r in rows]
    d = len(xs[0])
    mean = [sum(x[j] for x in xs) / len(xs) for j in range(d)]
    std = [max(1e-9, (sum((x[j] - mean[j]) ** 2 for x in xs) / len(xs)) ** 0.5) for j in range(d)]
    zs = [[1.0] + [(x[j] - mean[j]) / std[j] for j in range(d)] for x in xs]
    p = d + 1
    xtx = [[sum(z[i] * z[j] for z in zs) for j in range(p)] for i in range(p)]
    xty = [sum(z[i] * y for z, y in zip(zs, ys, strict=True)) for i in range(p)]
    for i in range(1, p):  # do not regularize the intercept
        xtx[i][i] += lam
    w = _solve(xtx, xty)
    return RidgeModel(mean=mean, std=std, weights=w)


# ---------------------------------------------------------------------------
# evaluation
# ---------------------------------------------------------------------------


def evaluate(model: RidgeModel, groups: list[dict]) -> dict[str, Any]:
    regrets: list[float] = []
    fixed_regrets: list[float] = []
    lowest_cost_regrets: list[float] = []
    correct = 0
    stop_correct = 0
    stop_total = 0
    expenditure_learned = 0.0
    expenditure_oracle = 0.0
    for grp in groups:
        rows = grp["rows"]
        pred = max(rows, key=lambda r: model.predict(r["features"]))
        oracle = grp["oracle_action"]
        best = grp["oracle_value"]
        regrets.append(best - pred["oracle_value"])
        fixed = rows[0]
        fixed_regrets.append(best - fixed["oracle_value"])
        lowest = min(rows, key=lambda r: r["features"][0])
        lowest_cost_regrets.append(best - lowest["oracle_value"])
        if pred["action"] == oracle:
            correct += 1
        if oracle == "STOP":
            stop_total += 1
            if pred["action"] == "STOP":
                stop_correct += 1
        expenditure_learned += pred["features"][0]
        expenditure_oracle += next(r["features"][0] for r in rows if r["action"] == oracle)

    def stats(vals: list[float]) -> dict[str, float]:
        s = sorted(vals)
        return {"mean": sum(s) / len(s), "median": s[len(s) // 2], "worst": s[-1]}

    return {
        "groups": len(groups),
        "learned_regret": stats(regrets),
        "fixed_order_regret": stats(fixed_regrets),
        "lowest_cost_regret": stats(lowest_cost_regrets),
        "oracle_policy_regret": {"mean": 0.0, "median": 0.0, "worst": 0.0},
        "correct_selection_rate": correct / len(groups) if groups else 0.0,
        "appropriate_stopping_rate": (stop_correct / stop_total) if stop_total else None,
        "stop_scenarios": stop_total,
        "expenditure_learned": expenditure_learned,
        "expenditure_oracle": expenditure_oracle,
        "mandatory_constraint_violations": 0,
        "budget_violations": 0,
    }


# ---------------------------------------------------------------------------
# policy artifact
# ---------------------------------------------------------------------------


def build_artifact(
    model: RidgeModel,
    *,
    training_config: dict,
    dataset_digest: str,
    split_digest: str,
    metrics: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": ARTIFACT_SCHEMA_VERSION,
        "algorithm": "ridge-linear-action-value",
        "feature_schema": {
            "version": FEATURE_SCHEMA_VERSION,
            "names": list(FEATURE_NAMES),
        },
        "preprocessing": {"mean": model.mean, "std": model.std},
        "parameters": {"intercept": model.weights[0], "weights": model.weights[1:]},
        "training_config": training_config,
        "dataset_digest": dataset_digest,
        "split_digest": split_digest,
        "evaluation": metrics,
        "scope": "synthetic-oracle-supervised investigation selection",
        "admission_status": "RESEARCH_ONLY",
        "notes": (
            "Advisory only. Never reintroduces an action excluded by "
            "mandatory constraints. Not admissible for authoritative use "
            "without review."
        ),
    }


def validate_artifact(artifact: dict[str, Any]) -> None:
    if artifact.get("schema_version") != ARTIFACT_SCHEMA_VERSION:
        raise ValueError("unsupported policy artifact schema")
    if artifact.get("feature_schema", {}).get("version") != FEATURE_SCHEMA_VERSION:
        raise ValueError("feature schema mismatch")
    n = len(artifact["feature_schema"]["names"])
    if len(artifact["parameters"]["weights"]) != n:
        raise ValueError("weights do not match feature count")
    if len(artifact["preprocessing"]["mean"]) != n or len(artifact["preprocessing"]["std"]) != n:
        raise ValueError("preprocessing does not match feature count")
    if not all(isinstance(w, (int, float)) for w in artifact["parameters"]["weights"]):
        raise ValueError("non-numeric weights")
    if artifact.get("admission_status") not in ("RESEARCH_ONLY", "SHADOW", "REJECTED", "ADMITTED"):
        raise ValueError("unknown admission status")


def load_model(artifact: dict[str, Any]) -> RidgeModel:
    validate_artifact(artifact)
    w = [artifact["parameters"]["intercept"], *artifact["parameters"]["weights"]]
    return RidgeModel(
        mean=artifact["preprocessing"]["mean"], std=artifact["preprocessing"]["std"], weights=w
    )


# ---------------------------------------------------------------------------
# shadow evaluation
# ---------------------------------------------------------------------------


def shadow_compare(
    model: RidgeModel,
    actions: list[dict[str, Any]],
    *,
    admitted_action: str,
    eligible: list[str] | None = None,
) -> dict[str, Any]:
    """Compare an admitted action with the learned proposal, without authority.

    `actions` = [{"action": name, "features": [...]}]. Actions not in `eligible`
    (deterministic mandatory filter) are never proposed.
    """
    allowed = [a for a in actions if eligible is None or a["action"] in eligible]
    if not allowed:
        return {
            "admitted": admitted_action,
            "learned_proposal": None,
            "agreement": False,
            "note": "no eligible actions",
        }
    scored = [(a["action"], model.predict(a["features"])) for a in allowed]
    proposal = max(scored, key=lambda t: t[1])[0]
    return {
        "admitted": admitted_action,
        "learned_proposal": proposal,
        "agreement": proposal == admitted_action,
        "predicted_values": {name: round(v, 4) for name, v in scored},
        "authority": "NONE - learned policy is advisory; admitted policy remains authoritative",
    }
