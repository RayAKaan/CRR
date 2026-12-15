"""R04 - Train, evaluate and persist the investigation-selection policy.

Generates 200 synthetic oracle-supervised scenario groups, splits by group,
selects ridge regularization on the development split, evaluates on the held-out
split against fixed-order and lowest-cost baselines (plus the exact oracle), and
writes a versioned JSON policy artifact. RESEARCH_ONLY; never auto-admitted.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, "src")

from crr.learning_policy import (
    build_artifact, digest, evaluate, fit_ridge, generate_scenario_groups,
    grouped_split,
)

OUT = Path("H:/CRR/learning")
OUT.mkdir(exist_ok=True)

groups = generate_scenario_groups(200, seed=20261215)
split = grouped_split(groups)
train_rows = [r for g in split["train"] for r in g["rows"]]
print(f"groups: total={len(groups)} train={len(split['train'])} "
      f"dev={len(split['dev'])} heldout={len(split['heldout'])} "
      f"train_rows={len(train_rows)}")

# Hyperparameter selection on the development split only
best = None
for lam in (0.001, 0.01, 0.1, 1.0, 10.0):
    model = fit_ridge(train_rows, lam)
    dev = evaluate(model, split["dev"])
    score = dev["learned_regret"]["mean"]
    print(f"  lambda={lam:<6} dev_mean_regret={score:.4f}")
    if best is None or score < best[0]:
        best = (score, lam, model)

dev_score, lam, model = best
held = evaluate(model, split["heldout"])

print("\n=== HELD-OUT EVALUATION ===")
print(f"selected lambda: {lam}")
print(f"learned   regret: mean={held['learned_regret']['mean']:.4f} "
      f"median={held['learned_regret']['median']:.4f} worst={held['learned_regret']['worst']:.4f}")
print(f"fixed     regret: mean={held['fixed_order_regret']['mean']:.4f}")
print(f"low-cost  regret: mean={held['lowest_cost_regret']['mean']:.4f}")
print(f"oracle    regret: mean={held['oracle_policy_regret']['mean']:.4f} (reference ceiling)")
print(f"correct selection rate: {held['correct_selection_rate']:.4f}")
print(f"appropriate stopping: {held['appropriate_stopping_rate']} over {held['stop_scenarios']} stop scenarios")
print(f"expenditure learned={held['expenditure_learned']:.1f} oracle={held['expenditure_oracle']:.1f}")
print(f"mandatory violations: {held['mandatory_constraint_violations']} "
      f"budget violations: {held['budget_violations']}")

artifact = build_artifact(
    model,
    training_config={"algorithm": "ridge", "lambda": lam, "seed": 20261215,
                      "group_count": len(groups), "split_ratios": [0.7, 0.15, 0.15]},
    dataset_digest=digest(groups),
    split_digest=digest({k: [g["group_id"] for g in v] for k, v in split.items()}),
    metrics={"dev": {"lambda": lam, "mean_regret": dev_score}, "heldout": held},
)
path = OUT / "policy_artifact_v1.json"
path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
manifest = {
    "dataset_digest": artifact["dataset_digest"],
    "split_digest": artifact["split_digest"],
    "group_ids": {k: [g["group_id"] for g in v] for k, v in split.items()},
    "artifact": str(path),
}
(OUT / "dataset_manifest_v1.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(f"\npolicy artifact written: {path}")
print(f"admission status: {artifact['admission_status']} (never auto-admitted)")
