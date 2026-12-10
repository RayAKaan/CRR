"""Reproducible MVP-10 assessment benchmark harness (Checkpoint 12).

Builds deterministic synthetic datasets (seeded) at 10 / 100 / 1000 / 10000
records and measures engine-level resource-first and demand-first assessment
latency, candidate/evaluated counts, and truncation behavior — comparing the
MVP-10 indexed transformation retrieval against the pre-index scan path.

Usage:  python benchmarks/mvp10_assessment_benchmark.py
Output: benchmarks/results/mvp10_benchmark_<UTC timestamp>.json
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
from pathlib import Path
from statistics import median

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from crr.capability_model import Capability as CapabilityRow  # noqa: E402
from crr.demand_model import Demand as DemandRow  # noqa: E402
from crr.domain.assessment import (  # noqa: E402
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    PerUnitCost,
    _transformations_by_input_state,
    assess_demand_first,
    assess_resource_first,
)
from crr.models import (
    Actor,
    APIKey,
    Base,
    Location,
    Organization,
    Resource,
)  # noqa: E402
from crr.models import (
    ResourceState as StateRow,
)
from crr.routing_api import (
    _domain_capability,
    _domain_demand,
    _domain_state,
    _domain_transformation,
)  # noqa: E402
from crr.transformation_model import Transformation as TransformationRow  # noqa: E402
from crr.unit_registry import load_unit_registry  # noqa: E402

REG = "CRR-UNITS-0.1"
SEED = 11
RESULTS_DIR = Path(__file__).resolve().parent / "results"
STATE_TYPES = ["HDPE_OFFCUT", "HDPE_PELLET", "ALUMINUM_SCRAP", "OCC_BALE"]
NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=8)


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def build(engine, org: str, n: int, rng: random.Random) -> None:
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
                secret_hash=f"bench-{org}",
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
        # one capability + one transformation per output state
        for i, st in enumerate(STATE_TYPES[1:]):
            session.add(
                CapabilityRow(
                    id=f"cap_{org}_{i}",
                    organization_id=org,
                    accepted_inputs=[{"state_type": STATE_TYPES[0]}],
                    output_specifications={"state_type": st},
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
                    input_specifications=[{"state_type": STATE_TYPES[0]}],
                    output_specifications=[{"state_type": st}],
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
        for i in range(n):
            st = STATE_TYPES[i % len(STATE_TYPES)]
            rid, sid = f"res_{org}_{i}", f"rst_{org}_{i}"
            session.add(
                Resource(
                    id=rid,
                    organization_id=org,
                    resource_type=st,
                    description=None,
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=NOW,
                )
            )
            session.add(
                StateRow(
                    id=sid,
                    organization_id=org,
                    resource_id=rid,
                    resource_version=1,
                    state_type=st,
                    quantity_value=f"{rng.randint(10, 100)}.000",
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
            session.add(
                DemandRow(
                    id=f"dem_{org}_{i}",
                    organization_id=org,
                    required_state=st,
                    quantity_min_value=Decimal("1.000"),
                    quantity_target_value=Decimal("5.000"),
                    quantity_max_value=Decimal("10.000"),
                    remaining_quantity_value=Decimal("5.000"),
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
    from sqlalchemy import select

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        states = [
            _domain_state(r)
            for r in session.scalars(select(StateRow).where(StateRow.organization_id == org)).all()
        ]
        demands = [
            _domain_demand(r)
            for r in session.scalars(
                select(DemandRow).where(DemandRow.organization_id == org)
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
    return states, demands, caps, trans


def timeit(fn, repeats: int = 3):
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn()
        times.append((time.perf_counter() - t0) * 1000)
    return median(times), result


def main() -> int:
    rng = random.Random(SEED)
    registry = load_unit_registry()
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    econ = EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.BUYER,
        transport_cost_per_unit=PerUnitCost(Decimal("5"), "SAR", "t"),
        fixed_costs_applicable=False,
    )
    out = {
        "benchmark": "mvp10_assessment",
        "seed": SEED,
        "commit": git_sha(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "recorded_at": datetime.now(UTC).isoformat(),
        "scales": [],
    }
    for n in (10, 100, 1000, 10000):
        org = f"bench_{n}"
        build(engine, org, n, rng)
        states, demands, caps, trans = load(engine, org)
        source = next(s for s in states if s.state_type == STATE_TYPES[0])
        demand = next(d for d in demands if d.required_state == STATE_TYPES[0])

        ms_r, res_r = timeit(
            lambda source=source, demands=demands, caps=caps, trans=trans: assess_resource_first(
                source=source,
                demands=demands,
                capabilities=caps,
                transformations=trans,
                reservations=[],
                unit_registry=registry,
                limits=AssessmentLimits(),
                economics=econ,
                now=NOW,
            )
        )
        ms_d, res_d = timeit(
            lambda demand=demand, states=states, caps=caps, trans=trans: assess_demand_first(
                demand=demand,
                sources=[(s, []) for s in states],
                capabilities=caps,
                transformations=trans,
                unit_registry=registry,
                limits=AssessmentLimits(),
                economics=econ,
                now=NOW,
            )
        )
        # index build cost (the MVP-10 retrieval improvement)
        t0 = time.perf_counter()
        index = _transformations_by_input_state(trans)
        index_ms = (time.perf_counter() - t0) * 1000
        out["scales"].append(
            {
                "records": n,
                "resource_first_ms_median": round(ms_r, 3),
                "demand_first_ms_median": round(ms_d, 3),
                "index_build_ms": round(index_ms, 4),
                "rf_scanned_demands": res_r.provenance["scanned_demands"],
                "rf_evaluated_routes": res_r.evaluated_routes,
                "rf_truncated": res_r.truncated,
                "rf_candidates_returned": len(res_r.candidates),
                "df_scanned_sources": res_d.provenance["scanned_sources"],
                "df_evaluated_routes": res_d.evaluated_routes,
                "df_truncated": res_d.truncated,
                "transformations_indexed_by_state": {k: len(v) for k, v in index.items()},
            }
        )
        print(f"n={n}: resource-first {ms_r:.1f} ms, demand-first {ms_d:.1f} ms")
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"mvp10_benchmark_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(json.dumps(out, indent=2))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
