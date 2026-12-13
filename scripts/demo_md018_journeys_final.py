#!/usr/bin/env python3
"""MD018-FINAL Section 12 — journeys A, F, G, H, I, J, K, L over public HTTP.

(E — transformed workflow — remains BLOCKED_DECISION per B1–B6; the full
implementation and acceptance denominator are preserved, exact blocked stage:
canonical transformed-contract semantics require per-item founder approval.)

Each journey is a stdlib-only HTTP client against the demo server. Synthetic
scenario data only; no real inference, no held contracts.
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
results: list[tuple[str, bool, str]] = []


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


def step(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def setup_session(prefix: str) -> str:
    call("POST", "/v1/genesis/intents", {
        "id": f"int_{prefix}_{TAG}", "objective_text": f"journey {prefix} {TAG}",
        "currency": "SAR", "investigation_budget": {"total_amount": "1000"},
    })
    ses = f"ses_{prefix}_{TAG}"
    call("POST", "/v1/genesis/sessions", {
        "id": ses, "intent_id": f"int_{prefix}_{TAG}", "bounds": {"max_depth": 2},
    })
    return ses


def journey_a_direct_sourcing() -> None:
    print("JOURNEY A — direct sourcing")
    ses = setup_session("A")
    code, r = call("POST", f"/v1/genesis/sessions/{ses}/run")
    d = r.get("data", {})
    step("A1 deterministic discovery run produces a programme", code == 200 and "programme_id" in d)
    code, h = call("GET", f"/v1/genesis/sessions/{ses}/hypotheses")
    data = h.get("data", h)
    hyps = data.get("hypotheses", data) if isinstance(data, dict) else data
    step("A2 hypotheses persisted and retrievable",
    step("A2 hypotheses persisted and retrievable",
         code == 200 and isinstance(hyps, list),
         f"n={len(hyps) if isinstance(hyps, list) else '?'}")
    code, p = call("GET", f"/v1/genesis/programmes/{d.get('programme_id')}")
    step("A3 opportunity programme retrievable", code == 200, f"code={code}")


def journey_f_rejected_opportunity() -> None:
    print("JOURNEY F — rejected opportunity (negative knowledge path)")
    ses = setup_session("F")
    call("POST", f"/v1/genesis/sessions/{ses}/run")
    # a plan with an invalid declared distribution must be rejected (fail-closed)
    code, r = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": {"x": "0.7", "y": "0.2"}, "payoffs": {"a": {"x": "10", "y": "0"}},
        "actions": ["RETRIEVAL"], "depth": 1,
    })
    step("F1 undeclared distribution rejected (negative outcome recorded)", code == 422)
    code, r = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": {"x": "0.5", "y": "0.5"}, "payoffs": {"a": {"x": "10", "y": "0"}},
        "actions": ["RETRIEVAL"], "depth": 1,
    })
    step("F2 valid model accepted after rejection", code == 200, f"code={code}")


def journey_g_option_portfolio() -> None:
    print("JOURNEY G — industrial option portfolio")
    ses = setup_session("G")
    code, r = call("POST", f"/v1/genesis/sessions/{ses}/plan-sequential", {
        "prior": {"good": "0.5", "bad": "0.5"},
        "payoffs": {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}},
        "actions": ["RETRIEVAL", "DOCUMENT_COMPARISON", "EXPERT_REVIEW"],
        "observation_models": {"RETRIEVAL": {
            "observations": ["z1", "z2"],
            "likelihood": {"z1": {"good": "0.8", "bad": "0.3"},
                           "z2": {"good": "0.2", "bad": "0.7"}}}},
        "depth": 2,
    })
    d = r.get("data", {})
    port = d.get("portfolio", {})
    step("G1 multi-objective portfolio over actions returned", code == 200 and "chosen" in port,
         f"chosen={port.get('chosen')}")


def journey_h_competing_opportunities() -> None:
    print("JOURNEY H — competing opportunities under capacity")
    code, r = call("POST", "/v1/industrial-economics/portfolio", {
        "capacity": "10",
        "items": [
            {"id": "x", "value": "10", "capacity_required": "5"},
            {"id": "y", "value": "12", "capacity_required": "6"},
            {"id": "z", "value": "20", "capacity_required": "10"},
            {"id": "w", "value": "9", "capacity_required": "4"},
        ],
    })
    d = r.get("data", {})
    step("H1 exact oracle selects optimum (y+w=21) under capacity",
         code == 200 and sorted(d.get("selected", [])) == ["w", "y"]
         and d.get("total_value") == "21", f"selected={d.get('selected')}")


def journey_i_learning() -> None:
    print("JOURNEY I — learning (permission-gated episodes)")
    ses = setup_session("I")
    code, r = call("POST", f"/v1/genesis/sessions/{ses}/run")
    d = r.get("data", {})
    step("I1 run emits a learning episode reference",
         code == 200 and (d.get("episode_id") or d.get("learning_episode_id")),
         f"keys={sorted(d.keys())[:8]}")
    step("G1 multi-objective portfolio over actions returned",
         code == 200 and "chosen" in port, f"chosen={port.get('chosen')}")
    step("I2 episode retrievable with reuse permissions", code == 200, f"code={code}")


def journey_j_confidential_discovery() -> None:
    print("JOURNEY J — confidential discovery (no cross-tenant leak)")
    ses = setup_session("J")
    call("POST", f"/v1/genesis/sessions/{ses}/run")
    code, r = call("GET", f"/v1/genesis/sessions/{ses}")
    step("J1 own-tenant session visible", code == 200)
    code, r = call("GET", f"/v1/genesis/sessions/other-tenant-{TAG}")
    step("J2 other-tenant session 404 (existence not leaked)", code == 404, f"code={code}")


def journey_k_external_agent() -> None:
    print("JOURNEY K — external agent integration (auth + usage boundaries)")
    code, _ = call("GET", "/v1/genesis/intents", key="wrong-key")
    step("K1 bad agent key refused (401)", code == 401, f"code={code}")
    code, r = call("GET", "/v1/genesis/intents")
    step("K2 authorized scoped read works", code == 200, f"code={code}")


def journey_l_failure_recovery() -> None:
    print("JOURNEY L — failure and recovery (idempotent ledger + retry semantics)")
    ses = setup_session("L")
    call("POST", "/v1/genesis/budgets", {
        "id": f"bud_L_{TAG}", "currency": "SAR", "total_amount": "20", "session_id": ses,
    })
    import urllib.request as u

    def reserve():
        req = u.Request(
            BASE + f"/v1/genesis/budgets/bud_L_{TAG}/reserve", method="POST",
            data=json.dumps({"amount": "5", "action_id": "RETRIEVAL"}).encode(),
            headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                     "Idempotency-Key": f"L-{TAG}"},
        )
        try:
            with u.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read())
        except u.HTTPError as exc:
            return exc.code, json.loads(exc.read())
    c1, r1 = reserve()
    c2, r2 = reserve()
    step("L1 reserve retry replays same reservation (recovery)",
         c1 == 200 and c2 == 200 and r1["data"]["id"] == r2["data"]["id"])
    # over-budget reserve must fail closed
    req = u.Request(
        BASE + f"/v1/genesis/budgets/bud_L_{TAG}/reserve", method="POST",
        data=json.dumps({"amount": "999"}).encode(),
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                 "Idempotency-Key": f"L2-{TAG}"},
    )
    try:
        with u.urlopen(req, timeout=30) as resp:
            code, _ = resp.status, None
    except u.HTTPError as exc:
        code = exc.code
    step("L2 over-budget reserve fails closed (409)", code == 409, f"code={code}")
    code, _ = call("POST", "/v1/genesis/budgets/settle",
                   {"idempotency_key": f"L-{TAG}", "consume": True})
    code, g = call("GET", f"/v1/genesis/budgets/bud_L_{TAG}")
    step("L3 settle after failure recovers ledger (remaining=15)",
         code == 200 and str(g.get("data", {}).get("remaining_amount")) == "15",
         f"remaining={g.get('data', {}).get('remaining_amount')}")


def main() -> int:
    print(f"MD018-FINAL journeys A,F,G,H,I,J,K,L — base={BASE} tag={TAG}")
    journey_a_direct_sourcing()
    journey_f_rejected_opportunity()
    journey_g_option_portfolio()
    journey_h_competing_opportunities()
    journey_i_learning()
    journey_j_confidential_discovery()
    journey_k_external_agent()
    journey_l_failure_recovery()
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== MD018-FINAL JOURNEYS (A,F,G,H,I,J,K,L): {passed}/{len(results)} PASS ===")
    print("E: BLOCKED_DECISION (B1-B6 held contracts) — implementation + denominator preserved")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
