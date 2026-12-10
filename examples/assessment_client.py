#!/usr/bin/env python3
"""MD008-D — minimal independent-consumer example client for the CRR API (stdlib only).

Journey: create a location, a resource with a current state, and a demand, then run a
read-only resource-first assessment and print ranking, blockers and provenance.

The client uses only the Python standard library so any consumer can copy it without
dependencies. It talks to a LOCAL, disposable demo instance with synthetic data:

    CRR_DATABASE_URL=sqlite:///./crr-demo.db python scripts/demo_seed.py
    CRR_DATABASE_URL=sqlite:///./crr-demo.db uvicorn crr.api:app --host 0.0.0.0 --port 8000

    CRR_BASE_URL=http://127.0.0.1:8000 CRR_API_KEY=crr_demo_synthetic_only \
        python examples/assessment_client.py

All records it creates are synthetic demo records (provenance source_type
EXAMPLE_CLIENT_SYNTHETIC). Assessments are read-only and grant no authorization.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta

BASE_URL = os.getenv("CRR_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
API_KEY = os.getenv("CRR_API_KEY", "")
UNIT_REGISTRY = "CRR-UNITS-0.1"
PROV = {
    "source_type": "EXAMPLE_CLIENT_SYNTHETIC",
    "note": "synthetic demo record created by examples/assessment_client.py",
}


def call(method: str, path: str, payload: dict | None = None) -> dict:
    if not API_KEY:
        raise SystemExit("Set CRR_API_KEY (demo key from scripts/demo_seed.py).")
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        BASE_URL + path,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
            "Idempotency-Key": f"example-{path.strip('/').replace('/', '-')}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise SystemExit(f"HTTP {exc.code} from {method} {path}: {detail}") from exc


def main() -> int:
    now = datetime.now(UTC).replace(microsecond=0)
    later = now + timedelta(hours=24)

    location = call(
        "POST",
        "/v1/locations",
        {
            "id": "loc_example",
            "name": "Example yard (synthetic)",
            "jurisdiction": "SA-RYD",
            "provenance": PROV,
        },
    )
    resource = call(
        "POST",
        "/v1/resources",
        {
            "id": "res_example",
            "resource_type": "HDPE_OFFCUT",
            "description": "synthetic example resource",
            "provenance": PROV,
        },
    )
    state = call(
        "POST",
        "/v1/resource-states",
        {
            "id": "rst_example",
            "resource_id": "res_example",
            "state_type": "HDPE_OFFCUT",
            "quantity": {"value": "50.000", "unit": "t", "unit_registry_version": UNIT_REGISTRY},
            "location_id": "loc_example",
            "effective_at": now.isoformat(),
            "provenance": PROV,
        },
    )
    demand = call(
        "POST",
        "/v1/demands",
        {
            "id": "dem_example",
            "required_state": "HDPE_OFFCUT",
            "quantity_min": "10.000",
            "quantity_target": "20.000",
            "quantity_max": "30.000",
            "unit": "t",
            "unit_registry_version": UNIT_REGISTRY,
            "timing_start": (now - timedelta(hours=1)).isoformat(),
            "timing_end": later.isoformat(),
            "status": "ACTIVE",
            "pricing_constraints": {"price_per_unit": {"value": "100", "currency": "SAR"}},
            "provenance": PROV,
        },
    )
    print(
        "created:",
        location["data"]["id"],
        resource["data"]["id"],
        state["data"]["id"],
        demand["data"]["id"],
    )

    assessment = call(
        "POST",
        "/v1/assessments/resource",
        {
            "resource_state_id": "rst_example",
            "economics": {
                "currency": "SAR",
                "perspective": "SUPPLIER",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs": [{"label": "handling", "value": "100", "currency": "SAR"}],
            },
        },
    )
    data = assessment["data"]
    print("direction:", data["direction"], "subject:", data["subject_id"])
    print("available_quantity:", data["available_quantity"])
    print("provenance:", json.dumps(data["provenance"], default=str)[:400])
    print("ranking (disclosed basis:", data["ranking"]["basis"] + "):")
    for entry in data["ranking"]["ordered"]:
        print(
            f"  rank {entry['rank']}: {entry['candidate_id']} "
            f"per-output-unit={entry['per_output_unit']} total={entry['total']}"
        )
    if not data["ranking"]["ordered"]:
        print("  (none — see candidate economics statuses and blockers)")
    for candidate in data["candidates"]:
        eco = candidate.get("economics") or {}
        print(
            f"  candidate {candidate['id']} {candidate['route_kind']} -> "
            f"{candidate['target_demand_id']}: {candidate['status']} "
            f"economics={eco.get('status')} rank={candidate.get('rank')}"
        )
        for item in eco.get("not_included") or []:
            print(f"    not_included: {item}")
    for blocker in data["blockers"]:
        print(f"  blocker {blocker['category']}: {blocker['message']}")
    print(
        "completeness:",
        json.dumps(data["completeness"]["truncated"]),
        "evaluated:",
        data["completeness"]["evaluated_routes"],
    )
    print("note:", data["ranking"]["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
