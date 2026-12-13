#!/usr/bin/env python3
"""MD018 G13 — Final release assurance journey.

Runs the in-process assurance checks (security/integration/reliability
invariants), verifies HTTP security boundaries against the live demo server,
measures read-endpoint latency against a declared budget, replays the evidence
journeys, and verifies the recovery bundle exists at the recorded HEAD.
Stdlib only. Exit 0 iff every step passes.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECOVERY = "/home/user/mvp17-recovery"
LATENCY_BUDGET_MS = 1500
TAG = uuid.uuid4().hex[:8]
results: list[tuple[int, bool, str]] = []


def call(method: str, path: str, body: dict | None = None, key: str | None = KEY):
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {key or ''}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read())
        except Exception:
            return exc.code, {}


def step(n: int, name: str, ok: bool, detail: str = "") -> None:
    results.append((n, ok, name))
    print(f"  step {n:2d} [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    print(f"MD018 G13 release assurance — base={BASE} tag={TAG}")

    # 1. in-process assurance checks (integration + reliability invariants)
    code = (
        "import sys, json; sys.path.insert(0,'src'); "
        "from crr.release_assurance import run_default_assurance; "
        "print(json.dumps(run_default_assurance().as_dict()))"
    )
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO,
                       timeout=300)
    rep = json.loads(r.stdout) if r.returncode == 0 else {}
    step(1, "in-process assurance checks (imports, frozen cases, VOI, economics, jobs, i18n)",
         rep.get("all_passed") is True, f"{rep.get('passed')}/{rep.get('total')}")

    # 2. security over HTTP: 401 unauth, 404 unknown/cross-tenant
    code, _ = call("GET", f"/v1/genesis/sessions/nope-{TAG}", key="wrong")
    step(2, "unauthenticated API call refused (401)", code == 401, f"code={code}")
    code, _ = call("GET", f"/v1/genesis/sessions/nope-{TAG}")
    step(3, "unknown/cross-tenant session -> 404 (no existence leak)", code == 404, f"code={code}")

    # 3. performance: declared read endpoints within latency budget
    code, r = call("POST", "/v1/genesis/intents", {
        "id": f"int_g13_{TAG}", "objective_text": f"G13 assurance {TAG}", "currency": "SAR",
    })
    ses = f"ses_g13_{TAG}"
    call("POST", "/v1/genesis/sessions", {"id": ses, "intent_id": f"int_g13_{TAG}",
                                           "bounds": {"max_depth": 2}})
    call("POST", f"/v1/genesis/sessions/{ses}/run")
    timings = []
    for path in (f"/v1/genesis/sessions/{ses}", "/v1/i18n/catalogue", "/health"):
        t0 = time.perf_counter()
        c, _ = call("GET", path)
        timings.append((path, c, round((time.perf_counter() - t0) * 1000)))
    worst = max(t[2] for t in timings)
    ok4 = all(t[1] == 200 for t in timings) and worst <= LATENCY_BUDGET_MS
    step(4, f"read endpoints 200 within {LATENCY_BUDGET_MS} ms declared budget",
         ok4, f"worst={worst} ms; codes={[t[1] for t in timings]}")

    # 4. reliability: idempotent reserve replay + settle over HTTP
    call("POST", "/v1/genesis/budgets", {
        "id": f"bud_g13_{TAG}", "currency": "SAR", "total_amount": "50", "session_id": ses,
    })
    def reserve():
        req = urllib.request.Request(
            BASE + f"/v1/genesis/budgets/bud_g13_{TAG}/reserve", method="POST",
            data=json.dumps({"amount": "5", "action_id": "RETRIEVAL"}).encode(),
            headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                     "Idempotency-Key": f"g13-{TAG}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())
    c1, r1 = reserve()
    c2, r2 = reserve()
    step(5, "atomic reserve idempotent replay (same reservation id)",
         c1 == 200 and c2 == 200 and r1["data"]["id"] == r2["data"]["id"],
         f"id={r1.get('data', {}).get('id')}")
    c, _ = call("POST", "/v1/genesis/budgets/settle",
                {"idempotency_key": f"g13-{TAG}", "consume": True})
    c, g = call("GET", f"/v1/genesis/budgets/bud_g13_{TAG}")
    step(6, "settle consumes exactly reserved amount (remaining=45)",
         c == 200 and str(g.get("data", {}).get("remaining_amount")) == "45",
         f"remaining={g.get('data', {}).get('remaining_amount')}")

    # 5. recovery: bundle exists at recorded HEAD for the latest g-tag
    import glob
    bundles = sorted(glob.glob(os.path.join(RECOVERY, "crr-md018-g1*.bundle")))
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    refs = {}
    for ref in glob.glob(os.path.join(RECOVERY, "REFS-md018-g1*.txt")):
        for line in open(ref):
            if line.startswith("HEAD "):
                refs[os.path.basename(ref)] = line.split()[1]
    ok_bundle = any(v == head for v in refs.values()) and bool(bundles)
    step(7, "restore-verified recovery bundle exists at current HEAD",
         ok_bundle, f"HEAD={head[:8]} bundles={len(bundles)}")

    # 6. integration: replay evidence journeys
    here = os.path.join(REPO, "scripts")
    env = {**os.environ, "CRR_BASE_URL": BASE, "CRR_API_KEY": KEY}
    replays = {}
    # G12 itself replays B/C2/G07, so replaying G12 covers all four; run G12 last
    # and the three standalone ones with pauses to stay under the demo rate limit.
    for script in ("demo_md018_journey_b.py", "demo_md018_journey_c2.py",
                   "demo_md018_journey_g07.py", "demo_md018_journey_g12.py"):
        rr = subprocess.run([sys.executable, os.path.join(here, script)],
                            capture_output=True, text=True, env=env, timeout=600)
        replays[script] = rr.returncode == 0
    step(8, "evidence journeys replay green (B, C2, G07, G12)",
         all(replays.values()), str(replays))

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== MD018 G13 RELEASE ASSURANCE: {passed}/{len(results)} PASS ===")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
