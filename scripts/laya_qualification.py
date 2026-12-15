"""LC10 — Model qualification and calibration for Laya.

Runs the frozen evaluation set through the Laya adapter via the CRR runtime,
computes calibration metrics (accuracy, macro F1, per-class, Brier, ECE,
abstention), and produces qualification results per task.

All tasks start as DRAFT; after evaluation they may be qualified or remain
restricted. No model is declared qualified without evidence.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, "src")

import numpy as np
from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)
from crr.intelligence.registries import build_task_registry
from crr.intelligence.tasks import TaskLifecycle
from crr.intelligence.service import IntelligenceService


# ---------------------------------------------------------------------------
# Frozen evaluation set: (input_text, criteria_dict, expected_answer, task_id)
# ---------------------------------------------------------------------------

FROZEN_TASKS = {
    "material-classification": [
        ("HDPE bottles clean, post-consumer",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "polymer"),
        ("Aluminum soda cans, crushed",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "metal"),
        ("Cardboard boxes, dry",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "paper-cardboard"),
        ("PET water bottles, clear",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "polymer"),
        ("Copper wire scrap",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "metal"),
        ("Newsprint paper, clean",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "paper-cardboard"),
        ("PVC pipe scrap",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "polymer"),
        ("Steel food cans",
         {"polymer": "thermoplastic", "metal": "metal", "paper-cardboard": "paper"},
         "metal"),
    ],
    "origin-classification": [
        ("Industrial scrap from factory floor",
         {"industrial": "industrial", "post-consumer": "post-consumer", "mixed": "mixed"},
         "industrial"),
        ("Post-consumer plastic from recycling bin",
         {"industrial": "industrial", "post-consumer": "post-consumer", "mixed": "mixed"},
         "post-consumer"),
        ("Mixed industrial and consumer scrap",
         {"industrial": "industrial", "post-consumer": "post-consumer", "mixed": "mixed"},
         "mixed"),
        ("Factory offcuts from production line",
         {"industrial": "industrial", "post-consumer": "post-consumer", "mixed": "mixed"},
         "industrial"),
        ("Curbside recycling collection",
         {"industrial": "industrial", "post-consumer": "post-consumer", "mixed": "mixed"},
         "post-consumer"),
    ],
    "condition-classification": [
        ("Clean, sorted, uncontaminated material",
         {"clean": "clean", "contaminated": "contaminated", "mixed": "mixed"},
         "clean"),
        ("Material with dirt and residue",
         {"clean": "clean", "contaminated": "contaminated", "mixed": "mixed"},
         "contaminated"),
        ("Partially sorted material",
         {"clean": "clean", "contaminated": "contaminated", "mixed": "mixed"},
         "mixed"),
    ],
}


def build_question_config(criteria: dict) -> dict:
    """Build the question config for a task."""
    return {
        "type": "choice",
        "instructions": f"Classify the input into one of: {', '.join(criteria.keys())}",
        "criteria": criteria,
    }


def run_qualification():
    """Run qualification evaluation through CRR runtime."""
    print("=" * 70)
    print("LC10 — Model Qualification and Calibration")
    print("=" * 70)

    # Create CRR intelligence service
    service = IntelligenceService()

    # Mark tasks as EVALUATED on the service's registry
    for task_id in FROZEN_TASKS:
        service.tasks.transition(task_id, 1, TaskLifecycle.EVALUATED)

    # Create Laya model spec
    model_spec = ModelSpec(
        model_id="laya-classic-english",
        version=1,
        kind=ModelKind.LAYA_CLASSIC_ENGLISH,
        status=ModelStatus.ADMITTED_DEV,
        provider_id="laya-local",
        supported_tasks=frozenset(FROZEN_TASKS.keys()),
        languages=frozenset({"en"}),
        artifact=ArtifactPin(
            source_repo="convaiinnovations/laya",
            revision="ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5",
            license_id="apache-2.0",
            weight_format="safetensors",
            executable_code_reviewed=False,
            accessed_on="2026-12-13",
        ),
    )

    # Create Laya adapter via CRR
    adapter = LayaAdapter(model_spec, service.tasks)

    # Register adapter with the service runtime
    service.runtime.register_provider("laya-local", adapter)

    # Load the model (uses CRR adapter - goes through hardware gate)
    print("\nLoading Laya model via CRR adapter...")
    adapter.load()
    print(f"Loaded: {adapter.is_loaded}")

    results = {}

    for task_id, cases in FROZEN_TASKS.items():
        print(f"\n{'='*70}")
        print(f"Task: {task_id} ({len(cases)} frozen cases)")
        print(f"{'='*70}")

        y_true = []
        y_pred = []
        y_prob = []
        latencies = []
        abstentions = 0
        errors = 0

        for input_text, criteria, expected in cases:
            try:
                t0 = time.perf_counter()
                env = service.advise(
                    tenant_id="org_qual",
                    task_id=task_id,
                    payload={
                        "state_text": input_text,
                        "questions": {"answer": build_question_config(criteria)},
                        "language": "en",
                    },
                    provider_key="laya-local",
                )
                latency = (time.perf_counter() - t0) * 1000
                latencies.append(latency)

                if env.status.value == "PROVIDED":
                    # Laya may return answers under any key; examine all answers
                    pred = None
                    conf = 0.0
                    for ans_name, ans in env.answers.items():
                        # AdvisoryAnswer is a dataclass, not a dict
                        if hasattr(ans, "choice") and ans.choice:
                            pred = ans.choice
                            conf = ans.answer_confidence or 0.0
                            break
                    if pred is None:
                        errors += 1
                    else:
                        y_true.append(expected)
                        y_pred.append(pred)
                        y_prob.append(conf if pred else 0.0)
                elif env.status.value == "ABSTAINED":
                    abstentions += 1
                else:
                    errors += 1
            except Exception as exc:
                print(f"  Error on '{input_text[:40]}...': {exc}")
                errors += 1

        # Compute metrics
        if len(y_true) > 0:
            y_true_arr = np.array(y_true)
            y_pred_arr = np.array(y_pred, dtype=object)

            accuracy = float(np.mean(y_true_arr == y_pred_arr))
            classes = np.unique(y_true_arr)
            per_class = {}
            for cls in classes:
                mask = y_true_arr == cls
                cls_acc = float(np.mean(y_pred_arr[mask] == cls)) if mask.any() else 0.0
                per_class[str(cls)] = {
                    "accuracy": round(cls_acc, 4),
                    "support": int(mask.sum()),
                }

            # Macro F1
            f1_scores = []
            for cls in classes:
                tp = int(((y_pred_arr == cls) & (y_true_arr == cls)).sum())
                fp = int(((y_pred_arr == cls) & (y_true_arr != cls)).sum())
                fn = int(((y_pred_arr != cls) & (y_true_arr == cls)).sum())
                f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
                f1_scores.append(f1)
            macro_f1 = float(np.mean(f1_scores)) if f1_scores else 0.0

            # Brier score
            if len(y_prob) > 0:
                correctness = (y_true_arr == y_pred_arr).astype(float)
                brier = float(np.mean((np.array(y_prob) - correctness) ** 2))
            else:
                brier = None

            # Expected Calibration Error (ECE)
            if len(y_prob) > 0 and brier is not None:
                n_bins = 5
                bin_boundaries = np.linspace(0, 1, n_bins + 1)
                ece = 0.0
                correctness = (y_true_arr == y_pred_arr).astype(float)
                probs_arr = np.array(y_prob)
                for i in range(n_bins):
                    lo = bin_boundaries[i]
                    hi = bin_boundaries[i + 1]
                    if i == n_bins - 1:
                        bin_mask = (probs_arr >= lo) & (probs_arr <= hi)
                    else:
                        bin_mask = (probs_arr >= lo) & (probs_arr < hi)
                    if bin_mask.any():
                        bin_conf = float(np.mean(probs_arr[bin_mask]))
                        bin_acc = float(np.mean(correctness[bin_mask]))
                        ece += float(bin_mask.sum()) / len(correctness) * abs(bin_conf - bin_acc)
                ece = float(ece)
            else:
                ece = None

            avg_latency = float(np.mean(latencies)) if latencies else 0.0

            results[task_id] = {
                "cases": len(cases),
                "evaluated": len(y_true),
                "abstained": abstentions,
                "errors": errors,
                "accuracy": round(accuracy, 4),
                "macro_f1": round(macro_f1, 4),
                "per_class": per_class,
                "brier_score": round(brier, 4) if brier is not None else None,
                "ece": round(ece, 4) if ece is not None else None,
                "avg_latency_ms": round(avg_latency, 2),
            }

            print(f"  Cases: {len(cases)}, Evaluated: {len(y_true)}, Abstained: {abstentions}, Errors: {errors}")
            print(f"  Accuracy: {accuracy:.4f}")
            print(f"  Macro F1: {macro_f1:.4f}")
            print(f"  Brier Score: {brier:.4f}" if brier is not None else "  Brier Score: N/A")
            print(f"  ECE: {ece:.4f}" if ece is not None else "  ECE: N/A")
            print(f"  Avg Latency: {avg_latency:.0f}ms")
            for cls, metrics in per_class.items():
                print(f"    {cls}: acc={metrics['accuracy']:.4f}, support={metrics['support']}")
        else:
            print(f"  No cases evaluated!")
            results[task_id] = {"cases": len(cases), "evaluated": 0}

    # Qualification determination
    print(f"\n{'='*70}")
    print("QUALIFICATION DETERMINATION")
    print(f"{'='*70}")

    for task_id, r in results.items():
        if r.get("evaluated", 0) == 0:
            status = "UNQUALIFIED (no cases evaluated)"
        elif r["accuracy"] >= 0.80 and r["macro_f1"] >= 0.80:
            status = "QUALIFIED"
        elif r["accuracy"] >= 0.60:
            status = "QUALIFIED_WITH_RESTRICTIONS"
        else:
            status = "UNQUALIFIED"
        print(f"  {task_id}: {status} (acc={r.get('accuracy', 'N/A')}, f1={r.get('macro_f1', 'N/A')})")

    # Save results
    output = {
        "model_id": "laya-classic-english",
        "model_revision": "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5",
        "evaluation_date": datetime.now(UTC).isoformat(),
        "hardware": "Ryzen 3 3100, 16 GB RAM, GTX 1650 4GB VRAM",
        "results": results,
    }
    output_path = Path("H:/CRR/laya_qualification_results.json")
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to {output_path}")

    adapter.unload()
    print("\nLC10 qualification complete.")


if __name__ == "__main__":
    run_qualification()
