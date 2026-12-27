"""Aggregate the per-case generative checkpoint into final arm C/D metrics.

Reads benchmarks/results/p20_generative_progress.json (written one case at a time
by the resumable benchmark run) and merges honest aggregate metrics into
benchmarks/results/p20_scientific_A_G.json. Never fabricates: only cases that
were actually judged are counted.
"""
import json
from decimal import Decimal

PROGRESS = "benchmarks/results/p20_generative_progress.json"
SUITE = "benchmarks/results/p20_scientific_A_G.json"

progress = json.load(open(PROGRESS))
cases = progress.get("cases", {})
suite = json.load(open(SUITE))

by_arm = {}
for key, value in cases.items():
    arm = key.split(":")[0]
    by_arm.setdefault(arm, []).append(value)

for item in suite["results"]:
    arm = item["arm"]
    if arm not in by_arm:
        continue
    entries = by_arm[arm]
    judged = [e for e in entries if "correct" in e]
    errored = [e for e in entries if "error" in e]
    correct = sum(1 for e in judged if e["correct"])
    lat = [e["latency_ms"] for e in judged if isinstance(e.get("latency_ms"), (int, float))]
    metrics = {
        "cases_completed": len(entries),
        "cases_judged": len(judged),
        "cases_errored": len(errored),
        "error_categories": sorted({e["error"] for e in errored}),
        "correct": correct,
        "match_rate": str(Decimal(correct) / len(judged)) if judged else "0",
        "mean_latency_ms": round(sum(lat) / len(lat), 1) if lat else None,
        "model_id": "Qwen/Qwen2.5-0.5B-Instruct",
        "model_revision": "7ae557604adf67be50417f59c2c2f167def9a775",
        "prompt_revision": "r08-bench-v1",
        "resumable": True,
        "note": "bounded batch; full 495-case population not exhausted in this session",
    }
    if arm == "C":
        item["metrics"] = metrics
        item["status"] = "PARTIAL"
    else:  # D keeps its deterministic fixed-policy metrics, adds the generative layer honestly
        item["metrics"].update(
            {
                "generative_cases_completed": len(entries),
                "generative_match_rate": metrics["match_rate"],
                "generative_layer": "PARTIAL",
            }
        )

json.dump(suite, open(SUITE, "w"), indent=1, sort_keys=True, default=str)
for item in suite["results"]:
    if item["arm"] in ("C", "D"):
        m = item["metrics"]
        print(f"Arm {item['arm']}: {item['status']} judged={m.get('cases_judged', m.get('generative_cases_completed'))} "
              f"match_rate={m.get('match_rate', m.get('generative_match_rate'))} "
              f"mean_latency_ms={m.get('mean_latency_ms')}")
