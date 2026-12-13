#!/usr/bin/env python3
"""MD018 G07 — Journey: industrial economic computation over public HTTP.

Stdlib client only. Demonstrates cost-per-conforming-output, multi-stage
conservation, portfolio oracle, robust min-max-regret, and the auth boundary.
All inputs are declared synthetic scenario values; no contracts, reservations
or executions are created (B1-B6 remain BLOCKED_DECISION).
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from decimal import Decimal

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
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
        return exc.code, json.loads(exc.read())


def step(n: int, name: str, ok: bool, detail: str = "") -> None:
    results.append((n, ok, name))
    print(f"  step {n:2d} [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    print(f"MD018 Journey G07 (industrial economics) — base={BASE} tag={TAG}")

    code, r = call("POST", "/v1/industrial-economics/stage", {
        "input_amount": "100", "yield_rate": "0.92", "rejection_rate": "0.05",
        "residual_rate": "0.03", "stage_cost": "500",
    })
    d = r.get("data", {})
    step(1, "cost per conforming output (100*0.92*0.95=87.40, cpc=500/87.40)",
         code == 200 and Decimal(d.get("conforming_output", "0")) == Decimal("87.40"),
         f"code={code} cpc={d.get('cost_per_conforming_unit')}")

    code, r = call("POST", "/v1/industrial-economics/stage", {
        "input_amount": "10", "yield_rate": "0", "stage_cost": "5",
    })
    step(2, "zero conforming output -> cost-per-unit null (infinite, never 0)",
         code == 200 and r["data"]["cost_per_conforming_unit"] is None, f"code={code}")

    code, r = call("POST", "/v1/industrial-economics/stage", {
        "input_amount": "100", "yield_rate": "0.9", "rejection_rate": "0.5",
        "residual_rate": "0.5", "stage_cost": "1",
    })
    step(3, "mass-conservation violation rejected (422)", code == 422, f"code={code}")

    code, r = call("POST", "/v1/industrial-economics/multi-stage", {
        "input_amount": "100",
        "stages": [
            {"name": "sort", "yield_rate": "0.92", "rejection_rate": "0.03",
             "residual_rate": "0.02", "stage_cost": "100"},
            {"name": "melt", "yield_rate": "0.95", "rejection_rate": "0.01",
             "residual_rate": "0.01", "stage_cost": "200"},
        ],
    })
    d = r.get("data", {})
    accounted = (Decimal(d.get("final_conforming_output", "0"))
                 + Decimal(d.get("total_rejected", "0"))
                 + Decimal(d.get("total_residual", "0"))
                 + Decimal(d.get("unaccounted_total", "0")))
    step(4, "multi-stage: exact conservation final+rej+res+unacc == input",
         code == 200 and accounted == Decimal("100"),
         f"final={d.get('final_conforming_output')} accounted={accounted}")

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
    step(5, "portfolio oracle picks exact optimum within capacity",
         code == 200 and Decimal(d.get("capacity_used", "99")) <= Decimal("10")
         and Decimal(d.get("total_value", "-1")) == Decimal("21"),
         f"selected={d.get('selected')} value={d.get('total_value')}")

    code, r = call("POST", "/v1/industrial-economics/robust", {
        "choices": ["expand", "hold"],
        "scenarios": [{"name": "bear", "params": {}}, {"name": "bull", "params": {}}],
        "payoffs": {"expand": {"bear": "-20", "bull": "80"}, "hold": {"bear": "0", "bull": "30"}},
    })
    d = r.get("data", {})
    # regrets: expand max(0-(-20)=20? best bear=0 -> regret 20; bull best 80 -> 0) = 20
    # hold: bear regret 0; bull regret 50 -> max 50 ; choose expand (20)
    step(6, "robust min-max-regret over declared scenarios (probability-free)",
         code == 200 and d.get("chosen") == "expand" and d.get("max_regret") == "20",
         f"chosen={d.get('chosen')} max_regret={d.get('max_regret')}")

    code, r = call("POST", "/v1/industrial-economics/stage", key="wrong", body={
        "input_amount": "1", "yield_rate": "0.5", "stage_cost": "1",
    })
    step(7, "unauthenticated refused (401)", code == 401, f"code={code}")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== MD018 JOURNEY G07: {passed}/{len(results)} PASS ===")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
