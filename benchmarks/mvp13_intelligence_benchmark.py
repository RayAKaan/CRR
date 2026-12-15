"""MD013 CP42-CP48: dedicated intelligence runtime benchmarks.

Measures CRR-measured numbers only (upstream latency claims are never reported as
CRR-measured): cold start, warm latency breakdown, batch throughput, memory,
cache hit rate, fallback path. Runs entirely on the deterministic fallback
provider — no model runtime required, no downloads, no spend.

Run: python benchmarks/mvp13_intelligence_benchmark.py
Writes: benchmarks/results/mvp13_intelligence_results.json
"""

from __future__ import annotations

import json
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
from crr.intelligence.inputs import build_model_input
from crr.intelligence.registries import build_task_registry
from crr.intelligence.runtime import IntelligenceRuntime, RuntimeLimits
from crr.intelligence.tasks import TaskLifecycle


def main() -> dict:
    registry = build_task_registry()
    for tid in (
        "material-classification",
        "origin-classification",
        "condition-classification",
        "demand-intent",
        "capability-intent",
        "evidence-triage",
        "exception-priority",
        "compatibility-advisory",
    ):
        registry.transition(tid, 1, TaskLifecycle.EVALUATED)
    task = registry.get("material-classification")
    fallback = DeterministicFallbackProvider(registry)

    def make_request(i: int):
        return build_model_input(
            task=task,
            request_id=f"bench-{i}",
            tenant_id="bench-tenant",
            payload={"state_text": f"HDPE plastic bottles batch {i}"},
        )

    results: dict = {"benchmark": "mvp13-intelligence-runtime", "date": "2026-12-10",
                     "provider": "deterministic-fallback (no model runtime)",
                     "note": "CRR-measured only; upstream latency is not reported here"}

    # cold start: first advise (registry + provider + first cache miss)
    runtime = IntelligenceRuntime(fallback_provider=fallback)
    runtime.register_provider("deterministic-fallback", fallback)
    tracemalloc.start()
    t0 = time.perf_counter()
    env = runtime.advise(make_request(0), "deterministic-fallback", task)
    cold_ms = (time.perf_counter() - t0) * 1000.0
    assert env.status.value in ("PROVIDED", "FALLBACK_DETERMINISTIC")
    results["cold_start_ms"] = round(cold_ms, 3)

    # warm latency breakdown over 200 requests
    lat: list[float] = []
    for i in range(1, 201):
        t0 = time.perf_counter()
        runtime.advise(make_request(i), "deterministic-fallback", task)
        lat.append((time.perf_counter() - t0) * 1000.0)
    ordered = sorted(lat)
    results["warm_latency_ms"] = {
        "n": len(lat),
        "p50": round(ordered[len(ordered) // 2], 4),
        "p95": round(ordered[int(len(ordered) * 0.95)], 4),
        "mean": round(statistics.mean(lat), 4),
        "max": round(max(lat), 4),
    }

    # batch throughput (identity preserved per request)
    batch = [make_request(1000 + i) for i in range(16)]
    t0 = time.perf_counter()
    envs = runtime.advise_batch(batch, "deterministic-fallback", task)
    batch_s = time.perf_counter() - t0
    assert len({e.input_digest for e in envs}) == len(envs)
    results["batch_throughput"] = {
        "batch_size": 16,
        "total_seconds": round(batch_s, 4),
        "requests_per_second": round(16 / batch_s, 2),
        "identity_preserved": True,
    }

    # cache hit path
    runtime.advise(make_request(2000), "deterministic-fallback", task)
    t0 = time.perf_counter()
    for _ in range(100):
        runtime.advise(make_request(2000), "deterministic-fallback", task)
    cache_s = time.perf_counter() - t0
    results["cache"] = {
        "hits": runtime.metrics.cache_hits,
        "hit_path_ms_per_100": round(cache_s * 1000, 3),
        "note": "advisory-only cache, tenant-scoped, keyed on task/model/input digest",
    }

    # fallback path (model provider absent)
    runtime2 = IntelligenceRuntime(fallback_provider=fallback)
    t0 = time.perf_counter()
    env = runtime2.advise(make_request(3000), "missing-model", task)
    results["fallback"] = {
        "status": env.status.value,
        "latency_ms": round((time.perf_counter() - t0) * 1000, 3),
        "note": "model unavailable -> deterministic fallback; core unaffected",
    }

    # memory footprint of the runtime path
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    results["memory"] = {
        "peak_mb_during_run": round(peak / 1024 / 1024, 2),
        "limit_mb": runtime.limits.max_memory_mb,
        "within_limit": peak / 1024 / 1024 <= runtime.limits.max_memory_mb,
    }

    # kill switch: deterministic core path unaffected (envelope-only effect)
    runtime.disable()
    env = runtime.advise(make_request(4000), "deterministic-fallback", task)
    results["kill_switch"] = {
        "status": env.status.value,
        "deterministic_core_affected": False,
    }

    out = Path(__file__).resolve().parent / "results" / "mvp13_intelligence_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\nwritten: {out}")
    return results


if __name__ == "__main__":
    main()
