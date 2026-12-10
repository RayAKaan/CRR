"""Reproducible MVP-7 assessment benchmark harness.

Builds deterministic synthetic datasets (seeded) at 10 / 100 / 1000 resource
and demand records, then measures resource-first and demand-first assessment
latency end to end, plus evaluation counts and truncation behavior. A
pairwise baseline measures the same facts through repeated /v1/routes/compute
calls for comparison.

Usage:  python benchmarks/mvp7_assessment_benchmark.py
Output: benchmarks/results/mvp7_benchmark_<UTC timestamp>.json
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
from hashlib import sha256
from pathlib import Path
from statistics import median

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.capability_model import Capability
from crr.demand_model import Demand
from crr.models import Actor, APIKey, Base, Location, Organization, Resource, ResourceState
from crr.transformation_model import Transformation

REG = "CRR-UNITS-0.1"
SEED = 7
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def build_dataset(engine, org: str, n: int, rng: random.Random) -> dict[str, list[str]]:
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    now = datetime.now(UTC).replace(microsecond=0)
    state_types = ["HDPE_OFFCUT", "ALUMINUM_SCRAP"]
    with factory.begin() as session:
        session.add(Organization(id=org, name="Benchmark", status="ACTIVE", created_at=now))
        session.add(
            Actor(
                id=f"act_{org}",
                organization_id=org,
                name="Bench",
                role="ORG_ADMIN",
                active=True,
                created_at=now,
            )
        )
        session.add(
            Location(
                id=f"loc_{org}",
                organization_id=org,
                name="Yard",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "BENCH"},
                created_at=now,
            )
        )
        session.add(
            APIKey(
                id=f"key_{org}",
                organization_id=org,
                actor_id=f"act_{org}",
                secret_hash=sha256(b"bench").hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=now,
            )
        )
        state_ids: list[str] = []
        demand_ids: list[str] = []
        for i in range(n):
            st = state_types[i % 2]
            res_id = f"res_{i:05d}"
            state_id = f"rst_{i:05d}"
            dem_id = f"dem_{i:05d}"
            session.add(
                Resource(
                    id=res_id,
                    organization_id=org,
                    resource_type=st,
                    description=None,
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=now,
                )
            )
            qty = Decimal(rng.randrange(1000, 200000)) / Decimal(1000)
            session.add(
                ResourceState(
                    id=state_id,
                    organization_id=org,
                    resource_id=res_id,
                    resource_version=1,
                    state_type=st,
                    quantity_value=qty,
                    unit="t",
                    unit_registry_version=REG,
                    location_id=f"loc_{org}",
                    effective_at=now - timedelta(hours=1),
                    recorded_at=now,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    quality={},
                    physical_properties={},
                    predecessor_state_ids=[],
                )
            )
            dmin = Decimal(rng.randrange(100, 5000)) / Decimal(100)
            session.add(
                Demand(
                    id=dem_id,
                    organization_id=org,
                    required_state=st,
                    quantity_min_value=dmin,
                    quantity_target_value=dmin * 2,
                    quantity_max_value=dmin * 3,
                    remaining_quantity_value=dmin * 2,
                    unit="t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=now - timedelta(hours=1),
                    timing_end=now + timedelta(hours=48),
                    quality_requirements={},
                    pricing_constraints={"price_per_unit": {"value": "100", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=now,
                    updated_at=now,
                )
            )
            state_ids.append(state_id)
            demand_ids.append(dem_id)
        # one capability + one transformation per material family
        for j, st in enumerate(state_types):
            out = "HDPE_PELLET" if st == "HDPE_OFFCUT" else "ALU_INGOT"
            session.add(
                Capability(
                    id=f"cap_{j}",
                    organization_id=org,
                    accepted_inputs=[{"state_type": st}],
                    output_specifications={"state_type": out},
                    transformation_ids=[f"tr_{j}"],
                    capacity_value=Decimal("100000"),
                    unit="t",
                    unit_registry_version=REG,
                    minimum_batch_value=None,
                    location_id=f"loc_{org}",
                    operating_window_start=now - timedelta(hours=2),
                    operating_window_end=now + timedelta(hours=72),
                    processing_cost={"per_input_unit": {"value": "50", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=now,
                    updated_at=now,
                )
            )
            session.add(
                Transformation(
                    id=f"tr_{j}",
                    organization_id=org,
                    input_specifications=[{"state_type": st}],
                    output_specifications=[{"state_type": out}],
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
                    eligible_capability_ids=[f"cap_{j}"],
                    eligible_location_ids=[f"loc_{org}"],
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "BENCH"},
                    created_at=now,
                    updated_at=now,
                )
            )
    return {"states": state_ids, "demands": demand_ids}


def timed(fn, repeats: int = 3):
    samples = []
    result = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = fn()
        samples.append((time.perf_counter() - start) * 1000.0)
    return result, {"median_ms": median(samples), "min_ms": min(samples), "max_ms": max(samples)}


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    report = {
        "benchmark": "mvp7-assessment",
        "commit_sha": git_sha(),
        "seed": SEED,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "started_at": datetime.now(UTC).isoformat(),
        "scenarios": [],
        "baseline_fairness_note": (
            "The pairwise baseline issues up to 25 separate HTTP calls to "
            "/v1/routes/compute (per-request auth, scope, session and routing "
            "overhead each time), so it measures request overhead, not algorithmic "
            "complexity; it is a conservative lower bound, not an equal-workload "
            "comparison. Assessment calls are read-only; routes/compute may persist."
        ),
    }
    # fixed_costs included so economics stay COMPARABLE under the MD008-E PARTIAL
    # rule (an omitted applicable component is now disclosed as PARTIAL, unranked).
    economics = {
        "currency": "SAR",
        "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
        "fixed_costs": [{"label": "handling", "value": "100", "currency": "SAR"}],
    }
    for n in (10, 100, 1000):
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        client = TestClient(create_app(factory))
        ids = build_dataset(engine, f"org_{n}", n, rng)
        headers = {"Authorization": "Bearer bench"}

        (rf, rf_time) = timed(
            lambda client=client, headers=headers, ids=ids: client.post(
                "/v1/assessments/resource",
                headers=headers,
                json={"resource_state_id": ids["states"][0], "economics": economics},
            )
        )
        assert rf.status_code == 200, rf.text
        rf_data = rf.json()["data"]

        (df, df_time) = timed(
            lambda client=client, headers=headers, ids=ids: client.post(
                "/v1/assessments/demand",
                headers=headers,
                json={"demand_id": ids["demands"][0], "economics": economics},
            )
        )
        assert df.status_code == 200, df.text
        df_data = df.json()["data"]

        # Pairwise baseline: same facts via repeated /v1/routes/compute calls.
        def pairwise(client=client, headers=headers, ids=ids, n=n):
            total = 0
            for dem in ids["demands"][: min(n, 25)]:
                response = client.post(
                    "/v1/routes/compute",
                    headers=headers,
                    json={
                        "source_resource_state_id": ids["states"][0],
                        "target_demand_id": dem,
                    },
                )
                total += len(response.json()["data"]["candidates"])
            return total

        (pair_count, pair_time) = timed(pairwise, repeats=1)

        report["scenarios"].append(
            {
                "records": n,
                "resource_first": {
                    "latency": rf_time,
                    "evaluated_routes": rf_data["completeness"]["evaluated_routes"],
                    "returned": rf_data["completeness"]["returned_results"],
                    "truncated": rf_data["completeness"]["truncated"],
                    "ranked": len(rf_data["ranking"]["ordered"]),
                    "blockers": len(rf_data["blockers"]),
                    "records_available": rf_data["provenance"].get(
                        "records_available_for_consideration"
                    ),
                    "records_scanned": rf_data["provenance"].get("records_scanned"),
                },
                "demand_first": {
                    "latency": df_time,
                    "evaluated_routes": df_data["completeness"]["evaluated_routes"],
                    "returned": df_data["completeness"]["returned_results"],
                    "truncated": df_data["completeness"]["truncated"],
                    "ranked": len(df_data["ranking"]["ordered"]),
                    "records_available": df_data["provenance"].get(
                        "records_available_for_consideration"
                    ),
                    "records_scanned": df_data["provenance"].get("records_scanned"),
                },
                "pairwise_baseline_25_pairs": {
                    "candidates": pair_count,
                    "latency": pair_time,
                },
            }
        )
        print(
            f"n={n}: resource-first {rf_time['median_ms']:.1f} ms, "
            f"demand-first {df_time['median_ms']:.1f} ms, "
            f"pairwise25 {pair_time['median_ms']:.1f} ms"
        )

    report["finished_at"] = datetime.now(UTC).isoformat()
    out = RESULTS_DIR / f"mvp7_benchmark_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
    out.write_text(json.dumps(report, indent=2))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
