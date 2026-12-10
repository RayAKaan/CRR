#!/usr/bin/env python3
"""MD012 CP70 — independent stdlib-only client for the workflow integration slice.

Demonstrates, over plain HTTP against a LOCAL disposable demo instance:
  1. a read-only resource-first assessment (depth-2 capable);
  2. freshness revalidation of an opportunity (advisory, server-recomputed);
  3. the tenant-scoped workflow reference graph around an opportunity.

The client imports no internal CRR domain functions. Steps that require
consequential commercial commands (offers/agreements/reservations) are
documented as supported by the API but are NOT exercised here — they require
authorized human actors and are demonstrated in scripts/demo_md012_run.py.

    CRR_DATABASE_URL=sqlite:///./crr-demo.db python scripts/demo_seed.py
    CRR_DATABASE_URL=sqlite:///./crr-demo.db uvicorn crr.api:app --host 0.0.0.0 --port 8000

    CRR_BASE_URL=http://127.0.0.1:8000 CRR_API_KEY=crr_demo_synthetic_only \
        python examples/workflow_client.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.getenv("CRR_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
API_KEY = os.getenv("CRR_API_KEY", "")


def call(method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        BASE_URL + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode() or "{}")


def main() -> int:
    if not API_KEY:
        print("CRR_API_KEY is required", file=sys.stderr)
        return 2

    # 1. read-only assessment (the demo seed provides rst_demo / dem_demo)
    status, body = call(
        "POST",
        "/v1/assessments/resource",
        {
            "resource_state_id": "rst_demo",
            "limits": {"max_depth": 2},
            "economics": {
                "currency": "SAR",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    if status != 200:
        print(f"assessment failed: {status} {body}", file=sys.stderr)
        return 1
    candidates = body["data"]["candidates"]
    feasible = [c for c in candidates if c["status"] == "FEASIBLE"]
    print(f"[1] assessment OK: {len(candidates)} candidates, {len(feasible)} feasible")

    # 2. freshness revalidation of an existing opportunity (advisory, read-only)
    status, body = call("POST", "/v1/opportunities/opp_demo/revalidate")
    if status == 200:
        print(f"[2] revalidate OK: verdict={body['data']['verdict']} "
              f"reasons={body['data']['reasons']}")
    elif status == 404:
        print("[2] no opp_demo in this demo instance (create one via the Workspace "
              "or scripts/demo_md012_run.py); endpoint correctly 404s")
    else:
        print(f"[2] revalidate failed: {status} {body}", file=sys.stderr)
        return 1

    # 3. workflow reference graph (tenant-scoped, read-only)
    status, body = call("GET", "/v1/opportunities/opp_demo/workflow")
    if status == 200:
        data = body["data"]
        print(
            "[3] workflow graph OK: "
            f"offers={len(data['offers'])} agreements={len(data['agreements'])} "
            f"reservations={len(data['reservations'])} executions={len(data['executions'])} "
            f"verification_records={len(data['verification_records'])}"
        )
        print(f"    lifecycle distinction: {data['lifecycle_distinction']}")
    elif status == 404:
        print("[3] no opp_demo in this demo instance; endpoint correctly 404s")
    else:
        print(f"[3] workflow failed: {status} {body}", file=sys.stderr)
        return 1

    print("workflow client completed (synthetic, read-only steps only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
