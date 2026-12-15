"""Reproducible MD011 benchmark harness (MD012 CP08).

Builds deterministic synthetic datasets with chained transformations
(A -> B -> C) at small and moderate sizes and measures:
- depth-1 vs depth-2 resource-first assessment latency, evaluated routes,
  generated candidates, truncation;
- bounded optimization latency and candidate counts;
- scenario/compare (counterfactual) latency.

Usage:  python benchmarks/mvp11_benchmark.py
Output: benchmarks/results/mvp11_benchmark_<UTC timestamp>.json
"""

from __future__ import annotations

import json
import platform
import random
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from statistics import median

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from crr.capability_model import Capability as CapabilityRow  # noqa: E402
from crr.demand_model import Demand as DemandRow  # noqa: E402
from crr.domain.assessment import (  # noqa: E402
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    HypotheticalOverrides,
    PerUnitCost,
    assess_resource_first,
    assess_resource_first_hypothetical,
)
from crr.domain.planning import (  # noqa: E402
    Objective,
    PlanRouteInput,
    optimize,
)
from crr.models import (  # noqa: E402
    Actor,
    APIKey,
    Base,
    Location,
    Organization,
    Resource,
)
from crr.models import ResourceState as StateRow  # noqa: E402
from crr.routing_api import (  # noqa: E402
    _domain_capability,
    _domain_demand,
    _domain_state,
    _domain_transformation,
)
from crr.transformation_model import Transformation as TransformationRow  # noqa: E402
from crr.unit_registry import load_unit_registry  # noqa: E402

REG = "CRR-UNITS-0.1"
SEED = 12
RESULTS_DIR = Path(__file__).resolve().parent / "results"
NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=8)
STATES = ["MAT_A", "MAT_B", "MAT_C"]  # chain A -> B -> C plus direct demands


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def build(engine, org: str, n_demands: int, rng: random.Random) -> None:
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id=org, name=org, status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"act_{org}",
                organization_id=org,
                name="a",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            Location(
                id=f"loc_{org}",
                organization_id=org,
                name="yard",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "BENCH"},
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"key_{org}",
                organization_id=org,
                actor_id=f"act_{org}",
                secret_hash=f"bench11-{org}",
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
        session.add(
            Resource(
                id=f"res_{org}",
                organization_id=org,
                resource_type=STATES[0],
                description=None,
                version=1,
                created_by=f"act_{org}",
                provenance={"source_type": "BENCH"},
                created_at=NOW,
            )
        )
        session.add(
            StateRow(
                id=f"rst_{org}",
                organization_id=org,
                resource_id=f"res_{org}",
                resource_version=1,
                state_type=STATES[0],
                quantity_value=Decimal("1000"),
                unit="t",
                unit_registry_version=REG,
                location_id=f"loc_{org}",
                effective_at=NOW,
                recorded_at=NOW,
                created_by=f"act_{org}",
                provenance={"source_type": "BENCH"},
                quality={},
                physical_properties={},
                predecessor_state_ids=[],
            )
        )
        # capabilities + transformations for chain steps A->B and B->C
        for i, (src, dst) in enumerate([(0, 1), (1, 2)]):
            session.add(
                CapabilityRow(
                    id=f"cap_{org}_{i}",
                    organization_id=org,
                    accepted_inputs=[{"state_type": STATES[src]}],
                    output_specifications={"state_type": STATES[dst]},
                    transformation_ids=[f"tr_{org}_{i}"],
                    capacity_value=Decimal("100000"),
                    unit="t",
                    unit_registry_version=REG,
                    minimum_batch_value=None,
                    location_id=f"loc_{org}",
                    operating_window_start=NOW - timedelta(hours=1),
                    operating_window_end=LATER,
                    processing_cost={"per_input_unit": {"value": "50", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
            session.add(
                TransformationRow(
                    id=f"tr_{org}_{i}",
                    organization_id=org,
                    input_specifications=[{"state_type": STATES[src]}],
                    output_specifications=[{"state_type": STATES[dst]}],
                    yield_min_value=Decimal("0.70"),
                    yield_target_value=Decimal("0.80"),
                    yield_max_value=Decimal("0.90"),
                    loss_residuals=[],
                    duration_seconds=3600,
                    capacity_value=Decimal("100000"),
                    unit="t",
                    unit_registry_version=REG,
                    cost_metadata={},
                    quality_effects={},
                    regulatory_requirements={},
                    eligible_capability_ids=[f"cap_{org}_{i}"],
                    eligible_location_ids=[f"loc_{org}"],
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
        for i in range(n_demands):
            target_state = STATES[i % 3]
            q = Decimal(str(rng.randint(10, 60)))
            session.add(
                DemandRow(
                    id=f"dem_{org}_{i}",
                    organization_id=org,
                    required_state=target_state,
                    quantity_min_value=q,
                    quantity_target_value=q,
                    quantity_max_value=q * 2,
                    remaining_quantity_value=q * 2,
                    unit="t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=NOW - timedelta(hours=1),
                    timing_end=LATER,
                    quality_requirements={},
                    pricing_constraints={"price_per_unit": {"value": "100", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )


def load(engine, org: str):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        src = _domain_state(session.scalar(select(StateRow).where(StateRow.id == f"rst_{org}")))
        dems = [
            _domain_demand(r)
            for r in session.scalars(
                select(DemandRow).where(DemandRow.organization_id == org).order_by(DemandRow.id)
            ).all()
        ]
        caps = [
            _domain_capability(r)
            for r in session.scalars(
                select(CapabilityRow).where(CapabilityRow.organization_id == org)
            ).all()
        ]
        trans = [
            _domain_transformation(r)
            for r in session.scalars(
                select(TransformationRow).where(TransformationRow.organization_id == org)
            ).all()
        ]
    return src, dems, caps, trans


def econ() -> EconomicAssumptions:
    return EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.SUPPLIER,
        transport_cost_per_unit=PerUnitCost(Decimal("5"), "SAR", "t"),
        fixed_costs_applicable=False,
    )


def timeit(fn, reps: int = 5) -> float:
    samples = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000)
    return median(samples)


def main() -> None:

    registry = load_unit_registry()
    out = {
        "benchmark": "mvp11-depth2-optimize-scenario",
        "utc": datetime.now(UTC).isoformat(),
        "git": git_sha(),
        "python": platform.python_version(),
        "workloads": [],
    }
    for n in (10, 100):
        rng = random.Random(SEED + n)
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(engine)
        org = f"org_b11_{n}"
        build(engine, org, n, rng)
        src, dems, caps, trans = load(engine, org)
        e = econ()

        r1 = assess_resource_first(
            source=src,
            demands=dems,
            capabilities=caps,
            transformations=trans,
            reservations=[],
            unit_registry=registry,
            limits=AssessmentLimits(max_depth=1),
            economics=e,
            now=NOW,
        )
        r2 = assess_resource_first(
            source=src,
            demands=dems,
            capabilities=caps,
            transformations=trans,
            reservations=[],
            unit_registry=registry,
            limits=AssessmentLimits(max_depth=2),
            economics=e,
            now=NOW,
        )
        t1 = timeit(
            lambda: assess_resource_first(
                source=src,
                demands=dems,
                capabilities=caps,
                transformations=trans,
                reservations=[],
                unit_registry=registry,
                limits=AssessmentLimits(max_depth=1),
                economics=e,
                now=NOW,
            )
        )
        t2 = timeit(
            lambda: assess_resource_first(
                source=src,
                demands=dems,
                capabilities=caps,
                transformations=trans,
                reservations=[],
                unit_registry=registry,
                limits=AssessmentLimits(max_depth=2),
                economics=e,
                now=NOW,
            )
        )
        # optimization over the depth-2 feasible comparable candidates
        plan_inputs = []
        for a in r2.candidates:
            c = a.candidate
            if c.status.value != "FEASIBLE" or a.economics.status.value != "COMPARABLE":
                continue
            legs = c.legs
            if not legs or a.economics.per_output_unit is None:
                continue
            yields = []
            ok = True
            for leg in legs:
                tr = next((t for t in trans if t.id == leg.object_id), None)
                if tr is None or tr.yield_target <= 0:
                    ok = False
                    break
                yields.append(Fraction(tr.yield_target))
            if not ok:
                continue
            chained = Fraction(1)
            for y in yields:
                chained *= y
            plan_inputs.append(
                PlanRouteInput(
                    candidate_id=c.id,
                    value_per_output=a.economics.per_output_unit,
                    input_per_output=Fraction(1) / chained,
                    capacity_per_output=Fraction(1),
                    max_output=Fraction(1000),
                    group_id=c.target_demand_id,
                )
            )
        # server bound is 24: deterministic bounded pre-selection, disclosed
        plan_inputs.sort(key=lambda r: (-r.value_per_output, r.candidate_id))
        truncated_flag = len(plan_inputs) > 24
        plan_inputs = plan_inputs[:24]
        group_bounds = {d.id: Fraction(d.quantity_max.value) for d in dems}
        t_opt = timeit(
            lambda: optimize(
                routes=plan_inputs,
                objective=Objective.MAXIMIZE_CONTRIBUTION,
                shared_capacity=Fraction(500),
                source_available=Fraction(1000),
                unit_registry=registry,
                group_bounds=group_bounds,
                candidate_truncated=truncated_flag,
            ),
            reps=5,
        )
        opt = optimize(
            routes=plan_inputs,
            objective=Objective.MAXIMIZE_CONTRIBUTION,
            shared_capacity=Fraction(500),
            source_available=Fraction(1000),
            unit_registry=registry,
            group_bounds=group_bounds,
            candidate_truncated=truncated_flag,
        )
        # scenario (counterfactual) latency
        overrides = HypotheticalOverrides(
            additional_quantity=__import__("crr.domain.quantity", fromlist=["Quantity"]).Quantity(
                Decimal("10"), "t", registry.version
            )
        )
        t_scen = timeit(
            lambda: assess_resource_first_hypothetical(
                source=src,
                overrides=overrides,
                demands=dems,
                capabilities=caps,
                transformations=trans,
                reservations=[],
                unit_registry=registry,
                limits=AssessmentLimits(max_depth=2),
                economics=e,
                now=NOW,
            )
        )
        out["workloads"].append(
            {
                "demands": n,
                "depth1": {
                    "median_ms": round(t1, 3),
                    "candidates": len(r1.candidates),
                    "evaluated_routes": r1.evaluated_routes,
                    "truncated": r1.truncated,
                },
                "depth2": {
                    "median_ms": round(t2, 3),
                    "candidates": len(r2.candidates),
                    "evaluated_routes": r2.evaluated_routes,
                    "two_leg_candidates": sum(
                        1 for c in r2.candidates if len(c.candidate.legs) == 2
                    ),
                    "truncated": r2.truncated,
                },
                "optimization": {
                    "median_ms": round(t_opt, 3),
                    "candidate_count": opt.candidate_count,
                    "candidates_truncated": opt.truncated,
                    "planned": len(opt.planned),
                    "status": opt.status.value,
                },
                "scenario_hypothetical_ms": round(t_scen, 3),
            }
        )
        engine.dispose()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"mvp11_benchmark_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    print(f"written: {path}")


if __name__ == "__main__":
    main()
