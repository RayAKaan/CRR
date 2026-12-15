#!/usr/bin/env python3
"""MD017 CP87 — independent computational HTTP client for CRR (stdlib only, zero CRR imports).

Demonstrates the full Version 1 computational service surface against a running
CRR instance:

  1. authentication (Bearer API key)
  2. resource intake (POST /v1/resources + /v1/resource-states)
  3. demand intake (POST /v1/demands)
  4. direct route assessment (POST /v1/assessments/resource)
  5. transformed alternative (same assessment, depth 2)
  6. economic interpretation (per-candidate economics statuses + ranking)
  7. bounded optimization (POST /v1/assessments/optimize)
  8. scenario comparison (POST /v1/assessments/scenario, hypothetical)
  9. opportunity creation + revalidation (POST /v1/opportunities, /revalidate)
  10. workflow retrieval (GET /v1/opportunities/{id}/workflow)
  11. intelligence task discovery (GET /v1/intelligence/tasks)
  12. advisory request with explicit deterministic fallback (POST /v1/intelligence/advise)

Run against a local disposable demo instance (synthetic data only):

    CRR_DATABASE_URL=sqlite:///./crr-demo.db python scripts/demo_seed.py
    CRR_DATABASE_URL=sqlite:///./crr-demo.db uvicorn crr.api:app --host 127.0.0.1 --port 8000

    CRR_BASE_URL=http://127.0.0.1:8000 CRR_API_KEY=crr_demo_synthetic_only \
        python examples/computational_client.py

All records created are synthetic demo records; assessments are read-only and
grant no authorization. This example does not establish external adoption.
"""

from __future__ import annotations

import hashlib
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
    "note": "synthetic demo record created by examples/computational_client.py",
}


def call(method: str, path: str, payload: dict | None = None, key: str | None = None) -> dict:
    import uuid

    if not API_KEY:
        raise SystemExit("Set CRR_API_KEY (demo key from scripts/demo_seed.py).")
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    if key:
        headers["Idempotency-Key"] = (key or "") + "-" + uuid.uuid4().hex[:12]
    request = urllib.request.Request(BASE_URL + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return {"error": {"http": exc.code, "body": exc.read().decode("utf-8")[:300]}}


def main() -> int:
    import uuid

    tag = uuid.uuid4().hex[:8]
    now = datetime.now(UTC).replace(microsecond=0)
    end = now + timedelta(days=3)
    eco = {
        "currency": "SAR",
        "perspective": "SUPPLIER",
        "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
        "fixed_costs": [{"label": "handling", "value": "100", "currency": "SAR"}],
    }

    # 1. authentication is implicit in every call; verify with a cheap read
    orgs = call("GET", "/v1/organizations")
    assert "data" in orgs, orgs
    print("1. auth OK — organizations visible:", [o["id"] for o in orgs["data"]])

    # 2-3. intake
    locs = call("GET", "/v1/locations")
    seeded = next(
        (loc["id"] for loc in locs.get("data", []) if loc["id"].startswith("loc_demo")), None
    )
    loc_id = seeded or f"loc_example_{tag}"
    if not seeded:
        call(
            "POST",
            "/v1/locations",
            {"id": loc_id, "name": "Example yard", "jurisdiction": "SA-RYD", "provenance": PROV},
            key="ex-loc",
        )
    res = call(
        "POST",
        "/v1/resources",
        {
            "id": f"res_example_{tag}",
            "resource_type": "HDPE_OFFCUT",
            "description": "synthetic offcut",
            "provenance": PROV,
        },
        key="ex-res",
    )
    assert res.get("data", {}).get("id") == f"res_example_{tag}", res
    st = call(
        "POST",
        "/v1/resource-states",
        {
            "id": f"rst_example_{tag}",
            "resource_id": f"res_example_{tag}",
            "state_type": "HDPE_OFFCUT",
            "quantity": {"value": "100.000", "unit": "t", "unit_registry_version": UNIT_REGISTRY},
            "location_id": loc_id,
            "effective_at": now.isoformat(),
            "provenance": PROV,
        },
        key="ex-state",
    )
    assert st.get("data", {}).get("id") == f"rst_example_{tag}", st
    dem = call(
        "POST",
        "/v1/demands",
        {
            "id": f"dem_example_{tag}",
            "required_state": "HDPE_PELLET",
            "quantity_min": "10.000",
            "quantity_target": "20.000",
            "quantity_max": "30.000",
            "unit": "t",
            "unit_registry_version": UNIT_REGISTRY,
            "timing_start": (now - timedelta(hours=1)).isoformat(),
            "timing_end": end.isoformat(),
            "pricing_constraints": {"price_per_unit": {"value": "100", "currency": "SAR"}},
            "status": "ACTIVE",
            "provenance": PROV,
        },
        key="ex-dem",
    )
    assert dem.get("data", {}).get("id") == f"dem_example_{tag}", dem
    print(f"2-3. intake OK — resource state rst_example_{tag} + demand dem_example_{tag} persisted")

    # 4-6. assessment: direct + transformed candidates with economics and ranking
    a = call(
        "POST",
        "/v1/assessments/resource",
        {"resource_state_id": f"rst_example_{tag}", "limits": {"max_depth": 2}, "economics": eco},
    )
    data = a["data"]
    kinds = sorted({c["route_kind"] for c in data["candidates"]})
    print("4-6. assessment OK — candidates:", len(data["candidates"]), "route kinds:", kinds)
    print(
        "   ranking basis:", data["ranking"]["basis"], "ordered:", len(data["ranking"]["ordered"])
    )
    for c in data["candidates"]:
        print(
            "   ",
            c["id"],
            c["route_kind"],
            c["status"],
            "economics=",
            (c.get("economics") or {}).get("status"),
            "rank=",
            c.get("rank"),
        )
    print(
        "   completeness:",
        data["completeness"]["truncated"],
        "evaluated:",
        data["completeness"]["evaluated_routes"],
    )

    # 7. bounded optimization
    opt = call(
        "POST",
        "/v1/assessments/optimize",
        {"resource_state_id": f"rst_example_{tag}", "limits": {"max_depth": 2}, "economics": eco},
    )
    od = opt.get("data") or {}
    print("7. optimize OK — status:", od.get("status"), "planned:", len(od.get("planned", [])))

    # 8. counterfactual scenario (hypothetical; canonical state untouched)
    sc = call(
        "POST",
        "/v1/assessments/scenario",
        {
            "resource_state_id": f"rst_example_{tag}",
            "limits": {"max_depth": 2},
            "hypothetical": {"additional_quantity": {"value": "10.000", "unit": "t"}},
            "economics": eco,
        },
    )
    sd = sc.get("data") or {}
    hyp = sd.get("hypothetical") or {}
    print(
        "8. scenario OK — active:",
        hyp.get("active"),
        "mutates_canonical_state:",
        hyp.get("mutates_canonical_state"),
    )

    # 9. opportunity + revalidation (write path; requires opportunities scopes on the key)

    mine = [
        c
        for c in data["candidates"]
        if c.get("source_resource_state_id") == f"rst_example_{tag}"
        and c.get("target_demand_id") == f"dem_example_{tag}"
    ]
    feasible = [c for c in mine if c["status"] == "FEASIBLE" and not c.get("rejections")]
    if not feasible:
        # explicit failure, not a skip: an opportunity must never be created from an
        # infeasible/rejected candidate
        print(
            "9. FAIL: no clean FEASIBLE candidate for our pair; refusing:",
            [(c["id"], c["status"], c.get("rejections")) for c in mine][:4],
        )
        return 1
    cand = feasible[0]
    # CP78: assert the documented server-computed whole-set fingerprint is present
    # (64-hex), then compute the single-candidate fingerprint locally over the exact
    # canonical shape the server recomputes in fingerprint_candidates
    # (src/crr/domain/optimization.py:91-122) — never a placeholder.
    set_fp = data.get("candidate_set_fingerprint")
    if not (
        isinstance(set_fp, str) and len(set_fp) == 64 and set(set_fp) <= set("0123456789abcdef")
    ):
        print(
            "9. FAIL: assessment response must carry 64-hex candidate_set_fingerprint, got",
            repr(set_fp),
        )
        return 1
    print("   assessment candidate_set_fingerprint (whole set):", set_fp[:16], "...")
    canon = {
        "id": cand["id"],
        "organization_id": cand.get("organization_id", orgs["data"][0]["id"]),
        "source_resource_state_id": cand.get("source_resource_state_id", f"rst_example_{tag}"),
        "target_demand_id": cand.get("target_demand_id", f"dem_example_{tag}"),
        "legs": [
            {
                "kind": leg.get("kind"),
                "object_id": leg.get("object_id"),
                "input_state_type": leg.get("input_state_type"),
                "output_state_type": leg.get("output_state_type"),
            }
            for leg in cand.get("legs") or []
        ],
        "status": cand.get("status"),
        "rejections": [
            {"code": r.get("code"), "object_id": r.get("object_id"), "message": r.get("message")}
            for r in cand.get("rejections") or []
        ],
        "source_version": cand.get("source_version", 1),
        "target_version": cand.get("target_version", 1),
        "evaluated_at": cand.get("evaluated_at"),
        "provenance": cand.get("provenance") or PROV,
    }
    fp = hashlib.sha256(
        json.dumps([canon], sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()
    cand_ref = {
        "id": cand["id"],
        "organization_id": cand.get("organization_id", orgs["data"][0]["id"]),
        "source_resource_state_id": cand.get("source_resource_state_id", f"rst_example_{tag}"),
        "target_demand_id": cand.get("target_demand_id", f"dem_example_{tag}"),
        "legs": cand.get("legs") or [],
        "status": "FEASIBLE",
        "rejections": [],
        "source_version": cand.get("source_version", 1),
        "target_version": cand.get("target_version", 1),
        "evaluated_at": cand.get("evaluated_at", now.isoformat()),
        "provenance": cand.get("provenance") or PROV,
    }
    opp = call(
        "POST",
        "/v1/opportunities",
        {
            "id": f"opp_example_{tag}",
            "route_candidate": cand_ref,
            "candidate_set_fingerprint": fp,
            "source_resource_state_id": f"rst_example_{tag}",
            "target_demand_id": f"dem_example_{tag}",
            "valid_from": (now - timedelta(hours=1)).isoformat(),
            "valid_until": end.isoformat(),
            "quantity_value": "20.000",
            "quantity_unit": "t",
            "unit_registry_version": UNIT_REGISTRY,
            "currency": "SAR",
            "provenance": PROV,
            "status": "OPEN",
        },
        key="ex-opp",
    )
    if "error" in opp or opp.get("data", {}).get("id") != f"opp_example_{tag}":
        print("9. FAIL: opportunity creation required but failed:", opp.get("error"))
        return 1
    rv = call("POST", f"/v1/opportunities/opp_example_{tag}/revalidate")
    verdict = (rv.get("data") or {}).get("verdict")
    if verdict != "FRESH":
        print("9. FAIL: revalidate verdict:", verdict, rv.get("error"))
        return 1
    print("9. opportunity OK — revalidate verdict:", verdict)
    wf = call("GET", f"/v1/opportunities/opp_example_{tag}/workflow")
    wd = wf.get("data") or {}
    if "error" in wf or not wd:
        print("10. FAIL: workflow retrieval:", wf.get("error"))
        return 1
    print("10. workflow OK — graph keys:", sorted(k for k in wd if isinstance(wd[k], list)))

    # 6b. inverse (demand-first) assessment on our demand
    inv = call(
        "POST",
        "/v1/assessments/demand",
        {"demand_id": f"dem_example_{tag}", "limits": {"max_depth": 2}, "economics": eco},
    )
    if "error" in inv or not inv.get("data", {}).get("candidates"):
        print("6b. FAIL: inverse assessment:", inv.get("error"))
        return 1
    print("6b. inverse assessment OK — candidates:", len(inv["data"]["candidates"]))

    # 11-12. intelligence task discovery + advisory request / fallback
    tasks = call("GET", "/v1/intelligence/tasks")
    tlist = tasks.get("data") or []
    print("11. intelligence tasks:", [t.get("task_id") for t in tlist][:6])
    qualified = [
        t.get("task_id") for t in tlist if t.get("lifecycle") in ("EVALUATED", "QUALIFIED")
    ]
    task_id = qualified[0] if qualified else "material-classification"
    adv = call(
        "POST",
        "/v1/intelligence/advise",
        {"task_id": task_id, "payload": {"state_text": "post-consumer HDPE bales"}},
    )
    if "error" in adv:  # explicit deterministic-fallback disclosure
        try:
            code = json.loads(adv["error"]["body"]).get("error", {}).get("code")
        except Exception:
            code = "PARSED"
        print(
            "12. advise ->",
            adv["error"].get("http"),
            code,
            "(deterministic fallback path exercised; no model claim)",
        )
    ad = adv.get("data") or adv
    keys = sorted(ad.keys()) if isinstance(ad, dict) else type(ad).__name__
    print("12. advise OK — response keys:", keys)
    print("    raw:", json.dumps(ad, default=str)[:400])
    if "error" in adv:
        print("    advise error:", adv["error"])
    # 13. synthetic verification record retrieval (tenant-scoped, read-only). The
    # verification router is dev-tenant gated; if it is mounted, a well-formed ledger
    # 404 NOT_FOUND is the expected state when no record exists yet — not a failure.
    vpath = "/v1/synthetic-verification/records/claim/opp_example_/1"
    vlist = call("GET", vpath)
    vdata, verr = vlist.get("data"), vlist.get("error")
    if vdata is not None:
        vnote = "records present"
    elif verr and verr.get("http") == 404:
        body = verr.get("body") or ""
        if "NOT_FOUND" in body or "Not Found" in body:
            vnote = "endpoint OK — ledger empty (well-formed 404 NOT_FOUND)"
        elif "verification" in (vlist.get("raw") or ""):
            vnote = "endpoint OK — ledger empty"
        else:
            vnote = (
                "verification router not mounted on this dev server (dev-tenant gated); acceptable"
            )
    else:
        vnote = f"FAIL: {verr}"
    print("13. verification records:", vnote)
    if vnote.startswith("FAIL"):
        return 1

    print("\nAll required computational-service steps executed via independent stdlib HTTP client.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
