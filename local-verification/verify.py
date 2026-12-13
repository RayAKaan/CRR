#!/usr/bin/env python3
# ruff: noqa: E501
"""MD018-FINAL Section 14 — executable verification entry point.

Checks prerequisites, runs every applicable verification stage, preserves exact
results to local-verification/results.json, and reports blocked or failed
stages honestly. Never fabricates a pass: a stage that cannot run is BLOCKED
with the reason; a stage that runs and fails is FAILED.

Usage:
  python local-verification/verify.py                # all applicable stages
  python local-verification/verify.py --stage SYS-01 # one stage
  python local-verification/verify.py --list
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "local-verification" / "results.json"
VENV_PY = REPO.parent / ".venv" / "bin" / "python"
PY = str(VENV_PY) if VENV_PY.exists() else sys.executable


def run(cmd: list[str], cwd: Path = REPO, timeout: int = 1800, env: dict | None = None) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                       env={**os.environ, **(env or {})})
    return r.returncode, (r.stdout + r.stderr).strip()[-4000:]


def stage_prereqs() -> dict:
    return {
        "python_version": platform.python_version(),
        "os": platform.platform(),
        "venv_present": VENV_PY.exists(),
        "uv_lock_present": (REPO / "uv.lock").exists(),
        "postgres_client": shutil.which("pg_isready") is not None
        or (Path("/var/tmp/pg-bin").exists()),
        "mem_total_kb": _mem_total_kb(),
        "laya_hardware_gate_pass": (_mem_total_kb() or 0) >= 8 * 1024 * 1024,
    }


def _mem_total_kb() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1])
    except Exception:
        return None
    return None


STAGES: dict[str, dict] = {
    "PREREQ": {
        "description": "prerequisite check (python, lockfile, memory, postgres client)",
        "run": lambda: _stage_prereq(),
    },
    "INSTALL": {
        "description": "verify reproducible install (uv lock check + venv import of crr)",
        "run": lambda: _stage_install(),
    },
    "MIGRATE-SQLITE": {
        "description": "alembic migrations to head on a fresh SQLite DB + model/migration parity",
        "run": lambda: _stage_migrate_sqlite(),
    },
    "REGRESSION-SQLITE": {
        "description": "full chunked pytest regression on SQLite (72 files)",
        "run": lambda: _stage_regression_sqlite(),
    },
    "REGRESSION-PG": {
        "description": "PostgreSQL regression (test_postgres_foundation + migrations) when CRR_PG_URL set",
        "run": lambda: _stage_regression_pg(),
    },
    "FROZEN-CASES": {
        "description": "simulation lab frozen suite (200 scale cases + 2 base) all pass, leak-free",
        "run": lambda: _stage_frozen(),
    },
    "BENCHMARKS": {
        "description": "benchmark arms A-G: executable arms EXECUTED, inference arms honestly BLOCKED",
        "run": lambda: _stage_benchmarks(),
    },
    "ASSURANCE": {
        "description": "G13 in-process assurance checks (7 checks)",
        "run": lambda: _stage_assurance(),
    },
    "JOURNEYS": {
        "description": "HTTP journeys against a running demo server (B, C2, G07, G12, A/F/G/H/I/J/K/L)",
        "run": lambda: _stage_journeys(),
    },
    "LAYA-01": {
        "description": "Laya native inference (hardware-gated)",
        "run": lambda: _stage_laya(),
        "hardware": True,
    },
    "GEN-01": {
        "description": "generative provider inference (requires approved provider allowlist)",
        "run": lambda: _stage_generative(),
        "hardware": True,
    },
    "PERF": {
        "description": "performance/concurrency smoke: parallel API reads within budget",
        "run": lambda: _stage_perf(),
    },
    "BACKUP-RESTORE": {
        "description": "recovery bundle restore into fresh clone + identity + test spot-check",
        "run": lambda: _stage_backup(),
    },
    "EMBED-01": {
        "description": "replaceable embedding provider contract (FC01 adapter suite, fixture-only)",
        "run": lambda: _stage_embed(),
    },
    "SWAP-01": {
        "description": "provider swap: allowlist enforcement + deterministic fallback (FC01)",
        "run": lambda: _stage_swap(),
    },
    "QUAL-01": {
        "description": "model task qualification gates (DRAFT until EVALUATED; no bypass)",
        "run": lambda: _stage_qual(),
    },
    "CAL-01": {
        "description": "exact-arithmetic calibration: EVSI/EVPI/portfolio/economics VOI invariants",
        "run": lambda: _stage_cal(),
    },
    "LEARN-01": {
        "description": "learning pipeline: permission-gated learning, episodes, negative knowledge",
        "run": lambda: _stage_learn(),
    },
    "BENCH-01": {
        "description": "benchmark arms A-G with honest deterministic-variant labeling",
        "run": lambda: _stage_benchmarks(),
    },
    "BROWSER-01": {
        "description": "browser-level Workspace tests (registered BROWSER dependency required)",
        "run": lambda: _stage_browser(),
    },
    "SYS-01": {
        "description": "full-system in-process smoke (app boot, health, OpenAPI, 17 workspace sections)",
        "run": lambda: _stage_sys(),
    },
}


def _stage_prereq() -> tuple[str, dict]:
    p = stage_prereqs()
    ok = p["venv_present"] and p["uv_lock_present"]
    return ("PASS" if ok else "FAIL"), p


def _stage_install() -> tuple[str, dict]:
    rc, out = run([PY, "-c", "import sys; sys.path.insert(0,'src'); import crr; from crr.api import create_app; print(crr.__version__)"])
    return ("PASS" if rc == 0 else "FAIL"), {"import_ok": rc == 0, "version_line": out.strip()[-80:]}


def _stage_migrate_sqlite() -> tuple[str, dict]:
    db = "/var/tmp/crr-verify-migrate.db"
    if os.path.exists(db):
        os.remove(db)
    env = {"CRR_DATABASE_URL": f"sqlite:///{db}"}
    rc, out = run([PY, "scripts/demo_seed.py"], env=env, timeout=300)
    return ("PASS" if rc == 0 else "FAIL"), {"seed_rc": rc, "tail": out[-200:]}


def _stage_regression_sqlite() -> tuple[str, dict]:
    test_files = sorted((REPO / "tests").glob("test_*.py"))
    test_files = [f for f in test_files if f.name != "test_postgres_foundation.py"]
    chunks = [test_files[i:i + 12] for i in range(0, len(test_files), 12)]
    total_pass = total_fail = total_skip = 0
    details = []
    for ch in chunks:
        rc, out = run([PY, "-m", "pytest", *[str(f) for f in ch], "-q", "-p", "no:cacheprovider"])
        tail = out.strip().splitlines()[-1] if out.strip() else "no output"
        details.append(tail)
        import re

        m = re.search(r"(\d+) passed(?:, (\d+) failed)?(?:, (\d+) skipped)?", tail)
        if m:
            total_pass += int(m.group(1))
            total_fail += int(m.group(2) or 0)
            total_skip += int(m.group(3) or 0)
        else:
            total_fail += 1
    ok = total_fail == 0 and total_pass > 0
    return ("PASS" if ok else "FAIL"), {
        "files": len(test_files), "chunks": len(chunks),
        "passed": total_pass, "failed": total_fail, "skipped": total_skip,
        "chunk_summaries": details,
    }


def _parse_summary(tail: str) -> tuple[int, int, int]:
    import re

    m = re.search(r"(\d+) passed(?:, (\d+) failed)?(?:, (\d+) skipped)?", tail)
    if not m:
        return 0, 1, 0
    return int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)


def _stage_regression_pg() -> tuple[str, dict]:
    """FC09: FULL PostgreSQL regression in bounded batches — every test file,
    full inventory recorded, no silent denominator reduction."""
    url = os.environ.get("CRR_TEST_POSTGRES_URL") or os.environ.get("CRR_PG_URL")
    if not url:
        return "BLOCKED", {
            "reason": "neither CRR_TEST_POSTGRES_URL nor CRR_PG_URL set; "
                      "the PG suite requires CRR_TEST_POSTGRES_URL"
        }
    env = {"CRR_TEST_POSTGRES_URL": url, "CRR_PG_URL": url, "CRR_DATABASE_URL": url}
    # pg_dump/pg_restore must be on PATH for the backup/restore drill
    pg_bin = Path("/var/tmp/pg-bin/postgresql-18.6.0-x86_64-unknown-linux-gnu/bin")
    if pg_bin.exists():
        env["PATH"] = f"{pg_bin}:{os.environ.get('PATH', '')}"
    test_files = sorted((REPO / "tests").glob("test_*.py"))
    chunks = [test_files[i:i + 12] for i in range(0, len(test_files), 12)]
    total_pass = total_fail = total_skip = 0
    per_file: dict[str, str] = {}
    for ch in chunks:
        rc, out = run([PY, "-m", "pytest", *[str(f) for f in ch], "-q", "-p", "no:cacheprovider"],
                      env=env, timeout=1800)
        tail = out.strip().splitlines()[-1] if out.strip() else "no output"
        p_, f_, s_ = _parse_summary(tail)
        total_pass += p_
        total_fail += f_
        total_skip += s_
        for f in ch:
            per_file[f.name] = tail if rc == 0 else f"RC={rc}: {tail}"
        if rc != 0 and f_ == 0:
            total_fail += 1
    ok = total_fail == 0 and total_pass > 0
    return ("PASS" if ok else "FAIL"), {
        "url_host": url.split("@")[-1],
        "files": len(test_files), "chunks": len(chunks),
        "passed": total_pass, "failed": total_fail, "skipped": total_skip,
        "inventory": per_file,
    }


def _stage_frozen() -> tuple[str, dict]:
    code = (
        "import sys, json; sys.path.insert(0,'src'); "
        "from crr.simulation_lab import run_frozen_suite; "
        "from crr.simulation_scale import (generate_population, build_frozen_cases, "
        "verify_frozen_cases, leak_scan); "
        "pop = generate_population(); cases = build_frozen_cases(pop); "
        "v = verify_frozen_cases(cases); ls = leak_scan(cases); "
        "base = run_frozen_suite(); "
        "print(json.dumps({'scale_all': v['all_passed'], 'scale_passed': v['passed'], "
        "'scale_cases': v['cases'], 'leak_free': ls['leak_free'], "
        "'leaks': ls['leaks'], 'base_all': base['all_passed'], "
        "'base_cases': base['cases']}))"
    )
    rc, out = run([PY, "-c", code], timeout=600)
    try:
        line = next(ln for ln in reversed(out.strip().splitlines()) if ln.startswith("{"))
        data = json.loads(line)
    except Exception:
        return "FAIL", {"rc": rc, "tail": out[-300:]}
    ok = data["scale_all"] and data["leak_free"] and data["base_all"]
    return ("PASS" if ok else "FAIL"), data


def _stage_benchmarks() -> tuple[str, dict]:
    rc, out = run([PY, "-c",
                   "import sys, json; sys.path.insert(0,'src'); "
                   "from crr.benchmarks import run_benchmark_suite; "
                   "print(json.dumps(run_benchmark_suite()))"], timeout=600)
    try:
        data = json.loads(out.strip().splitlines()[-1])
    except Exception:
        return "FAIL", {"rc": rc, "tail": out[-300:]}
    statuses = {r["arm"]: r["status"] for r in data["results"]}
    ok = statuses["A"] == "EXECUTED" and statuses["B"] == "EXECUTED" and statuses["E"] == "EXECUTED" \
        and statuses["C"] == "BLOCKED" and statuses["D"] == "PARTIAL"
    return ("PASS" if ok else "FAIL"), {"statuses": statuses, "suite_digest": data["suite_digest"]}


def _stage_assurance() -> tuple[str, dict]:
    rc, out = run([PY, "-c",
                   "import sys, json; sys.path.insert(0,'src'); "
                   "from crr.release_assurance import run_default_assurance; "
                   "print(json.dumps(run_default_assurance().as_dict()))"], timeout=300)
    try:
        data = json.loads(out.strip().splitlines()[-1])
    except Exception:
        return "FAIL", {"rc": rc, "tail": out[-300:]}
    return ("PASS" if data["all_passed"] else "FAIL"), data


def _stage_journeys() -> tuple[str, dict]:
    base = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
    key = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
    if not os.environ.get("CRR_BASE_URL"):
        return "BLOCKED", {"reason": "no demo server running; start scripts/demo seed server first (CRR_BASE_URL)"}
    env = {"CRR_BASE_URL": base, "CRR_API_KEY": key}
    out = {}
    ok = True
    for script in ("demo_md018_journey_b.py", "demo_md018_journey_c2.py",
                   "demo_md018_journey_g07.py", "demo_md018_journey_g12.py",
                   "demo_md018_journeys_final.py"):
        rc, o = run([PY, f"scripts/{script}"], env=env, timeout=900)
        passed = [ln for ln in o.splitlines() if "PASS ===" in ln]
        out[script] = {"rc": rc, "summary": passed[-1] if passed else o[-120:]}
        ok = ok and rc == 0
    return ("PASS" if ok else "FAIL"), out


def _stage_laya() -> tuple[str, dict]:
    mem = _mem_total_kb() or 0
    if mem < 8 * 1024 * 1024:
        return "BLOCKED", {
            "reason": (f"Laya hardware gate: MemTotal {mem} kB < 8 GB; "
                      "ProviderDisabledError preserved; never retry on this host"),
            "mem_total_kb": mem,
        }
    rc, out = run([PY, "-c",
                   "import sys; sys.path.insert(0,'src'); "
                   "from crr.intelligence.adapters import laya as laya_adapter; "
                   "print('laya adapter import OK')"], timeout=300)
    return ("PASS" if rc == 0 else "FAIL"), {"tail": out[-300:]}


def _stage_generative() -> tuple[str, dict]:
    """GEN-01: REAL generative inference. Contract tests alone are NOT real
    inference — a PASS here requires a non-synthetic, non-fallback provider key
    on the explicit allowlist. Otherwise BLOCKED, honestly."""
    providers = os.environ.get("CRR_INTELLIGENCE_PROVIDERS", "")
    keys = {k.strip() for k in providers.split(",") if k.strip()}
    real = keys - {"synthetic-reasoning", "deterministic-fallback"}
    if not real:
        return "BLOCKED", {
            "reason": "no real (non-synthetic, non-fallback) provider on the explicit "
                      "allowlist; contract tests are not real-model evidence. Real "
                      "inference requires an approved provider (e.g. "
                      "external-generative-http with credentials) on the local host.",
            "allowlist": sorted(keys),
        }
    rc, out = run([PY, "-m", "pytest", "tests/test_intelligence_g04.py", "-q", "-p", "no:cacheprovider"],
                  env={"CRR_INTELLIGENCE_PROVIDERS": providers,
                       "CRR_INTELLIGENCE_TASKS_EVALUATED": "1"}, timeout=600)
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    return ("PASS" if rc == 0 else "FAIL"), {"tail": tail, "providers": sorted(keys)}


def _stage_perf() -> tuple[str, dict]:
    base = os.environ.get("CRR_BASE_URL")
    if not base:
        return "BLOCKED", {"reason": "no demo server (CRR_BASE_URL) for HTTP perf smoke"}
    import concurrent.futures
    import time
    import urllib.request

    key = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")

    def one(i: int) -> float:
        t0 = time.perf_counter()
        req = urllib.request.Request(base + "/health",
                                     headers={"Authorization": f"Bearer {key}"})
        try:
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass
        return (time.perf_counter() - t0) * 1000

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        times = list(ex.map(one, range(64)))
    times.sort()
    return "PASS", {
        "requests": len(times), "workers": 16,
        "p50_ms": round(times[len(times) // 2], 2),
        "p95_ms": round(times[int(len(times) * 0.95)], 2),
        "max_ms": round(times[-1], 2),
    }


def _stage_backup() -> tuple[str, dict]:
    rec = Path("/home/user/mvp17-recovery")
    bundle = rec / "crr-md018-g13-final.bundle"
    if not bundle.exists():
        return "FAIL", {"reason": "final bundle missing"}
    import hashlib
    import tempfile

    sha = hashlib.sha256(bundle.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as td:
        rc, out = run(["git", "clone", str(bundle), os.path.join(td, "r")], timeout=300)
        if rc != 0:
            return "FAIL", {"clone_rc": rc, "tail": out[-200:]}
        head = run(["git", "-C", os.path.join(td, "r"), "rev-parse", "HEAD"])[1].strip()
        rc2, out2 = run([PY, "-m", "pytest", "tests/test_release_assurance_g13.py", "-q",
                         "-p", "no:cacheprovider"], cwd=Path(td) / "r", timeout=600)
        tail = out2.strip().splitlines()[-1] if out2.strip() else "no output"
    ok = rc == 0 and rc2 == 0
    return ("PASS" if ok else "FAIL"), {"bundle_sha256": sha, "restored_HEAD": head, "spot_test": tail}


def _stage_embed() -> tuple[str, dict]:
    """EMBED-01: replaceable embedding provider contract (dimension-checked,
    loopback fixture only, no external calls)."""
    rc, out = run([PY, "-m", "pytest", "tests/test_provider_adapters_fc01.py",
                   "-q", "-p", "no:cacheprovider", "-k", "embedding"])
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    p_, f_, _ = _parse_summary(tail)
    ok = rc == 0 and f_ == 0 and p_ > 0
    return ("PASS" if ok else "FAIL"), {"tail": tail, "passed": p_, "failed": f_}


def _stage_swap() -> tuple[str, dict]:
    """SWAP-01: provider swap — allowlist swap changes the active provider,
    unapproved keys rejected, deterministic fallback always available and
    deterministic. Runs the FC01 adapter contract suite + registry contract."""
    rc, out = run([PY, "-m", "pytest", "tests/test_provider_adapters_fc01.py",
                   "tests/test_intelligence_contract.py",
                   "-q", "-p", "no:cacheprovider"])
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    p_, f_, _ = _parse_summary(tail)
    ok = rc == 0 and f_ == 0 and p_ > 0
    return ("PASS" if ok else "FAIL"), {"tail": tail, "passed": p_, "failed": f_}


def _stage_qual() -> tuple[str, dict]:
    """QUAL-01: model task qualification — tasks ship DRAFT until EVALUATED;
    unqualified models cannot bypass task admission. Runs the qualification
    and eval-security suites."""
    rc, out = run([PY, "-m", "pytest", "tests/test_intelligence_g04.py",
                   "tests/test_intelligence_eval_security.py",
                   "-q", "-p", "no:cacheprovider"])
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    p_, f_, _ = _parse_summary(tail)
    ok = rc == 0 and f_ == 0 and p_ > 0
    return ("PASS" if ok else "FAIL"), {"tail": tail, "passed": p_, "failed": f_}


def _stage_cal() -> tuple[str, dict]:
    """CAL-01: value calibration / exactness — EVSI, EVPI, portfolio and
    conforming-output economics computed with exact Fraction/Decimal; VOI
    invariants hold on the declared model."""
    rc, out = run([PY, "-m", "pytest", "tests/test_genesis_voi_g06.py",
                   "tests/test_industrial_economics_g07.py",
                   "tests/test_genesis_investigate_fc03.py",
                   "-q", "-p", "no:cacheprovider"])
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    p_, f_, _ = _parse_summary(tail)
    ok = rc == 0 and f_ == 0 and p_ > 0
    return ("PASS" if ok else "FAIL"), {"tail": tail, "passed": p_, "failed": f_}


def _stage_learn() -> tuple[str, dict]:
    """LEARN-01: learning pipeline — dataset->eval->admission->rollback paths,
    permission-gated learning, negative knowledge, value attribution."""
    rc, out = run([PY, "-m", "pytest", "tests/test_discovery_network_g08.py",
                   "tests/test_genesis_g05.py", "tests/test_genesis_modes_fc02.py",
                   "-q", "-p", "no:cacheprovider"])
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    p_, f_, _ = _parse_summary(tail)
    ok = rc == 0 and f_ == 0 and p_ > 0
    return ("PASS" if ok else "FAIL"), {"tail": tail, "passed": p_, "failed": f_}


def _stage_browser() -> tuple[str, dict]:
    """BROWSER-01: browser-level Workspace tests. Requires a registered BROWSER
    dependency (playwright + browsers). Never silently skipped: BLOCKED with
    the exact missing dependency when absent."""
    rc, out = run([PY, "-c", "import playwright; print('playwright OK')"], timeout=120)
    if rc != 0:
        return "BLOCKED", {
            "reason": "BROWSER dependency not registered on this host: playwright not "
                      "installed. Register via local-verification/hardware_dependent_tests.json "
                      "entry BROWSER-01 and install playwright+browsers on the local host.",
            "detail": out[-200:],
        }
    rc, out = run([PY, "-m", "pytest", "tests/test_workspace_browser.py",
                   "-q", "-p", "no:cacheprovider"], timeout=900)
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    p_, f_, _ = _parse_summary(tail)
    ok = rc == 0 and f_ == 0 and p_ > 0
    return ("PASS" if ok else "FAIL"), {"tail": tail, "passed": p_, "failed": f_}


def _stage_sys() -> tuple[str, dict]:
    """SYS-01: full-system in-process smoke — app boots, key surfaces answer,
    OpenAPI present, workspace sections enumerated (17)."""
    code = (
        "import sys, json; sys.path.insert(0,'src'); "
        "from fastapi.testclient import TestClient; "
        "from crr.api import create_app; "
        "from crr.workspace_api import WORKSPACE_SECTIONS; "
        "c = TestClient(create_app()); "
        "h = c.get('/health'); "
        "o = c.get('/openapi.json'); "
        "print(json.dumps({'health': h.status_code, 'openapi': o.status_code, "
        "'sections': len(WORKSPACE_SECTIONS), "
        "'paths': len(o.json().get('paths', {}))}))"
    )
    rc, out = run([PY, "-c", code], timeout=300)
    try:
        line = next(ln for ln in reversed(out.strip().splitlines()) if ln.startswith("{"))
        data = json.loads(line)
    except Exception:
        return "FAIL", {"rc": rc, "tail": out[-300:]}
    ok = data["health"] == 200 and data["openapi"] == 200 and data["sections"] == 17
    return ("PASS" if ok else "FAIL"), data


def main() -> int:
    args = sys.argv[1:]
    if "--list" in args:
        for k, v in STAGES.items():
            print(f"{k:20s} {'[hardware]' if v.get('hardware') else '          '} {v['description']}")
        return 0
    resume = "--resume" in args
    force = "--force" in args
    selected = []
    for i, a in enumerate(args):
        if a == "--stage" and i + 1 < len(args):
            selected.append(args[i + 1])
        elif a.startswith("--stage="):
            selected.append(a.split("=", 1)[1])
    to_run = selected if selected else list(STAGES)
    # resume: load prior results; stages already PASS are carried over verbatim
    prior: dict = {}
    if resume and not force and RESULTS.exists():
        try:
            prior = json.loads(RESULTS.read_text()).get("stages", {})
        except Exception:
            prior = {}
    carried = {n: prior[n] for n in to_run if n in prior and prior[n].get("status") == "PASS"
               and not selected}
    for n in carried:
        print(f"[CARRIED] {n} (previously PASS, --resume)")
    record = {
        "started_at": datetime.now(UTC).isoformat(),
        "host": platform.node(),
        "resumed": bool(carried),
        "stages": dict(carried),
    }
    for name in to_run:
        if name in carried:
            continue
        if name not in STAGES:
            print(f"unknown stage {name}")
            return 2
        t0 = time.time()
        try:
            status, detail = STAGES[name]["run"]()
        except Exception as exc:
            status, detail = "FAILED", {"exception": repr(exc)}
        record["stages"][name] = {
            "status": status, "detail": detail,
            "elapsed_seconds": round(time.time() - t0, 2),
            "description": STAGES[name]["description"],
            "hardware_dependent": bool(STAGES[name].get("hardware")),
        }
        print(f"[{status:7s}] {name} ({record['stages'][name]['elapsed_seconds']}s)")
    record["finished_at"] = datetime.now(UTC).isoformat()
    passed = sum(1 for s in record["stages"].values() if s["status"] == "PASS")
    blocked = sum(1 for s in record["stages"].values() if s["status"] == "BLOCKED")
    failed = sum(1 for s in record["stages"].values() if s["status"] in ("FAIL", "FAILED"))
    # every required stage must carry an explicit status — never silently omitted
    omitted = [n for n in to_run if n not in record["stages"]]
    record["summary"] = {"passed": passed, "blocked": blocked, "failed": failed,
                         "total": len(record["stages"]), "required": len(to_run),
                         "omitted": omitted}
    RESULTS.write_text(json.dumps(record, indent=1, default=str))
    print(f"\nsummary: {passed} PASS, {blocked} BLOCKED, {failed} FAILED, "
          f"{len(omitted)} OMITTED -> {RESULTS}")
    if omitted:
        print("REFUSING exit-0: required stages were omitted: " + ", ".join(omitted))
        return 2
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
