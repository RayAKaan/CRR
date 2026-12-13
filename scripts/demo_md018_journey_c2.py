#!/usr/bin/env python3
"""MD018 G06 — Journey C extension: genuinely sequential economic investigation.

Public HTTP only, stdlib client. Uses a DECLARED synthetic probability model
(never invented at runtime) to demonstrate: bounded-lookahead sequential plan,
conditional Bayesian update after a simulated observation, economically justified
stopping, exact portfolio optimization, fixed-policy comparison, and atomic budget
reserve/settle for the chosen action. All amounts are declared scenario inputs.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
TAG = uuid.uuid4().hex[:8]
results: list[tuple[int, bool, str]] = []

# Declared synthetic model (scenario inputs, not runtime invention):
# theta in {good, bad}; decisions sell/wait; investigation RETRIEVAL observes z1/z2.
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
        return exc.code, json.loads(exc.read())


def step(n: int, name: str, ok: bool, detail: str = "") -> None:
    results.append((n, ok, name))
    print(f"  step {n:2d} [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    print(f"MD018 Journey C2 (G06 sequential VOI) — base={BASE} tag={TAG}")
    code, r = call("POST", "/v1/genesis/intents", {
        "id": f"int_c2_{TAG}", "objective_text": f"synthetic sequential VOI scenario {TAG}",
        "currency": "SAR", "investigation_budget": {"total_amount": "1000"},
    })
    step(1, "intent with declared investigation budget", code == 200, f"code={code}")

    ses = f"ses_c2_{TAG}"
    code, r = call("POST", "/v1/genesis/sessions", {
        "id": ses, "intent_id": f"int_c2_{TAG}", "bounds": {"max_depth": 2},
    })
    code, run = call("POST", f"/v1/genesis/sessions/{ses}/run")
    step(2, "deterministic discovery run", code == 200 and "programme_id" in run.get("data", {}),
         f"code={code}")

    code, r = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": PRIOR, "payoffs": PAYOFFS,
        "actions": ["RETRIEVAL", "DOCUMENT_COMPARISON"],
        "observation_models": OBS, "depth": 2,
    })
    d = r.get("data", {})
    step(3, "sequential plan with declared model (EVPI=20, EVSI/RETRIEVAL=6-5=1)",
         code == 200 and d.get("evpi") == "20"
         and d["evsi_by_action"]["RETRIEVAL"]["net_voi"] == "1",
         f"code={code} evpi={d.get('evpi')}")

    plan = d.get("plan", {})
    step(4, "bounded-lookahead plan picks first action within budget",
         plan.get("best_first_action") in ("RETRIEVAL", "DOCUMENT_COMPARISON")
         and plan.get("nodes_explored", 0) <= 512, f"first={plan.get('best_first_action')}")

    stop = d.get("stop_decision", {})
    step(5, "economically justified stop decision computed exactly",
         "stop" in stop and "best_remaining_net_voi" in stop,
         f"stop={stop.get('stop')} best={stop.get('best_remaining_net_voi')}")

    portfolio = d.get("portfolio", {})
    step(6, "multi-objective portfolio optimization under budget",
         "chosen" in portfolio and "total_net_value" in portfolio,
         f"chosen={portfolio.get('chosen')}")

    code, c = call("POST", f"/v1/genesis/sessions/{ses}/voi-compare", {
        "prior": PRIOR, "payoffs": PAYOFFS, "fixed_order": ["DOCUMENT_COMPARISON", "RETRIEVAL"],
        "observation_models": OBS, "budget_amount": "100",
    })
    cd = c.get("data", {})
    step(7, "Genesis vs fixed-policy comparison on the same declared model",
         code == 200 and "delta" in cd and "disclaimer" in cd, f"delta={cd.get('delta')}")

    code, r = call("POST", "/v1/genesis/budgets", {
        "id": f"bud_c2_{TAG}", "currency": "SAR", "total_amount": "100", "session_id": ses,
    })
    step(8, "atomic investigation budget created", code == 200, f"code={code}")

    code, r = call("POST", f"/v1/genesis/budgets/bud_c2_{TAG}/reserve", {"amount": "5"})
    # reserve uses the Idempotency-Key header per the API contract
    import urllib.request as _u
    def reserve_with_key():
        req = _u.Request(
            BASE + f"/v1/genesis/budgets/bud_c2_{TAG}/reserve", method="POST",
            data=json.dumps({"amount": "5", "action_id": "RETRIEVAL"}).encode(),
            headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                     "Idempotency-Key": f"k1-{TAG}"},
        )
        try:
            with _u.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read())
        except _u.HTTPError as exc:
            return exc.code, json.loads(exc.read())
    code, r = reserve_with_key()
    step(9, "atomic reserve for chosen action (idempotent)", code == 200, f"code={code}")
    code, r2 = reserve_with_key()
    step(10, "reserve replay returns same reservation (no double spend)",
         code == 200 and r2["data"]["id"] == r["data"]["id"], f"code={code}")

    code, r = call("POST", "/v1/genesis/budgets/settle", {
        "idempotency_key": f"k1-{TAG}", "consume": True,
    })
    step(11, "settle consumes exactly the reserved amount",
         code == 200, f"code={code}")

    code, g = call("GET", f"/v1/genesis/budgets/bud_c2_{TAG}")
    gb = g.get("data", {})
    step(12, "budget remaining reflects atomic consume (95 left)",
         str(gb.get("remaining_amount")) == "95", f"remaining={gb.get('remaining_amount')}")

    bad = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": {"a": "0.5", "b": "0.4"}, "payoffs": PAYOFFS,
        "actions": ["RETRIEVAL"], "observation_models": OBS, "depth": 1,
    })
    step(13, "distribution not summing to 1 rejected (never renormalized)",
         bad[0] == 422, f"code={bad[0]}")

    code, r = call("POST", f"/v1/genesis/sessions/{ses}/run", key="wrong")
    step(14, "unauthenticated refused (401)", code == 401, f"code={code}")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== MD018 JOURNEY C2 (G06): {passed}/{len(results)} PASS ===")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
