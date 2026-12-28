"""P20-10 performance scaling: deterministic CRR operations at 10..100000 records.

Measures indexed retrieval, demand count and bounded Core candidate generation
on SQLite without model calls. Reports median and p95 latency, generation peak
memory, errors, candidate count and truncation.
"""

from __future__ import annotations

import json
from math import ceil
from pathlib import Path
import statistics
import time
import tracemalloc
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import sys

sys.path.insert(0, "src")

from crr.models import Base, Actor, Location, Organization, Resource, ResourceState
from crr.demand_model import Demand
from crr.capability_model import Capability
from crr.transformation_model import Transformation
from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    assess_resource_first,
)
from crr.unit_registry import load_unit_registry

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
REG = "CRR-UNITS-0.1"
SCALES = [10, 100, 1_000, 10_000, 100_000]


def _build(n: int):
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    f = sessionmaker(bind=eng, expire_on_commit=False)
    with f.begin() as s:
        s.add(Organization(id="org_p", name="P", status="ACTIVE", created_at=NOW))
        s.flush()
        s.add(
            Actor(
                id="act_p",
                organization_id="org_p",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        s.add(
            Location(id="loc_p", organization_id="org_p", name="Y", provenance={}, created_at=NOW)
        )
        s.flush()
        for i in range(n):
            rid = f"res_{i:06d}"
            s.add(
                Resource(
                    id=rid,
                    organization_id="org_p",
                    resource_type="HDPE",
                    version=1,
                    created_by="act_p",
                    provenance={},
                    created_at=NOW,
                )
            )
        s.flush()
        for i in range(n):
            s.add(
                ResourceState(
                    id=f"rst_{i:06d}",
                    organization_id="org_p",
                    resource_id=f"res_{i:06d}",
                    resource_version=1,
                    state_type="HDPE_OFFCUT",
                    quantity_value="100.000",
                    unit="t",
                    unit_registry_version=REG,
                    location_id="loc_p",
                    effective_at=NOW,
                    recorded_at=NOW,
                    created_by="act_p",
                    provenance={"source": "perf"},
                    quality={},
                    physical_properties={},
                    predecessor_state_ids=[],
                )
            )
        for i in range(n):
            s.add(
                Demand(
                    id=f"dem_{i:06d}",
                    organization_id="org_p",
                    required_state="HDPE_OFFCUT",
                    quantity_min_value=Decimal("1"),
                    quantity_target_value=Decimal("5"),
                    quantity_max_value=Decimal("10"),
                    remaining_quantity_value=Decimal("10"),
                    unit="t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=NOW - timedelta(hours=1),
                    timing_end=NOW + timedelta(days=30),
                    quality_requirements={},
                    pricing_constraints={"price_per_unit": {"value": "100", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by="act_p",
                    provenance={"source": "perf"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
    return eng, f


def _measure(fn, reps):
    times = []
    errs = 0
    for _ in range(reps):
        t = time.perf_counter()
        try:
            fn()
        except Exception:  # noqa: BLE001
            errs += 1
        times.append((time.perf_counter() - t) * 1000)
    times.sort()
    return {
        "reps": reps,
        "median_ms": round(statistics.median(times), 2),
        "p95_ms": round(times[ceil(len(times) * 0.95) - 1] if len(times) > 1 else times[0], 2),
        "errors": errs,
    }


def main() -> int:
    registry = load_unit_registry()
    results = []
    for n in SCALES:
        eng, f = _build(n)
        with f() as s:
            # 1. indexed resource-state retrieval (page of 50)
            retrieval = _measure(
                lambda: s.scalars(
                    select(ResourceState)
                    .where(ResourceState.organization_id == "org_p")
                    .order_by(ResourceState.id)
                    .limit(50)
                ).all(),
                20,
            )
            # 2. demand count
            demand = _measure(
                lambda: s.scalar(
                    select(func.count())
                    .select_from(Demand)
                    .where(Demand.organization_id == "org_p")
                ),
                20,
            )

            states = s.scalars(
                select(ResourceState).where(ResourceState.organization_id == "org_p").limit(1)
            ).all()
            demands = s.scalars(
                select(Demand).where(Demand.organization_id == "org_p").limit(25)
            ).all()
            caps = s.scalars(select(Capability).limit(10)).all()
            transforms = s.scalars(select(Transformation).limit(10)).all()
            from crr.routing_api import (
                _domain_state,
                _domain_demand,
                _domain_capability,
                _domain_transformation,
            )

            dstate = _domain_state(states[0])
            ddemands = [_domain_demand(d) for d in demands]
            dcaps = [_domain_capability(c) for c in caps]
            dtrans = [_domain_transformation(t) for t in transforms]
            limits = AssessmentLimits(
                max_depth=2,
                max_demands=500,
                max_sources=50,
                max_capabilities=100,
                max_transformations=100,
                max_evaluated_routes=500,
                max_returned=50,
            )
            econ = EconomicAssumptions(currency="SAR", perspective=EconomicPerspectiveChoice.BUYER)
            # 3. Core candidate generation (1 source vs up to 25 demands)
            tracemalloc.start()
            gen = _measure(
                lambda: assess_resource_first(
                    source=dstate,
                    demands=ddemands,
                    capabilities=dcaps,
                    transformations=dtrans,
                    reservations=[],
                    unit_registry=registry,
                    limits=limits,
                    economics=econ,
                    now=NOW,
                ),
                20,
            )
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            out = assess_resource_first(
                source=dstate,
                demands=ddemands,
                capabilities=dcaps,
                transformations=dtrans,
                reservations=[],
                unit_registry=registry,
                limits=limits,
                economics=econ,
                now=NOW,
            )
            gen["candidates_returned"] = len(out.candidates)
            gen["truncated"] = out.truncated
            gen["top_mem_kb"] = round(peak / 1024, 1)

        entry = {
            "records": n,
            "retrieval": retrieval,
            "demand_count_query": demand,
            "core_candidate_generation": gen,
        }
        results.append(entry)
        print(json.dumps(entry), flush=True)
        eng.dispose()

    output = Path("p20_performance_local.json")
    output.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "backend": "SQLite (in-memory, StaticPool)",
                "note": "Synthetic deterministic computation only. No AI inference.",
                "scales": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"written {output}")
    return int(
        any(
            row[k]["errors"]
            for row in results
            for k in ("retrieval", "demand_count_query", "core_candidate_generation")
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
