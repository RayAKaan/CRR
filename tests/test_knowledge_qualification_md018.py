"""MD018 G02/G03 mandatory behavioral scenarios (knowledge + qualification).

Covers the directive's scenarios 1-45 behaviorally: knowledge correctness,
qualification correctness, Genesis integration, security and persistence.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import select

from crr.unit_registry import load_unit_registry
from tests.test_genesis_md018 import GENESIS_SCOPES, NOW, auth, make_client, seed_tenant

REG = load_unit_registry()
SCOPES = GENESIS_SCOPES + [
    "knowledge:read",
    "knowledge:write",
    "knowledge:review",
    "qualifications:read",
    "qualifications:write",
    "qualifications:review",
    "qualifications:assess",
]


def kclient(org="org_a", scopes=SCOPES):
    return make_client(org, scopes)


# --- knowledge correctness (1-10) -------------------------------------------


def test_families_and_grades_distinct_and_retrievable():
    client, token, engine = kclient()
    r = client.post("/v1/knowledge/fixtures/load", headers=auth(token))
    assert r.status_code == 200 and len(r.json()["data"]["loaded_record_ids"]) == 5
    s = client.post(
        "/v1/knowledge/search", headers=auth(token), json={"kind": "MATERIAL", "limit": 50}
    )
    data = s.json()["data"]
    fams = {e["family"] for e in data["results"]}
    assert fams == {"polymer", "metal", "paper_cardboard", "agricultural_byproducts"}
    grades = {e["grade"] for e in data["results"]}
    assert len(grades) == 5 and all("SYNTH" in g for g in grades)
    assert (
        data["completeness"]["total_matching"] == 5 and data["completeness"]["truncated"] is False
    )


def test_exact_unit_conversion_and_incompatible_dimension():
    q_t = __import__("crr.domain.quantity", fromlist=["Quantity"]).Quantity(
        value=Decimal("1"), unit="t", unit_registry_version=REG.version
    )
    q_kg = REG.convert(q_t, "kg")
    assert q_kg.value == Decimal("1000")
    from crr.domain.quantity import QuantityValidationError

    with pytest.raises(QuantityValidationError):
        REG.convert(q_t, "m")  # mass -> length must be rejected


def test_property_conditions_preserved_and_methods_not_equivalent():
    client, token, _ = kclient()
    r = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "prop_melt_flow",
            "kind": "PROPERTY",
            "state": "SYNTHETIC",
            "title": "SYNTHETIC melt flow index",
            "content": {
                "property": "melt_flow_index",
                "dimension": "mass_flow",
                "permitted_units": ["g/10min"],
                "method": "ISO 1133 (concept)",
                "method_revision": "rev-synth",
                "test_conditions": {"temperature_C": 190, "load_kg": 2.16},
            },
        },
    )
    assert r.status_code == 200, r.text
    eid = r.json()["data"]["record_id"]
    got = client.get(f"/v1/knowledge/entries/{eid}", headers=auth(token)).json()["data"]
    assert got["content"]["test_conditions"] == {"temperature_C": 190, "load_kg": 2.16}
    assert got["content"]["method_revision"] == "rev-synth"


def test_unqualified_knowledge_cannot_authorize_and_synthetic_isolated():
    client, token, _ = kclient()
    client.post("/v1/knowledge/fixtures/load", headers=auth(token))
    s = client.post(
        "/v1/knowledge/search", headers=auth(token), json={"kind": "MATERIAL", "state": "SYNTHETIC"}
    )
    for e in s.json()["data"]["results"]:
        assert e["authoritative_usable"] is False
        assert e["provenance"]["source_type"] == "SYNTHETIC_DEMO_KNOWLEDGE"
    # RESEARCHED_UNQUALIFIED platform research also not authoritative
    r = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "app_x",
            "kind": "APPLICATION",
            "state": "RESEARCHED_UNQUALIFIED",
            "content": {
                "requirements": [
                    {
                        "requirement_id": "r1",
                        "property": "density",
                        "mandatory": True,
                        "kind": "min",
                        "value": "0.9",
                        "unit": "g/cm3",
                    }
                ]
            },
            "platform": False,
        },
    )
    assert r.status_code == 200
    assert r.json()["data"]["authoritative_usable"] is False


def test_historical_revisions_and_supersession():
    client, token, _ = kclient()
    r1 = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "mat_x",
            "kind": "MATERIAL",
            "state": "SYNTHETIC",
            "family": "metal",
            "content": {"v": 1},
        },
    )
    assert r1.status_code == 200
    rec1 = r1.json()["data"]["record_id"]
    r2 = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "mat_x",
            "kind": "MATERIAL",
            "state": "SYNTHETIC",
            "family": "metal",
            "content": {"v": 2},
            "supersedes_record_id": rec1,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["data"]["revision"] == 2
    old = client.get(f"/v1/knowledge/entries/{rec1}", headers=auth(token)).json()["data"]
    assert old["state"] == "SUPERSEDED" and old["content"] == {"v": 1}  # history preserved
    exact = client.get("/v1/knowledge/entries/mat_x/revisions/1?kind=MATERIAL", headers=auth(token))
    assert exact.status_code == 200 and exact.json()["data"]["content"] == {"v": 1}


def test_cross_tenant_knowledge_access_denied():
    ca, ta, _ = kclient("org_a")
    cb, tb, _ = kclient("org_b")
    r = ca.post(
        "/v1/knowledge/entries",
        headers=auth(ta),
        json={
            "entry_id": "mat_secret",
            "kind": "MATERIAL",
            "family": "metal",
            "state": "SYNTHETIC",
            "content": {},
        },
    )
    rec = r.json()["data"]["record_id"]
    assert cb.get(f"/v1/knowledge/entries/{rec}", headers=auth(tb)).status_code == 404
    s = cb.post("/v1/knowledge/search", headers=auth(tb), json={"kind": "MATERIAL", "q": "secret"})
    assert all(e["organization_id"] != "org_a" for e in s.json()["data"]["results"])
    # platform research without reuse permission is not cross-tenant reusable
    rp = ca.post("/v1/knowledge/research/load", headers=auth(ta))
    assert rp.status_code == 403  # not the configured dev tenant in this app


# --- qualification correctness (11-26) ---------------------------------------


def _ev(
    db_engine,
    org,
    id_,
    prop,
    value,
    unit,
    method=None,
    cond=None,
    date="2026-12-01",
    uncertainty=None,
    state="QUALIFIED_WITHIN_SCOPE",
    review="REVIEWED",
    reuse=None,
    applicability=None,
    batch=None,
):
    from sqlalchemy.orm import sessionmaker

    from crr.knowledge_service import create_evidence

    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    with factory.begin() as session:
        return create_evidence(
            session,
            org=org,
            actor=f"act_{org}",
            id_=id_,
            evidence_kind="LAB_REPORT",
            state=state,
            title=f"evidence {id_}",
            claims={
                prop: {
                    "value": value,
                    "unit": unit,
                    "method": method,
                    "test_conditions": cond or {},
                    "uncertainty": uncertainty or {},
                }
            },
            method=method,
            test_conditions=cond or {},
            observation_date=date,
            review_status=review,
            reuse_permissions=reuse or {"allow_reuse": True},
            applicability=applicability
            or {"material_family": "polymer", "material_grade": "HDPE-SYNTH-DEMO"},
            batch_scope=batch or {},
            now=NOW,
        )


def test_complete_evidence_passes_and_missing_mandatory_is_unknown():
    client, token, engine = kclient()
    _ev(engine, "org_a", "ev1", "density", "0.95", "g/cm3", method="M1", cond={"temp_C": 23})
    r = client.post(
        "/v1/qualifications/evaluate",
        headers=auth(token),
        json={
            "requirements": [
                {
                    "requirement_id": "r1",
                    "property": "density",
                    "mandatory": True,
                    "kind": "range",
                    "min": "0.90",
                    "max": "1.00",
                    "unit": "g/cm3",
                    "method": "M1",
                    "test_conditions": {"temp_C": 23},
                },
            ],
            "evidence_ids": ["ev1"],
        },
    )
    assert r.status_code == 200 and r.json()["data"]["results"][0]["outcome"] == "PASS"
    r2 = client.post(
        "/v1/qualifications/evaluate",
        headers=auth(token),
        json={
            "requirements": [
                {
                    "requirement_id": "r2",
                    "property": "tensile",
                    "mandatory": True,
                    "kind": "min",
                    "value": "20",
                    "unit": "MPa",
                }
            ],
            "evidence_ids": ["ev1"],
        },
    )
    res = r2.json()["data"]["results"][0]
    assert res["outcome"] == "UNKNOWN" and res["reason_code"] == "MISSING_MANDATORY_EVIDENCE"


def test_failed_mandatory_blocks_and_preferred_distinct():
    client, token, engine = kclient()
    _ev(engine, "org_a", "ev1", "density", "1.20", "g/cm3")
    r = client.post(
        "/v1/qualifications/evaluate",
        headers=auth(token),
        json={
            "requirements": [
                {
                    "requirement_id": "r1",
                    "property": "density",
                    "mandatory": True,
                    "kind": "range",
                    "min": "0.90",
                    "max": "1.00",
                    "unit": "g/cm3",
                },
                {
                    "requirement_id": "r2",
                    "property": "density",
                    "mandatory": False,
                    "kind": "range",
                    "min": "0.90",
                    "max": "1.00",
                    "unit": "g/cm3",
                },
            ],
            "evidence_ids": ["ev1"],
        },
    )
    res = r.json()["data"]["results"]
    assert res[0]["outcome"] == "FAIL" and res[0]["mandatory"] is True
    assert res[1]["outcome"] == "FAIL" and res[1]["mandatory"] is False  # distinct


def test_expired_and_conflicting_and_batch_and_method_rules():
    client, token, engine = kclient()
    _ev(engine, "org_a", "ev_old", "density", "0.95", "g/cm3", date="2020-01-01")
    _ev(engine, "org_a", "ev_a", "tensile", "25", "MPa", method="M1")
    _ev(engine, "org_a", "ev_b", "tensile", "30", "MPa", method="M1")
    _ev(engine, "org_a", "ev_m", "elong", "5", "pct", method="M2")
    _ev(engine, "org_a", "ev_batch", "impact", "8", "kJ/m2", batch={"batch": "B1"})
    r = client.post(
        "/v1/qualifications/evaluate",
        headers=auth(token),
        json={
            "requirements": [
                {
                    "requirement_id": "r1",
                    "property": "density",
                    "mandatory": True,
                    "kind": "min",
                    "value": "0.9",
                    "unit": "g/cm3",
                    "freshness_days": 30,
                },
                {
                    "requirement_id": "r2",
                    "property": "tensile",
                    "mandatory": True,
                    "kind": "min",
                    "value": "20",
                    "unit": "MPa",
                    "method": "M1",
                },
                {
                    "requirement_id": "r3",
                    "property": "elong",
                    "mandatory": True,
                    "kind": "min",
                    "value": "4",
                    "unit": "pct",
                    "method": "M1",
                },
                {
                    "requirement_id": "r4",
                    "property": "impact",
                    "mandatory": True,
                    "kind": "min",
                    "value": "5",
                    "unit": "kJ/m2",
                },
            ],
            "evidence_ids": ["ev_old", "ev_a", "ev_b", "ev_m", "ev_batch"],
        },
    )
    res = {x["requirement_id"]: x for x in r.json()["data"]["results"]}
    assert res["r1"]["outcome"] == "UNKNOWN" and res["r1"]["reason_code"] == "EVIDENCE_EXPIRED"
    assert res["r2"]["outcome"] == "UNKNOWN" and res["r2"]["reason_code"] == "CONFLICTING_EVIDENCE"
    assert res["r3"]["outcome"] == "UNKNOWN" and res["r3"]["reason_code"] == "METHOD_INCOMPATIBLE"
    assert (
        res["r4"]["outcome"] == "PASS"
    )  # batch evidence still usable when no batch scope demanded


def test_uncertainty_guard_band_rule_explicit():
    client, token, engine = kclient()
    _ev(engine, "org_a", "ev_u", "width", "10.4", "mm", uncertainty={"value": "0.5", "unit": "mm"})
    strict = client.post(
        "/v1/qualifications/evaluate",
        headers=auth(token),
        json={
            "requirements": [
                {
                    "requirement_id": "r1",
                    "property": "width",
                    "mandatory": True,
                    "kind": "range",
                    "min": "10.0",
                    "max": "10.2",
                    "unit": "mm",
                    "uncertainty_rule": "strict",
                }
            ],
            "evidence_ids": ["ev_u"],
        },
    ).json()["data"]["results"][0]
    guard = client.post(
        "/v1/qualifications/evaluate",
        headers=auth(token),
        json={
            "requirements": [
                {
                    "requirement_id": "r1",
                    "property": "width",
                    "mandatory": True,
                    "kind": "range",
                    "min": "10.0",
                    "max": "10.2",
                    "unit": "mm",
                    "uncertainty_rule": "guard_band",
                }
            ],
            "evidence_ids": ["ev_u"],
        },
    ).json()["data"]["results"][0]
    assert strict["outcome"] == "FAIL" and guard["outcome"] == "PASS"


def _qual_and_evidence(client, token, engine, org="org_a"):
    _ev(
        engine,
        org,
        "ev_qual",
        "density",
        "0.95",
        "g/cm3",
        method="M1",
        applicability={
            "material_family": "polymer",
            "material_grade": "HDPE-SYNTH-DEMO",
            "supplier": "supA",
            "supplier_site": "site1",
            "applications": ["molding", "blow_molding"],
            "spec_revision": "rev1",
            "valid_until": "2027-01-01",
        },
    )
    q = client.post(
        "/v1/qualifications",
        headers=auth(token),
        json={
            "id": "qual_1",
            "scope": {
                "material_family": "polymer",
                "material_grade": "HDPE-SYNTH-DEMO",
                "supplier": "supA",
                "supplier_site": "site1",
                "receiving_organization": org,
                "receiving_facility": "plant1",
                "application": "molding",
                "process": "injection",
                "spec_revision": "rev1",
                "batch_scope": {"batch": "B1"},
                "test_methods": ["M1"],
            },
        },
    )
    assert q.status_code == 200, q.text
    client.post(
        "/v1/qualifications/qual_1/evidence",
        headers=auth(token),
        json={"evidence_ids": ["ev_qual"]},
    )
    return q.json()["data"]


def test_qualification_lifecycle_human_approval_only():
    client, token, engine = kclient()
    _qual_and_evidence(client, token, engine)
    # AI / plain writer cannot approve
    writer, wtoken, _ = kclient("org_a", [s for s in SCOPES if s != "qualifications:review"])
    bad = writer.post(
        "/v1/qualifications/qual_1/review",
        headers=auth(wtoken),
        json={"decision": "APPROVED_WITHIN_SCOPE", "reason": "self approve"},
    )
    assert bad.status_code == 403
    rev = client.post(
        "/v1/qualifications/qual_1/review",
        headers=auth(token),
        json={
            "decision": "APPROVED_WITHIN_SCOPE",
            "reason": "evidence reviewed within scope",
            "evidence_refs": ["ev_qual"],
            "applicable_spec_revision": "rev1",
        },
    )
    assert rev.status_code == 200, rev.text
    q = client.get("/v1/qualifications/qual_1", headers=auth(token)).json()["data"]
    assert q["status"] == "APPROVED_WITHIN_SCOPE" and q["approval_authority"] == "act_org_a"
    reviews = client.get("/v1/qualifications/qual_1/reviews", headers=auth(token)).json()["data"]
    assert len(reviews) == 1 and reviews[0]["reviewer_actor_id"] == "act_org_a"
    # duplicate approval from APPROVED is illegal
    again = client.post(
        "/v1/qualifications/qual_1/review",
        headers=auth(token),
        json={"decision": "APPROVED_WITHIN_SCOPE", "reason": "again"},
    )
    assert again.status_code == 409


def test_transfer_gap_never_transfers_authority():
    client, token, engine = kclient()
    _qual_and_evidence(client, token, engine)
    # superficially similar but inapplicable evidence: different site + not reviewed
    _ev(
        engine,
        "org_a",
        "ev_wrong_site",
        "density",
        "0.95",
        "g/cm3",
        applicability={"supplier": "supA", "supplier_site": "site2"},
        review="UNREVIEWED",
        reuse={"allow_reuse": True},
    )
    r = client.post(
        "/v1/qualifications/qual_1/transfer-gap",
        headers=auth(token),
        json={
            "proposed_scope": {
                "material_family": "polymer",
                "material_grade": "HDPE-SYNTH-DEMO",
                "supplier": "supA",
                "supplier_site": "site1",
                "application": "blow_molding",
                "spec_revision": "rev1",
            },
            "evidence_ids": ["ev_qual", "ev_wrong_site"],
        },
    )
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["reapproval_required"] is True and d["authorization_transferred"] is False
    assert "application" in d["changed_dimensions"][0]["key"] or any(
        c["key"] == "application" for c in d["changed_dimensions"]
    )
    assert any(x["evidence_id"] == "ev_qual" for x in d["reusable_evidence"])
    inapp = {x["evidence_id"]: x for x in d["inapplicable_evidence"]}
    assert "ev_wrong_site" in inapp


def test_gap_assessment_actions_prereqs_and_redundancy():
    client, token, engine = kclient()
    seed_tenant(engine)
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_g", "objective_text": "x"}
    )
    _ev(engine, "org_a", "ev_ok", "density", "0.95", "g/cm3", method="M1")
    r = client.post(
        "/v1/qualifications/gap-assess",
        headers=auth(token),
        json={
            "session_id": "ses_g",
            "proposed_scope": {"application": "molding"},
            "requirements": [
                {
                    "requirement_id": "r1",
                    "property": "density",
                    "mandatory": True,
                    "kind": "range",
                    "min": "0.9",
                    "max": "1.0",
                    "unit": "g/cm3",
                    "method": "M1",
                },
                {
                    "requirement_id": "r2",
                    "property": "ash_content",
                    "mandatory": True,
                    "kind": "max",
                    "value": "1",
                    "unit": "pct",
                },
            ],
            "evidence_ids": ["ev_ok"],
        },
    )
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    res = {x["requirement_id"]: x for x in d["requirement_results"]}
    assert res["r1"]["outcome"] == "PASS"
    assert res["r2"]["outcome"] == "UNKNOWN"
    assert (
        d["suppressed_redundant"]
        and d["suppressed_redundant"][0]["reason"] == "RESOLVED_BY_EXISTING_EVIDENCE"
    )
    act = [a for a in d["investigation_actions"] if a["requirement_id"] == "r2"]
    assert act and act[0]["action_type"] == "RETRIEVAL"
    lab = [
        a for a in d["investigation_actions"] if a["action_type"] == "LAB_QUALIFICATION_PROPOSAL"
    ]
    for a in lab:
        assert a["prerequisites"]  # prerequisites represented


# --- Genesis integration (27-35) ----------------------------------------------


def test_genesis_run_attaches_qualification_and_stale_on_change():
    client, token, engine = kclient()
    seed_tenant(engine)
    client.post("/v1/knowledge/fixtures/load", headers=auth(token))
    # authoritative application with one requirement
    app = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "app_molding",
            "kind": "APPLICATION",
            "state": "QUALIFIED_WITHIN_SCOPE",
            "content": {
                "requirements": [
                    {
                        "requirement_id": "r1",
                        "property": "density",
                        "mandatory": True,
                        "kind": "min",
                        "value": "0.9",
                        "unit": "g/cm3",
                    }
                ]
            },
        },
    )
    assert app.status_code == 200
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_1", "objective_text": "x"}
    )
    run = client.post("/v1/genesis/sessions/ses_1/run", headers=auth(token))
    assert run.status_code == 200
    qual = run.json()["data"]["qualification"]
    assert qual["requirements_evaluated"] == 1 and len(qual["assessments"]) >= 1
    # knowledge change marks hypotheses stale
    mat = client.post(
        "/v1/knowledge/search", headers=auth(token), json={"kind": "MATERIAL", "limit": 1}
    ).json()["data"]["results"][0]
    client.post(
        f"/v1/knowledge/entries/{mat['record_id']}/transition",
        headers=auth(token),
        params={"new_state": "REJECTED"},
    )
    impact = client.get(f"/v1/knowledge/impact/{mat['record_id']}", headers=auth(token)).json()[
        "data"
    ]
    assert impact["affected"] and impact["affected"][0]["marked_stale_at"] is not None
    ses = client.get("/v1/genesis/sessions/ses_1", headers=auth(token)).json()["data"]
    assert "qualification_assessments" in ses["state"]


def test_receipt_pins_knowledge_revision():
    client, token, engine = kclient()
    seed_tenant(engine)
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_1", "objective_text": "x"}
    )
    prog = client.post("/v1/genesis/sessions/ses_1/run", headers=auth(token)).json()["data"][
        "programme_id"
    ]
    rec = client.post(
        f"/v1/genesis/programmes/{prog}/receipt",
        headers=auth(token),
        json={"id": "rec_1", "decision": "APPROVED", "rationale": "ok"},
    )
    assert rec.status_code == 200
    assert rec.json()["data"]["applicable_knowledge_revision"]


# --- security and persistence (36-45) -----------------------------------------


def test_cross_tenant_qualification_and_evidence_denied():
    ca, ta, ea = kclient("org_a")
    cb, tb, _ = kclient("org_b")
    _qual_and_evidence(ca, ta, ea)
    _ev(ea, "org_a", "ev_private", "density", "0.95", "g/cm3")
    assert cb.get("/v1/qualifications/qual_1", headers=auth(tb)).status_code == 404
    assert cb.get("/v1/knowledge/evidence/ev_private", headers=auth(tb)).status_code == 404
    assert (
        cb.post(
            "/v1/qualifications/evaluate",
            headers=auth(tb),
            json={
                "requirements": [
                    {
                        "requirement_id": "r",
                        "property": "density",
                        "mandatory": True,
                        "kind": "min",
                        "value": "0.9",
                        "unit": "g/cm3",
                    }
                ],
                "evidence_ids": ["ev_private"],
            },
        ).json()["data"]["results"][0]["outcome"]
        == "UNKNOWN"
    )


def test_gap_assessment_does_not_mutate_canonical_records():
    client, token, engine = kclient()
    seed_tenant(engine)
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_1", "objective_text": "x"}
    )
    client.post(
        "/v1/qualifications/gap-assess",
        headers=auth(token),
        json={
            "session_id": "ses_1",
            "proposed_scope": {"application": "x"},
            "requirements": [
                {
                    "requirement_id": "r",
                    "property": "p",
                    "mandatory": True,
                    "kind": "min",
                    "value": "1",
                    "unit": "t",
                }
            ],
            "evidence_ids": [],
        },
    )
    from sqlalchemy.orm import sessionmaker

    from crr.models import ResourceState

    # canonical resource state untouched by the derived assessment
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        st = session.scalar(select(ResourceState).where(ResourceState.id == "rst_a"))
        assert str(st.quantity_value) == "100.000"
