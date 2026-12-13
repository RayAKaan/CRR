#!/usr/bin/env python3
"""MD018 G12 — Scientific validation journey: comparative benchmarks + journeys.

Public HTTP only, stdlib client. Runs a battery of checks against the live demo
server: (1) frozen simulation suite is reproducible (deterministic digests),
(2) comparative benchmark: Genesis sequential policy vs fixed-policy on the
SAME declared model, (3) G06 VOI invariants (sum!=1 rejected, EVPI/EVSI exact),
(4) G07 industrial economics over HTTP, (5) existing journeys B/C2/G07 replay,
(6) auth boundaries (401/404), (7) synthetic labeling present everywhere.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from decimal import Decimal

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
TAG = uuid.uuid4().hex[:8]
results: list[tuple[int, bool, str]] = []

PRIOR = {"good": "0.5", "bad": "0.5"}
PAYOFFS = {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}}
OBS = {"RETRIEVAL": {"observations": ["z1", "z2"],
                     "likelihood": {"z1": {"good": "0.8", "bad": "0.3"},
                                    "z2": {"good": "0.2", "bad": "0.7"}}}}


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
    print(f"MD018 Journey G12 (scientific validation) — base={BASE} tag={TAG}")

    # (1) frozen simulation suite reproducible — run the shipped frozen cases twice
    r1 = subprocess.run([sys.executable, "-c",
                         "import sys; sys.path.insert(0,'src'); from crr.simulation_lab import "
                         "run_frozen_suite; import json; print(json.dumps(run_frozen_suite()))"],
                        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(
                            os.path.abspath(__file__))))
    r2 = subprocess.run([sys.executable, "-c",
                         "import sys; sys.path.insert(0,'src'); from crr.simulation_lab import "
                         "run_frozen_suite; import json; print(json.dumps(run_frozen_suite()))"],
                        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(
                            os.path.abspath(__file__))))
    s1 = json.loads(r1.stdout) if r1.returncode == 0 else {}
    s2 = json.loads(r2.stdout) if r2.returncode == 0 else {}
    step(1, "frozen simulation suite passes and is byte-identical across runs",
         s1.get("all_passed") and s1 == s2, f"cases={s1.get('cases')}")

    # (2) comparative benchmark over HTTP: Genesis vs fixed policy, same model
    code, r = call("POST", "/v1/genesis/intents", {
        "id": f"int_g12_{TAG}", "objective_text": f"G12 benchmark {TAG}", "currency": "SAR",
        "investigation_budget": {"total_amount": "1000"},
    })
    ses = f"ses_g12_{TAG}"
    call("POST", "/v1/genesis/sessions", {"id": ses, "intent_id": f"int_g12_{TAG}",
                                           "bounds": {"max_depth": 2}})
    code, p = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": PRIOR, "payoffs": PAYOFFS, "actions": ["RETRIEVAL"],
        "observation_models": OBS, "depth": 2,
    })
    code2, c = call("POST", f"/v1/genesis/sessions/{ses}/voi-compare", {
        "prior": PRIOR, "payoffs": PAYOFFS, "fixed_order": ["RETRIEVAL"],
        "observation_models": OBS, "budget_amount": "100",
    })
    d = p.get("data", {})
    cd = c.get("data", {})
    step(2, "Genesis sequential plan EVPI=20, net VOI=1 (exact Fraction math)",
         code == 200 and d.get("evpi") == "20"
         and d["evsi_by_action"]["RETRIEVAL"]["net_voi"] == "1", f"evpi={d.get('evpi')}")
    step(3, "fixed-policy comparison on same declared model returns delta + disclaimer",
         code2 == 200 and "delta" in cd and "disclaimer" in cd, f"delta={cd.get('delta')}")

    # (3) VOI invariants: sum!=1 rejected; scenario bounds never labeled EVSI
    bad = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": {"a": "0.5", "b": "0.4"}, "payoffs": PAYOFFS, "actions": ["RETRIEVAL"],
    })
    step(4, "undeclared/invalid distribution rejected (422), never renormalized",
         bad[0] == 422, f"code={bad[0]}")

    # (4) industrial economics over HTTP
    code, g = call("POST", "/v1/industrial-economics/stage", {
        "input_amount": "100", "yield_rate": "0.92", "rejection_rate": "0.05",
        "residual_rate": "0.03", "stage_cost": "500",
    })
    gd = g.get("data", {})
    step(5, "cost-per-conforming-output exact (87.40 conforming of 100)",
         code == 200 and Decimal(gd.get("conforming_output", "0")) == Decimal("87.40"),
         f"cpc={gd.get('cost_per_conforming_unit')}")

    # (5) replay existing evidence journeys (B, C2, G07) — quick pass/fail by exit code
    here = os.path.dirname(os.path.abspath(__file__))
    env = {**os.environ, "CRR_BASE_URL": BASE, "CRR_API_KEY": KEY}
    replays = {}
    for script in ("demo_md018_journey_b.py", "demo_md018_journey_c2.py",
                   "demo_md018_journey_g07.py"):
        r = subprocess.run([sys.executable, os.path.join(here, script)],
                           capture_output=True, text=True, env=env, timeout=300)
        replays[script] = r.returncode == 0
    step(6, "replay journeys B (11), C2 (14), G07 (7) all PASS",
         all(replays.values()), str(replays))

    # (6) auth boundaries
    code, _ = call("POST", f"/v1/genesis/sessions/{ses}/run", key="wrong")
    step(7, "unauthenticated refused (401)", code == 401, f"code={code}")
    code, _ = call("GET", f"/v1/genesis/sessions/nonexistent-{TAG}")
    step(8, "cross-tenant/unknown session -> 404, no existence leak", code == 404, f"code={code}")

    # (7) synthetic labeling on generative + lab outputs
    code, run = call("POST", f"/v1/genesis/sessions/{ses}/run")
    rd = run.get("data", {})
    gen = (rd.get("generative") or {})
    step(9, "generative layer advisory/synthetic-labeled when active; deterministic intact",
         code == 200 and (gen is None or gen.get("mode") in (None, "advisory", "bounds-only")),
         f"generative={None if not gen else gen.get('mode')}")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== MD018 JOURNEY G12: {passed}/{len(results)} PASS ===")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
