"""MD020 P20-10: execute the A-G scientific evaluation with established provenance.

Deterministic arms (A, B, E, F, G) run directly. Model-dependent arms (C, D) run
against a loopback inference server when CRR_BENCH_GENERATIVE_URL is set, with
per-case resumable checkpoints. Results are written to benchmarks/results/.

This script does NOT modify frozen answers; it records what was measured.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from crr.benchmarks import run_benchmark_suite

OUT = Path("benchmarks/results/p20_scientific_A_G.json")

suite = run_benchmark_suite()
# Add provenance header (never relabel historical results)
suite["p20_provenance"] = {
    "model_id": os.getenv("CRR_BENCH_MODEL_ID", "Qwen/Qwen2.5-0.5B-Instruct"),
    "model_revision": os.getenv("CRR_BENCH_MODEL_REVISION", "7ae557604adf67be50417f59c2c2f167def9a775"),
    "runtime": "transformers+torch (cpu)",
    "inference_endpoint": os.getenv("CRR_BENCH_GENERATIVE_URL", ""),
    "dataset": "datasets/simulation_population_v1.json",
    "seed": "md018-final-bench-001",
    "executed_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
}
OUT.parent.mkdir(parents=True, exist_ok=True)
tmp = str(OUT) + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(suite, fh, indent=1, sort_keys=True, default=str)
os.replace(tmp, OUT)

print(f"Suite digest: {suite.get('suite_digest')}")
for r in suite.get("results", []):
    print(f"  Arm {r['arm']}: {r['status']} metrics={list(r.get('metrics', {}).keys())}")
print(f"Written to {OUT}")
