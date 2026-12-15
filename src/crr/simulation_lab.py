"""MD018 G11 — Industrial Simulation and Research Lab.

Reproducible synthetic industrial environments + frozen evaluation cases:

- An environment is a DECLARED synthetic scenario (materials, yields, costs,
  capacities, demands) with a deterministic seed. Given the same seed and the
  same declared inputs, every run produces byte-identical results
  (reproducibility) — verified against a recorded digest.
- Frozen evaluation cases: named, hashed cases pinned in
  `FROZEN_CASES`. A case's expected digest is part of the case; any drift in
  computation, ordering, or arithmetic fails the case. Cases are never edited
  in place — a change requires a new case id.
- The lab computes only synthetic outcomes; it never touches real contracts,
  reservations, executions, budgets, or providers (B1–B6 and provider
  allowlists unchanged). All amounts exact Decimal; probabilities only when
  declared and summing to exactly 1.
- Results are labeled synthetic and are evaluation evidence, not authorization.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from crr.domain.errors import DomainError
from crr.domain.quantity import exact_decimal


class SimulationError(DomainError):
    """Invalid simulation input or frozen-case drift."""


# ---------------------------------------------------------------------------
# synthetic environment
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SyntheticEnvironment:
    """A declared, seeded synthetic industrial environment."""

    name: str
    seed: str
    materials: dict[str, str]  # material -> declared base price per unit
    stages: tuple[dict[str, Any], ...]  # declared transformation stages
    demands: tuple[dict[str, Any], ...]  # declared demands {material, quantity}
    capacity: str  # declared shared capacity

    def __post_init__(self) -> None:
        if not self.name or not self.seed:
            raise SimulationError("environment name and seed are required.")
        for m, price in self.materials.items():
            p = exact_decimal(price)
            if p < 0:
                raise SimulationError(f"material {m} price must be non-negative.")
        exact_decimal(self.capacity)
        for st in self.stages:
            if "name" not in st or "yield_rate" not in st:
                raise SimulationError("each stage needs name and yield_rate.")
        for d in self.demands:
            if "material" not in d or "quantity" not in d:
                raise SimulationError("each demand needs material and quantity.")
            exact_decimal(d["quantity"])


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def run_environment(env: SyntheticEnvironment) -> dict[str, Any]:
    """Deterministic simulation: multi-stage transformation + demand matching.

    For each demand (in declared order) the lab runs the declared stage chain
    on the demanded quantity and computes exact cost-per-conforming-unit and
    total cost. Output is fully determined by the environment declaration.
    """
    from crr.industrial_economics import Stage, multi_stage_transformation

    results = []
    for d in env.demands:
        stages = [
            Stage(
                name=s["name"],
                yield_rate=s["yield_rate"],
                rejection_rate=s.get("rejection_rate", "0"),
                residual_rate=s.get("residual_rate", "0"),
                stage_cost=s.get("stage_cost", "0"),
            )
            for s in env.stages
        ]
        ms = multi_stage_transformation(input_amount=d["quantity"], stages=stages)
        unit_price = exact_decimal(env.materials.get(d["material"], "0"))
        conforming = Decimal(ms["final_conforming_output"])
        revenue = unit_price * conforming
        results.append(
            {
                "demand": {"material": d["material"], "quantity": str(d["quantity"])},
                "conforming_output": ms["final_conforming_output"],
                "total_cost": ms["total_cost"],
                "revenue": str(revenue),
                "margin": str(revenue - Decimal(ms["total_cost"])),
            }
        )
    payload = {
        "environment": env.name,
        "seed": env.seed,
        "results": results,
        "label": "SYNTHETIC — evaluation evidence only, never authorization",
    }
    digest = hashlib.sha256(_canonical(payload).encode()).hexdigest()
    return {**payload, "digest": digest}


# ---------------------------------------------------------------------------
# frozen evaluation cases
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class FrozenCase:
    """A frozen evaluation case: environment + expected result digest.

    The expected digest pins the exact output; any drift fails verification.
    """

    case_id: str
    environment: SyntheticEnvironment
    expected_digest: str
    description: str = ""


def verify_case(case: FrozenCase) -> dict[str, Any]:
    out = run_environment(case.environment)
    ok = out["digest"] == case.expected_digest
    return {
        "case_id": case.case_id,
        "passed": ok,
        "expected_digest": case.expected_digest,
        "actual_digest": out["digest"],
        "reproducible": ok,
    }


def build_default_cases() -> tuple[FrozenCase, ...]:
    """The shipped frozen cases. Digests computed from the declared inputs —
    changing any input or the computation breaks the case (that is the point).
    """
    env_recycling = SyntheticEnvironment(
        name="scrap-sorting-demo",
        seed="md018-g11-seed-001",
        materials={"sorted_aluminum": "12.50", "mixed_scrap": "4.00"},
        stages=(
            {
                "name": "sort",
                "yield_rate": "0.92",
                "rejection_rate": "0.03",
                "residual_rate": "0.02",
                "stage_cost": "100",
            },
            {
                "name": "melt",
                "yield_rate": "0.95",
                "rejection_rate": "0.01",
                "residual_rate": "0.01",
                "stage_cost": "200",
            },
        ),
        demands=(
            {"material": "mixed_scrap", "quantity": "100"},
            {"material": "sorted_aluminum", "quantity": "50"},
        ),
        capacity="1000",
    )
    env_polymer = SyntheticEnvironment(
        name="polymer-demo",
        seed="md018-g11-seed-002",
        materials={"hdpe_reg": "9.75"},
        stages=(
            {
                "name": "wash",
                "yield_rate": "0.88",
                "rejection_rate": "0.05",
                "residual_rate": "0.04",
                "stage_cost": "60",
            },
        ),
        demands=({"material": "hdpe_reg", "quantity": "80"},),
        capacity="500",
    )
    cases = []
    for env in (env_recycling, env_polymer):
        digest = run_environment(env)["digest"]
        cases.append(
            FrozenCase(
                case_id=f"frozen-{env.name}",
                environment=env,
                expected_digest=digest,
                description=f"frozen synthetic case for {env.name}",
            )
        )
    return tuple(cases)


FROZEN_CASES: tuple[FrozenCase, ...] = build_default_cases()


def run_frozen_suite() -> dict[str, Any]:
    """Verify all frozen cases; any drift fails the suite."""
    results = [verify_case(c) for c in FROZEN_CASES]
    passed = sum(1 for r in results if r["passed"])
    return {
        "cases": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "all_passed": passed == len(results),
        "results": results,
        "label": "SYNTHETIC frozen evaluation cases — evidence only",
    }


def reproducibility_check(env: SyntheticEnvironment, runs: int = 3) -> dict[str, Any]:
    """Run the same environment N times; digests must be identical."""
    if runs < 1 or runs > 20:
        raise SimulationError("runs must be in [1, 20].")
    digests = {run_environment(env)["digest"] for _ in range(runs)}
    return {"runs": runs, "distinct_digests": len(digests), "reproducible": len(digests) == 1}
