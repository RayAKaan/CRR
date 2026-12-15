"""MD018-FINAL-CLOSURE FC08 — simulation and benchmarks through the application.

Read-only, scope-gated endpoints that run the frozen simulation suite, the
scaling workload, the leak scan and the benchmark arms A–G through the real
application services (not ad-hoc scripts). Repeat-run infrastructure: running
twice must produce byte-identical digests (deterministic, no fabrication).
All data is the synthetic frozen population — labeled, never real-world.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request

from crr.benchmarks import run_benchmark_suite
from crr.simulation_scale import (
    build_frozen_cases,
    generate_population,
    leak_scan,
    population_stats,
    scaling_workload,
    verify_frozen_cases,
)

router = APIRouter()


def _api():
    from crr import api

    return api


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def _envelope(request: Request, data: Any):
    return {"data": data, "request_id": request.headers.get("x-request-id", "")}


@router.get("/v1/simulation/population")
def population(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("simulation:read"))],
):
    pop = generate_population()
    return _envelope(
        request,
        {
            **population_stats(pop),
            "synthetic": True,
            "label": "SYNTHETIC frozen population; not real-world data",
        },
    )


@router.post("/v1/simulation/run")
def run_simulation(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("simulation:run"))],
):
    """Run frozen cases + leak scan + scaling workload through the service layer."""
    pop = generate_population()
    cases = build_frozen_cases(pop)
    v = verify_frozen_cases(cases)
    ls = leak_scan(cases)
    sw = scaling_workload(pop)
    return _envelope(
        request,
        {
            "frozen": {"cases": v["cases"], "passed": v["passed"], "all_passed": v["all_passed"]},
            "leak_scan": {"leak_free": ls["leak_free"], "leaks": ls["leaks"]},
            "scaling": sw,
            "synthetic": True,
            "label": "SYNTHETIC simulation; deterministic; not real-world validation",
        },
    )


@router.post("/v1/benchmarks/run")
def run_benchmarks(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("simulation:run"))],
):
    """Run benchmark arms A–G. Arms needing generative inference are honestly
    BLOCKED/PARTIAL (deterministic variants labeled as such), never full arms."""
    suite = run_benchmark_suite()
    return _envelope(
        request,
        {
            "suite_digest": suite["suite_digest"],
            "results": [
                {
                    "arm": r["arm"],
                    "status": r["status"],
                    "digest": r.get("digest"),
                    "blocked_stage": r.get("blocked_stage", ""),
                    # honest classification: arms without generative inference are
                    # deterministic variants / blocked — never labeled full arms
                    "classification": (
                        "EXECUTED full arm"
                        if r["status"] == "EXECUTED"
                        else "BLOCKED — not executed, no result claimed"
                        if r["status"] == "BLOCKED"
                        else "PARTIAL deterministic variant — generative layer blocked; "
                        "never counted as a full arm"
                    ),
                }
                for r in suite["results"]
            ],
            "synthetic": True,
            "label": "SYNTHETIC benchmark record; deterministic variants never labeled full arms",
        },
    )


@router.post("/v1/benchmarks/repeat")
def repeat_benchmarks(
    request: Request,
    principal: Annotated[Any, Depends(_scope_dependency("simulation:run"))],
):
    """Repeat-run infrastructure: two consecutive suite runs must produce
    byte-identical suite digests, else FAIL (no nondeterminism hidden)."""
    a = run_benchmark_suite()
    b = run_benchmark_suite()
    stable = a["suite_digest"] == b["suite_digest"]
    return _envelope(
        request,
        {
            "run_a": a["suite_digest"],
            "run_b": b["suite_digest"],
            "byte_stable": stable,
            "status": "PASS" if stable else "FAIL",
        },
    )
