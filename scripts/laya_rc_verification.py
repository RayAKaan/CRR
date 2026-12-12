"""MD015 Closure Task 2 — self-contained REAL Laya verification script.

Runs ONLY on a higher-memory machine: it refuses to load weights when
MemTotal < 4 GB (the 1.98 GB agent host OOM-killed every load configuration;
those attempts are stopped and recorded, not repeated).

Interface verified against the pinned SDK (laya 0.6.0, revision
55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851) source in this session — the earlier
smoke command used `options=` which is NOT a valid question key; choice
options are the keys of `criteria`:
  choice: {"type": "choice", "instructions": "...", "criteria": {"HDPE": "...", ...}}
  score:  {"type": "score",  "instructions": "...", "criteria": ["0", "1", "2"]}
  noul:   {"type": "noul",   "instructions": "...",
           "criteria": {"false": "...", "true": "..."}, "labels": {"false": "B", "true": "A"}}
  load(): expected_sha256 is a Dict[path, sha256] — full digests below.

Modes:
  python scripts/laya_rc_verification.py --artifacts-only   # hash/dep checks (safe anywhere)
  python scripts/laya_rc_verification.py                 # full run (needs >= 4 GB RAM)

Writes evidence JSON to benchmarks/results/laya_rc_verification_<utc>.json.
No model qualification is claimed by this script; it records raw evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

REPO = "convaiinnovations/laya"
REVISION = "55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851"
EXPECTED_SHA256 = {
    "model.safetensors": "891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c",
    "tokenizer/tokenizer.json": "6c8aaa9a542084f2457eab775d4eeb51f92a70c0fd9de28d5edb0ddec3c08d30",
}
EXPECTED_SIZES = {
    "model.safetensors": 842_609_210,
    "tokenizer/tokenizer.json": 3_583_228,
}
MIN_MEM_MB_FOR_LOAD = 4096


def mem_total_mb() -> int:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemTotal"):
                return int(line.split()[1]) // 1024
    return 0


def hwm_mb() -> float:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmHWM"):
                return int(line.split()[1]) / 1024
    return -1.0


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_artifacts(hub_cache: Path) -> dict:
    """Full-digest verification of the pinned model + tokenizer from the local snapshot."""
    snap = hub_cache / "models--convaiinnovations--laya" / "snapshots" / REVISION
    out = {"snapshot": str(snap), "checks": {}}
    for rel, want_hash in EXPECTED_SHA256.items():
        p = snap / rel
        if not p.exists():
            # resolve through the symlink
            p = Path(os.path.realpath(p))
        got_size = p.stat().st_size
        got_hash = sha256_file(p)
        out["checks"][rel] = {
            "size_bytes": got_size,
            "expected_size_bytes": EXPECTED_SIZES[rel],
            "size_ok": got_size == EXPECTED_SIZES[rel],
            "sha256": got_hash,
            "sha256_ok": got_hash == want_hash,
        }
    out["all_ok"] = all(c["size_ok"] and c["sha256_ok"] for c in out["checks"].values())
    return out


def verify_deps() -> dict:
    import laya  # noqa: F401
    import safetensors
    import tokenizers
    import torch

    return {
        "laya": getattr(laya, "__version__", "unknown"),
        "laya_expected": "0.6.0",
        "laya_ok": getattr(laya, "__version__", "0.6.0") == "0.6.0",
        "torch": torch.__version__,
        "tokenizers": tokenizers.__version__,
        "safetensors": safetensors.__version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
    }


QUESTIONS = {
    "material_class": {
        "type": "choice",
        "instructions": "Classify the declared material.",
        "criteria": {
            "HDPE": "high-density polyethylene",
            "PET": "polyethylene terephthalate",
            "PP": "polypropylene",
            "LDPE": "low-density polyethylene",
            "mixed": "mixed or unknown polymer",
        },
    },
    "is_clean": {
        "type": "noul",
        "instructions": "Is the material declared clean (no contamination)?",
        "criteria": {"false": "contaminated or unsorted", "true": "declared clean"},
    },
    "quality_score": {
        "type": "score",
        "instructions": "Score the declared quality from 0 (poor) to 4 (excellent).",
        "criteria": ["0", "1", "2", "3", "4"],
    },
}

STATE = "HDPE bottles, clean, baled, 20 t available at the Riyadh plant, MFI 0.4"


def run_full(hub_cache: Path) -> dict:
    import laya
    import torch

    os.environ.setdefault("HF_HUB_CACHE", str(hub_cache))
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    ev: dict = {"started_utc": datetime.now(UTC).isoformat(), "mem_total_mb": mem_total_mb()}

    t0 = time.perf_counter()
    agent = laya.load(
        REPO,
        revision=REVISION,
        expected_sha256=EXPECTED_SHA256,  # Dict[path, sha256] per laya 0.6.0 load()
        vegaml=False,
        device="cpu",
    )
    ev["load_seconds"] = round(time.perf_counter() - t0, 3)
    ev["peak_rss_mb_after_load"] = round(hwm_mb(), 1)

    # --- native choice / noul / score -------------------------------------
    t0 = time.perf_counter()
    native = agent.system_one({"text": STATE}, QUESTIONS)
    ev["native_inference_seconds"] = round(time.perf_counter() - t0, 3)
    ev["peak_rss_mb_after_inference"] = round(hwm_mb(), 1)
    ev["native_answers"] = native.get("answers")
    ev["native_raw_keys"] = sorted(native.keys())
    ev["native_usage"] = native.get("usage")

    # decide() wrapper with details
    det = agent.decide(STATE, questions=QUESTIONS, return_details=True)
    ev["decide_values"] = det.values if hasattr(det, "values") else det

    # --- CRR adapter parity -------------------------------------------------
    from crr.intelligence.adapters.laya import LayaAdapter
    from crr.intelligence.models import ArtifactPin, ModelKind, ModelSpec, ModelStatus
    from crr.intelligence.registries import build_task_registry
    from crr.intelligence.service import IntelligenceService
    from crr.intelligence.tasks import TaskLifecycle

    registry = build_task_registry()
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    pin = ArtifactPin(source_repo=REPO, revision=REVISION, file_digests=dict(EXPECTED_SHA256))
    spec = ModelSpec(
        model_id="laya-classic-english",
        version=1,
        kind=ModelKind.LAYA_CLASSIC_ENGLISH,
        status=ModelStatus.ADMITTED_DEV,
        provider_id="laya-local",
        supported_tasks=frozenset({"material-classification"}),
        languages=frozenset({"en"}),
        artifact=pin,
    )
    adapter = LayaAdapter(spec, registry)
    adapter._agent = agent  # reuse the already-loaded agent (same pinned checkpoint)
    svc = IntelligenceService(tasks=registry, default_provider_key="laya-local")
    svc.register_model_provider("laya-local", adapter)
    env = svc.advise(
        tenant_id="org_verify",
        task_id="material-classification",
        payload={"state_text": STATE},
        provider_key="laya-local",
    )
    ev["crr_adapter"] = {
        "status": env.status,
        "provider_id": env.provider_id,
        "model_revision": env.model_revision,
        "answers": {k: v.__dict__ if hasattr(v, "__dict__") else v for k, v in env.answers.items()},
        "latency_ms": env.latency_ms,
    }
    # direct SDK call with the SAME questions the CRR input carried
    crr_questions = env.provenance.get("questions") or {}
    ev["parity_note"] = (
        "direct system_one above vs CRR adapter envelope; compare answer labels/"
        "probabilities manually in the evidence JSON"
    )
    if crr_questions:
        ev["direct_sdk_same_questions"] = agent.system_one({"text": STATE}, crr_questions).get("answers")

    # --- frozen synthetic dataset eval through the adapter -------------------
    from crr.intelligence.eval import build_synthetic_datasets, run_eval

    ds = build_synthetic_datasets()
    task = registry.get("material-classification", 1)
    ev["eval"] = run_eval(adapter, task, ds["material-classification-synthetic"])

    # --- calibration on held-out predictions --------------------------------
    try:
        from laya.calibrate import fit_temperature_map

        records = []
        split = ds["material-classification-synthetic"]
        for row in split["calibration"] if isinstance(split, dict) and "calibration" in split else []:
            r = agent.system_one({"text": row.get("state", "")}, QUESTIONS)
            records.append(r)
        ev["calibration"] = (
            fit_temperature_map(records, compute_ece=True) if records else "no calibration rows"
        )
    except Exception as exc:  # noqa: BLE001
        ev["calibration"] = f"not run: {type(exc).__name__}: {exc}"

    # --- compatible checkpoint replacement (multilingual subfolder) ----------
    try:
        ml = laya.load(REPO, subfolder="multilingual", revision=REVISION, vegaml=False, device="cpu")
        ev["checkpoint_replacement"] = {
            "multilingual_loaded": True,
            "answers": ml.system_one({"text": STATE}, QUESTIONS).get("answers"),
        }
    except Exception as exc:  # noqa: BLE001
        ev["checkpoint_replacement"] = f"multilingual load failed: {type(exc).__name__}: {exc}"

    # --- deterministic fallback (kill switch) -----------------------------
    svc.kill_switch_tenant("org_verify", "verifier", enabled=False)
    fb = svc.advise(
        tenant_id="org_verify",
        task_id="material-classification",
        payload={"state_text": STATE},
        provider_key="laya-local",
    )
    ev["fallback_after_kill_switch"] = {"status": fb.status, "provider_id": fb.provider_id}
    ev["final_peak_rss_mb"] = round(hwm_mb(), 1)
    return ev


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifacts-only", action="store_true")
    ap.add_argument(
        "--hub-cache",
        default=os.environ.get("HF_HUB_CACHE", str(Path.home() / ".cache" / "hf-laya")),
    )
    args = ap.parse_args()
    hub = Path(args.hub_cache)

    evidence: dict = {
        "script": "scripts/laya_rc_verification.py",
        "utc": datetime.now(UTC).isoformat(),
        "mode": "artifacts-only" if args.artifacts_only else "full",
        "pinned_repo": REPO,
        "pinned_revision": REVISION,
        "expected_sha256_full": EXPECTED_SHA256,
    }
    evidence["artifacts"] = verify_artifacts(hub)
    if args.artifacts_only:
        evidence["mem_total_mb"] = mem_total_mb()
    else:
        # Refuse BEFORE importing torch/laya: weight loading on a <4 GB host
        # OOM-killed every configuration (MD014/MD015 evidence) — do not repeat it.
        evidence["mem_total_mb"] = mem_total_mb()
        if mem_total_mb() < MIN_MEM_MB_FOR_LOAD:
            evidence["refused"] = (
                f"MemTotal {mem_total_mb()} MB < {MIN_MEM_MB_FOR_LOAD} MB minimum; "
                "weight loading refused on this host (OOM history recorded in MD015 docs). "
                "Run on a >= 4 GB machine."
            )
            out = ROOT / "benchmarks" / "results" / f"laya_rc_verification_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(evidence, indent=2, default=str))
            print(json.dumps(evidence, indent=2, default=str)[:2000])
            print(f"\nwritten: {out}")
            return 2
        evidence["deps"] = verify_deps()
        evidence["inference"] = run_full(hub)
    out = ROOT / "benchmarks" / "results" / f"laya_rc_verification_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2, default=str))
    print(json.dumps(evidence, indent=2, default=str)[:3000])
    print(f"\nwritten: {out}")
    return 0 if evidence.get("artifacts", {}).get("all_ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
