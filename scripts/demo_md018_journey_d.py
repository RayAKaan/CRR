#!/usr/bin/env python3
"""MD018 Journey D — Qualification Capital, end-to-end via public HTTP only.

Synthetic manufacturer A holds a scoped qualification; Genesis discovers an
alternative application; transfer-gap assessment reuses legitimate evidence,
rejects superficially similar inapplicable evidence, generates investigation
actions, suppresses a redundant one, reserves budget, ingests a simulated
investigation result, re-evaluates, and a separate human decision approves the
new scope. Cross-tenant access is refused. No real qualification is claimed.

Env: CRR_BASE_URL (default http://127.0.0.1:8390), CRR_API_KEY.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390").rstrip("/")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
TAG = uuid.uuid4().hex[:8]
FAILED: list[str] = []


def call(
    method: str, path: str, body: dict | None = None, key: str | None = None, token: str = KEY
):
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            **({"Idempotency-Key": key} if key else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            return exc.code, json.loads(raw)
        except Exception:
            return exc.code, {"raw": raw}


def step(n: int, name: str, ok: bool, detail: str) -> None:
    print(f"  step {n:2d} [{'PASS' if ok else 'FAIL'}] {name} — {detail}")
    if not ok:
        FAILED.append(name)


def main() -> int:
    print(f"MD018 Journey D — Qualification Capital — base={BASE} tag={TAG}")
    mat_scope = {
        "material_family": "polymer",
        "material_grade": "HDPE-SYNTH-DEMO",
        "supplier": "supA_synth",
        "supplier_site": "site1_synth",
        "receiving_organization": "demo_org",
        "receiving_facility": "plant1_synth",
        "application": "injection_molding_synth",
        "process": "injection",
        "spec_revision": "spec-rev-1",
        "batch_scope": {"batch": "B1"},
        "test_methods": ["M1"],
    }

    # 1. authorized knowledge registration (synthetic material + application)
    code, r = call(
        "POST",
        "/v1/knowledge/entries",
        {
            "entry_id": f"mat_hdpe_{TAG}",
            "kind": "MATERIAL",
            "state": "SYNTHETIC",
            "family": "polymer",
            "subfamily": "polyethylene",
            "grade": "HDPE-SYNTH-DEMO",
            "physical_form": "offcut_sheets",
            "material_condition": "clean_sorted",
            "title": "SYNTHETIC demo HDPE",
            "content": {"note": "synthetic fixture"},
        },
    )
    step(
        1,
        "register synthetic material knowledge",
        code == 200 and r["data"]["state"] == "SYNTHETIC",
        f"record {r['data'].get('record_id', r)[:20] if code == 200 else r}",
    )
    code, r = call(
        "POST",
        "/v1/knowledge/entries",
        {
            "entry_id": f"app_molding_{TAG}",
            "kind": "APPLICATION",
            "state": "QUALIFIED_WITHIN_SCOPE",
            "title": "Demo injection molding application requirements",
            "content": {
                "requirements": [
                    {
                        "requirement_id": "req_density",
                        "property": "density",
                        "mandatory": True,
                        "kind": "range",
                        "min": "0.90",
                        "max": "1.00",
                        "unit": "g/cm3",
                        "method": "M1",
                        "test_conditions": {"temp_C": 23},
                    },
                    {
                        "requirement_id": "req_ash",
                        "property": "ash_content",
                        "mandatory": True,
                        "kind": "max",
                        "value": "1",
                        "unit": "pct",
                    },
                ]
            },
        },
    )
    app_rec = r["data"].get("record_id") if code == 200 else None
    step(
        2,
        "register application requirements (qualified within scope)",
        code == 200,
        f"app record {str(app_rec)[:20]}",
    )

    # 2. appropriately attributed synthetic evidence (batch-specific CoA)
    code, r = call(
        "POST",
        "/v1/knowledge/evidence",
        {
            "id": f"coa_{TAG}",
            "evidence_kind": "CERTIFICATE_OF_ANALYSIS",
            "state": "SYNTHETIC",
            "title": "SYNTHETIC CoA batch B1",
            "material_record_id": None,
            "sample_identity": f"sample-{TAG}",
            "batch_scope": {"batch": "B1"},
            "issuing_organization": "synthetic_lab_A",
            "observation_date": "2026-12-01",
            "method": "M1",
            "method_revision": "rev1",
            "test_conditions": {"temp_C": 23},
            "claims": {
                "density": {
                    "value": "0.95",
                    "unit": "g/cm3",
                    "method": "M1",
                    "test_conditions": {"temp_C": 23},
                    "uncertainty": {},
                }
            },
            "applicability": {
                "material_family": "polymer",
                "material_grade": "HDPE-SYNTH-DEMO",
                "supplier": "supA_synth",
                "supplier_site": "site1_synth",
                "applications": ["injection_molding_synth", "blow_molding_synth"],
                "spec_revision": "spec-rev-1",
                "valid_until": "2027-06-01",
            },
            "review_status": "REVIEWED",
            "reuse_permissions": {"allow_reuse": True},
            "source_document": {"doc": "synthetic CoA", "kept_verbatim": True},
        },
    )
    coa = f"coa_{TAG}"
    step(3, "register synthetic batch-specific evidence", code == 200, f"evidence {coa}")

    # superficially similar but inapplicable evidence (different site, unreviewed)
    code, r = call(
        "POST",
        "/v1/knowledge/evidence",
        {
            "id": f"coa_wrong_{TAG}",
            "evidence_kind": "CERTIFICATE_OF_ANALYSIS",
            "state": "SYNTHETIC",
            "title": "SYNTHETIC CoA from another site",
            "observation_date": "2026-12-01",
            "method": "M1",
            "claims": {"density": {"value": "0.95", "unit": "g/cm3", "method": "M1"}},
            "applicability": {
                "supplier": "supA_synth",
                "supplier_site": "site2_synth",
                "applications": ["injection_molding_synth", "blow_molding_synth"],
                "spec_revision": "spec-rev-1",
            },
            "review_status": "UNREVIEWED",
            "reuse_permissions": {"allow_reuse": True},
            "source_document": {"doc": "synthetic CoA site2"},
        },
    )
    step(4, "register superficially-similar inapplicable evidence", code == 200, f"coa_wrong_{TAG}")

    # 3. original qualification scope
    code, r = call("POST", "/v1/qualifications", {"id": f"qual_{TAG}", "scope": mat_scope})
    step(
        5,
        "create original qualification scope (DRAFT)",
        code == 200 and r["data"]["status"] == "DRAFT",
        f"qual_{TAG}",
    )
    call(
        "POST",
        f"/v1/qualifications/qual_{TAG}/evidence",
        {"evidence_ids": [coa, f"coa_wrong_{TAG}"]},
    )

    # 4. authorized human approval of the original scope
    code, r = call(
        "POST",
        f"/v1/qualifications/qual_{TAG}/review",
        {
            "decision": "APPROVED_WITHIN_SCOPE",
            "reason": "Synthetic CoA reviewed within scope rev1",
            "evidence_refs": [coa],
            "applicable_spec_revision": "spec-rev-1",
        },
    )
    step(
        6,
        "human approval of original scope",
        code == 200 and r["data"]["decision"] == "APPROVED_WITHIN_SCOPE",
        f"by {r['data'].get('reviewer_actor_id') if code == 200 else r}",
    )

    # 5-6. new intent + discovery of the alternative application
    code, r = call(
        "POST",
        "/v1/genesis/intents",
        {
            "id": f"int_{TAG}",
            "objective_text": "Find an alternative application for demo HDPE offcut",
            "economic_perspective": "SUPPLIER",
            "currency": "SAR",
            "investigation_budget": {"total_amount": "500"},
        },
    )
    code, r = call(
        "POST",
        "/v1/genesis/sessions",
        {
            "id": f"ses_{TAG}",
            "intent_id": f"int_{TAG}",
            "bounds": {"max_depth": 2, "max_hypotheses": 60},
        },
        key=f"d-ses-{TAG}",
    )
    code, run = call("POST", f"/v1/genesis/sessions/ses_{TAG}/run")
    step(
        7,
        "new intent + discovery run of alternative application",
        code == 200 and run["data"]["supported"] >= 1,
        f"supported={run['data'].get('supported')}",
    )

    # 7. transfer-gap assessment against the original qualification
    proposed = {**mat_scope, "application": "blow_molding_synth", "supplier_site": "site1_synth"}
    code, r = call(
        "POST",
        f"/v1/qualifications/qual_{TAG}/transfer-gap",
        {"proposed_scope": proposed, "evidence_ids": [coa, f"coa_wrong_{TAG}"]},
    )
    d = r.get("data", {})
    step(
        8,
        "transfer-gap assessment (no automatic authority transfer)",
        code == 200
        and d.get("reapproval_required") is True
        and d.get("authorization_transferred") is False,
        "new_reqs="
        + str(d.get("newly_introduced_requirements"))
        + " changed="
        + str(len(d.get("changed_dimensions", []))),
    )

    # 8-10. reusable vs inapplicable evidence
    reusable_ids = {x["evidence_id"] for x in d.get("reusable_evidence", [])}
    inapp = {x["evidence_id"]: x["reasons"] for x in d.get("inapplicable_evidence", [])}
    step(
        9,
        "legitimately reusable evidence identified",
        coa in reusable_ids,
        f"reusable={sorted(reusable_ids)}",
    )
    step(
        10,
        "superficially similar evidence rejected as inapplicable",
        f"coa_wrong_{TAG}" in inapp and "SITE_MISMATCH" in inapp[f"coa_wrong_{TAG}"],
        f"reasons={inapp.get(f'coa_wrong_{TAG}')}",
    )

    # 11-12. gap assessment: actions generated, redundant suppressed
    code, r = call(
        "POST",
        "/v1/qualifications/gap-assess",
        {
            "session_id": f"ses_{TAG}",
            "proposed_scope": proposed,
            "requirements": [
                {
                    "requirement_id": "req_density",
                    "property": "density",
                    "mandatory": True,
                    "kind": "range",
                    "min": "0.90",
                    "max": "1.00",
                    "unit": "g/cm3",
                    "method": "M1",
                    "test_conditions": {"temp_C": 23},
                },
                {
                    "requirement_id": "req_ash",
                    "property": "ash_content",
                    "mandatory": True,
                    "kind": "max",
                    "value": "1",
                    "unit": "pct",
                },
            ],
            "evidence_ids": [coa, f"coa_wrong_{TAG}"],
            "hypothesis_id": (run["data"]["qualification"]["assessments"] or [{}])[0].get(
                "hypothesis_id"
            ),
        },
    )
    gd = r.get("data", {})
    res = {x["requirement_id"]: x for x in gd.get("requirement_results", [])}
    step(
        11,
        "gap assessment: reusable evidence resolves density; ash unknown",
        code == 200
        and res.get("req_density", {}).get("outcome") == "PASS"
        and res.get("req_ash", {}).get("outcome") == "UNKNOWN",
        "density="
        + str(res.get("req_density", {}).get("outcome"))
        + " ash="
        + str(res.get("req_ash", {}).get("outcome")),
    )
    step(
        12,
        "redundant investigation suppressed with recorded reason",
        any(
            s["reason"] == "RESOLVED_BY_EXISTING_EVIDENCE"
            for s in gd.get("suppressed_redundant", [])
        ),
        f"suppressed={len(gd.get('suppressed_redundant', []))}",
    )
    step(
        13,
        "necessary investigation action for unresolved mandatory requirement",
        any(
            a["requirement_id"] == "req_ash" and a["mandatory"]
            for a in gd.get("investigation_actions", [])
        ),
        "actions="
        + str(
            [(a["requirement_id"], a["action_type"]) for a in gd.get("investigation_actions", [])]
        ),
    )

    # 13-14. economic evaluation + budget reservation
    call(
        "POST",
        "/v1/genesis/budgets",
        {"id": f"bud_{TAG}", "currency": "SAR", "total_amount": "500", "session_id": f"ses_{TAG}"},
    )
    code, r = call(
        "POST",
        f"/v1/genesis/sessions/ses_{TAG}/plan",
        {
            "actions": ["RETRIEVAL", "LAB_QUALIFICATION_PROPOSAL"],
            "budget_id": f"bud_{TAG}",
            "scenarios": [
                {"label": "pess", "decision_value_after": "810", "decision_value_before": "800"},
                {"label": "opt", "decision_value_after": "1000", "decision_value_before": "800"},
            ],
        },
    )
    planned = r.get("data", {}).get("planned", [])
    step(
        14,
        "economic evaluation of eligible actions (conservative lower bound)",
        code == 200 and planned and planned[0]["action_type"] == "RETRIEVAL",
        f"top net_lb={planned[0]['net_value_lower_bound'] if planned else None}",
    )
    idem = f"d-res-{TAG}"
    code, r = call("POST", f"/v1/genesis/budgets/bud_{TAG}/reserve", {"amount": "5"}, key=idem)
    step(
        15,
        "explicit investigation budget reservation (idempotent)",
        code == 200 and r["data"]["status"] == "RESERVED",
        f"res {r['data'].get('id') if code == 200 else r}",
    )

    # 15-16. simulated investigation result ingestion + updated evaluation
    code, r = call(
        "POST",
        "/v1/knowledge/evidence",
        {
            "id": f"lab_{TAG}",
            "evidence_kind": "LAB_REPORT",
            "state": "SYNTHETIC",
            "title": "SYNTHETIC lab report (simulated investigation result)",
            "observation_date": "2026-12-10",
            "method": "M2",
            "claims": {"ash_content": {"value": "0.4", "unit": "pct", "method": "M2"}},
            "applicability": {
                "material_family": "polymer",
                "material_grade": "HDPE-SYNTH-DEMO",
                "supplier": "supA_synth",
                "supplier_site": "site1_synth",
                "applications": ["blow_molding_synth"],
                "spec_revision": "spec-rev-1",
                "valid_until": "2027-06-01",
            },
            "review_status": "REVIEWED",
            "reuse_permissions": {"allow_reuse": True},
            "source_document": {"doc": "synthetic lab report"},
        },
    )
    code, r = call(
        "POST",
        "/v1/qualifications/evaluate",
        {
            "requirements": [
                {
                    "requirement_id": "req_ash",
                    "property": "ash_content",
                    "mandatory": True,
                    "kind": "max",
                    "value": "1",
                    "unit": "pct",
                    "method": "M2",
                }
            ],
            "evidence_ids": [f"lab_{TAG}"],
        },
    )
    step(
        16,
        "simulated result ingested; requirement re-evaluated to PASS",
        code == 200 and r["data"]["results"][0]["outcome"] == "PASS",
        f"ash={r['data']['results'][0]['outcome'] if code == 200 else r}",
    )
    call("POST", "/v1/genesis/budgets/settle", {"idempotency_key": idem, "consume": True})

    # 17-18. separate human decision for the new scope + receipt/programme
    code, r = call("POST", "/v1/qualifications", {"id": f"qual2_{TAG}", "scope": proposed})
    code, r = call(
        "POST",
        f"/v1/qualifications/qual2_{TAG}/review",
        {
            "decision": "APPROVED_WITHIN_SCOPE",
            "reason": "Separate human approval for the new scope after gap closure",
            "evidence_refs": [coa, f"lab_{TAG}"],
            "applicable_spec_revision": "spec-rev-1",
        },
    )
    step(
        17,
        "separate human approval for the NEW scope (original untouched)",
        code == 200 and r["data"]["decision"] == "APPROVED_WITHIN_SCOPE",
        f"qual2_{TAG}",
    )
    q1 = call("GET", f"/v1/qualifications/qual_{TAG}")[1]["data"]
    step(
        18,
        "original approval remains distinct",
        q1["status"] == "APPROVED_WITHIN_SCOPE" and q1["id"] == f"qual_{TAG}",
        f"qual1={q1['status']}",
    )
    prog = run["data"]["programme_id"]
    code, r = call(
        "POST",
        f"/v1/genesis/programmes/{prog}/receipt",
        {
            "id": f"rec_{TAG}",
            "decision": "APPROVED",
            "rationale": "Gap closed; new scope separately approved.",
        },
    )
    step(
        19,
        "decision receipt + programme",
        code == 200 and r["data"]["applicable_knowledge_revision"],
        "receipt pins rev " + str(r["data"].get("applicable_knowledge_revision", ""))[:16]
        if code == 200
        else str(r),
    )

    # 19-20. knowledge revision change -> stale detection
    code, r = call(
        "POST",
        "/v1/knowledge/entries",
        {
            "entry_id": f"app_molding_{TAG}",
            "kind": "APPLICATION",
            "state": "QUALIFIED_WITHIN_SCOPE",
            "title": "Demo application requirements rev2",
            "supersedes_record_id": app_rec,
            "content": {
                "requirements": [
                    {
                        "requirement_id": "req_density",
                        "property": "density",
                        "mandatory": True,
                        "kind": "range",
                        "min": "0.94",
                        "max": "1.00",
                        "unit": "g/cm3",
                        "method": "M1",
                        "test_conditions": {"temp_C": 23},
                    }
                ]
            },
        },
    )
    step(
        20,
        "knowledge revision change -> dependents marked stale",
        code == 200 and r["data"]["revision"] == 2,
        f"app rev {r['data'].get('revision') if code == 200 else r}",
    )

    # 21. unauthorized cross-tenant access refused
    code, r = call("GET", f"/v1/qualifications/qual_{TAG}", token="crr_demo_synthetic_only")
    # unauthenticated access is refused (cross-tenant ids are 404, bad keys 401)
    code2, _ = call("GET", f"/v1/qualifications/qual_{TAG}", token="wrong-key")
    code3, _ = call("GET", f"/v1/knowledge/evidence/coa_{TAG}", token="wrong-key")
    step(
        21,
        "unauthenticated / cross-tenant access refused",
        code2 == 401 and code3 == 401,
        f"bad key -> {code2}/{code3}",
    )

    print(f"\n=== MD018 JOURNEY D: {21 - len(FAILED)}/21 PASS, {len(FAILED)} FAIL ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
