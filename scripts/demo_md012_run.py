#!/usr/bin/env python3
"""MD012 CP80 — integrated synthetic industrial coordination demonstration.

Walks the supported journey over the real HTTP API (in-process TestClient,
throwaway SQLite): assessment -> opportunity -> freshness revalidation ->
offer -> agreement -> reservation -> transaction -> execution plan ->
planned/reported operations -> workflow graph -> stale detection -> denial.
Synthetic only; nothing real is committed, reserved, executed or verified.

    python scripts/demo_md012_run.py
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, update  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from crr.api import create_app  # noqa: E402
from crr.capability_model import Capability  # noqa: E402
from crr.demand_model import Demand  # noqa: E402
from crr.models import (  # noqa: E402
    Actor,
    APIKey,
    Base,
    Location,
    Organization,
    Resource,
    ResourceState,
)
from crr.transformation_model import Transformation  # noqa: E402

NOW = datetime.now(UTC).replace(microsecond=0)
LATER = NOW + timedelta(hours=8)
END = NOW + timedelta(days=3)
REG = "CRR-UNITS-0.1"
ORG = "org_demo_md012"
TOKEN = "demo-md012-synthetic-only"
BUYER_TOKEN = "demo-md012-buyer-synthetic-only"
SCOPES = [
    "assessments:compute", "routes:compute",
    "opportunities:write", "opportunities:read",
    "offers:write", "offers:read",
    "agreements:write", "agreements:read",
    "reservations:write", "reservations:read",
    "transactions:write", "transactions:read",
    "executions:write", "executions:read", "executions:plan", "execution:operate",
]

RESULTS: list[tuple[int, str, str]] = []


def step(n, name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((n, name, "PASS" if ok else "FAIL"))
    print(f"[{n}] {'PASS' if ok else 'FAIL'} {name}" + (f" — {detail}" if detail else ""))


def h(key: str = "") -> dict[str, str]:
    out = {"Authorization": f"Bearer {TOKEN}"}
    if key:
        out["Idempotency-Key"] = key
    return out


def seed() -> tuple[TestClient, object]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id=ORG, name="Demo", status="ACTIVE", created_at=NOW))
        session.add(Actor(id=f"act_{ORG}", organization_id=ORG, name="Admin",
                          role="ORG_ADMIN", active=True, created_at=NOW))
        session.add(Actor(id=f"act_{ORG}_buyer", organization_id=ORG, name="Buyer",
                          role="ORG_ADMIN", active=True, created_at=NOW))
        session.add(Location(id=f"loc_{ORG}", organization_id=ORG, name="Yard", address=None,
                             latitude=None, longitude=None, jurisdiction="SA-RYD",
                             provenance={"source_type": "DEMO"}, created_at=NOW))
        session.add(APIKey(id=f"key_{ORG}", organization_id=ORG, actor_id=f"act_{ORG}",
                           secret_hash=sha256(TOKEN.encode()).hexdigest(),
                           scopes=SCOPES, revoked=False, created_at=NOW))
        session.add(APIKey(id=f"key_{ORG}_buyer", organization_id=ORG,
                           actor_id=f"act_{ORG}_buyer",
                           secret_hash=sha256(BUYER_TOKEN.encode()).hexdigest(),
                           scopes=["offers:read", "offers:write", "agreements:write"],
                           revoked=False, created_at=NOW))
        session.add(Resource(id=f"res_{ORG}", organization_id=ORG, resource_type="HDPE_OFFCUT",
                             description=None, version=1, created_by=f"act_{ORG}",
                             provenance={"source_type": "DEMO"}, created_at=NOW))
        session.add(ResourceState(
            id="rst_demo", organization_id=ORG, resource_id=f"res_{ORG}", resource_version=1,
            state_type="HDPE_OFFCUT", quantity_value=Decimal("100.000"), unit="t",
            unit_registry_version=REG, location_id=f"loc_{ORG}", effective_at=NOW,
            recorded_at=NOW, created_by=f"act_{ORG}", provenance={"source_type": "DEMO"},
            quality={}, physical_properties={}, predecessor_state_ids=[],
        ))
        session.add(Capability(
            id="cap_demo", organization_id=ORG, accepted_inputs=[{"state_type": "HDPE_OFFCUT"}],
            output_specifications={"state_type": "HDPE_PELLET"}, transformation_ids=["tr_demo"],
            capacity_value=Decimal("200"), unit="t", unit_registry_version=REG,
            minimum_batch_value=None, location_id=f"loc_{ORG}",
            operating_window_start=NOW - timedelta(hours=2),
            operating_window_end=LATER + timedelta(hours=2),
            processing_cost={"per_input_unit": {"value": "50", "currency": "SAR"}},
            certifications=[], regulatory_constraints={}, status="ACTIVE", version=1,
            created_by=f"act_{ORG}", provenance={"source_type": "DEMO"},
            created_at=NOW, updated_at=NOW,
        ))
        session.add(Transformation(
            id="tr_demo", organization_id=ORG,
            input_specifications=[{"state_type": "HDPE_OFFCUT"}],
            output_specifications=[{"state_type": "HDPE_PELLET"}],
            yield_min_value=Decimal("0.70"), yield_target_value=Decimal("0.80"),
            yield_max_value=Decimal("0.90"), loss_residuals=[], duration_seconds=3600,
            capacity_value=Decimal("200"), unit="t", unit_registry_version=REG,
            cost_metadata={}, quality_effects={}, regulatory_requirements={},
            eligible_capability_ids=["cap_demo"], eligible_location_ids=[f"loc_{ORG}"],
            status="ACTIVE", version=1, created_by=f"act_{ORG}",
            provenance={"source_type": "DEMO"}, created_at=NOW, updated_at=NOW,
        ))
        session.add(Demand(
            id="dem_demo", organization_id=ORG, required_state="HDPE_PELLET",
            quantity_min_value=Decimal("10"), quantity_target_value=Decimal("20"),
            quantity_max_value=Decimal("30"), remaining_quantity_value=Decimal("20"), unit="t",
            unit_registry_version=REG, status="ACTIVE", location_constraints={},
            timing_start=NOW - timedelta(hours=1), timing_end=END, quality_requirements={},
            pricing_constraints={"price_per_unit": {"value": "100", "currency": "SAR"}},
            certifications=[], regulatory_constraints={}, substitutions=[], recurrence={},
            version=1, created_by=f"act_{ORG}", provenance={"source_type": "DEMO"},
            created_at=NOW, updated_at=NOW,
        ))
    return TestClient(create_app(factory)), engine


def main() -> int:
    client, engine = seed()

    # 1-3. computational assessment (direct + transformed, depth 2)
    r = client.post("/v1/assessments/resource", headers=h(),
                    json={"resource_state_id": "rst_demo", "limits": {"max_depth": 2},
                          "economics": {"currency": "SAR",
                                        "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                                        "fixed_costs_applicable": False}})
    d = r.json()["data"]
    step(1, "assessment: direct + transformed candidates",
         any(len(c["legs"]) == 1 for c in d["candidates"]), f"{len(d['candidates'])} candidates")
    step(2, "assessment: transformed route feasible",
         any(c["legs"][0]["kind"] == "TRANSFORMATION" and c["status"] == "FEASIBLE"
             for c in d["candidates"]))

    # 4. route compute -> 5. opportunity (human review boundary: explicit command)
    rc = client.post("/v1/routes/compute", headers=h(),
                     json={"source_resource_state_id": "rst_demo", "target_demand_id": "dem_demo",
                           "optimization": {"policy_id": "policy-duration", "policy_version": 1,
                                            "objective": "MIN_DURATION", "calculation_version": "1",
                                            "allow_negative": False}})
    rd = rc.json()["data"]
    candidate = next(c for c in rd["candidates"] if c["status"] == "FEASIBLE")
    # the opportunity contract fingerprints the single referenced candidate
    from crr.domain.optimization import fingerprint_candidates
    from crr.domain.routing import RouteCandidate, RouteLeg, RouteStatus

    rebuilt = RouteCandidate(
        id=candidate["id"], organization_id=candidate["organization_id"],
        source_resource_state_id=candidate["source_resource_state_id"],
        target_demand_id=candidate["target_demand_id"],
        legs=tuple(RouteLeg(**leg) for leg in candidate["legs"]),
        status=RouteStatus(candidate["status"]),
        rejections=(), source_version=candidate["source_version"],
        target_version=candidate["target_version"],
        evaluated_at=datetime.fromisoformat(candidate["evaluated_at"]),
        provenance=candidate["provenance"],
    )
    fingerprint = fingerprint_candidates((rebuilt,))
    step(3, "route compute with fingerprint", candidate["status"] == "FEASIBLE")
    opp = client.post("/v1/opportunities", headers=h("opp-1"),
                      json={"id": "opp_demo", "route_candidate": candidate,
                            "candidate_set_fingerprint": fingerprint,
                            "source_resource_state_id": "rst_demo", "target_demand_id": "dem_demo",
                            "valid_from": (NOW - timedelta(hours=1)).isoformat(),
                            "valid_until": END.isoformat(),
                            "quantity_value": "20.000", "quantity_unit": "t",
                            "unit_registry_version": REG, "currency": "SAR",
                            "provenance": {"source_type": "DEMO"}, "status": "OPEN"})
    step(4, "opportunity created from reviewed route", opp.status_code == 201, opp.text[:60] if opp.status_code != 201 else "opp_demo")

    # 5. freshness revalidation: FRESH now
    rv = client.post("/v1/opportunities/opp_demo/revalidate", headers=h())
    step(5, "freshness revalidation FRESH", rv.json()["data"]["verdict"] == "FRESH")

    # 6-8. commercial chain: offer -> accept -> agreement
    off = client.post("/v1/offers", headers=h("off-1"),
                      json={"id": "off_demo", "opportunity_id": "opp_demo", "opportunity_version": 1,
                            "proposer_actor_id": f"act_{ORG}", "recipient_actor_id": f"act_{ORG}_buyer",
                            "quantity_value": "20.000", "quantity_unit": "t",
                            "unit_registry_version": REG, "price": "120.00", "currency": "SAR",
                            "delivery_terms": {"incoterm": "DAP"},
                            "timing_terms": {"delivery_by": (END - timedelta(days=1)).date().isoformat()},
                            "route_assumptions": {"opportunity_version": 1},
                            "conditions": {"inspection": "required"},
                            "valid_from": (NOW - timedelta(hours=1)).isoformat(),
                            "valid_until": END.isoformat(),
                            "provenance": {"source_type": "DEMO"}, "status": "OPEN"})
    step(6, "synthetic offer created", off.status_code == 201, off.text[:80] if off.status_code != 201 else "off_demo")
    buyer_h = {"Authorization": f"Bearer {BUYER_TOKEN}", "Idempotency-Key": "off-acc"}
    acc = client.patch("/v1/offers/off_demo", json={"status": "ACCEPTED"},
                       headers=buyer_h | {"If-Match": off.headers.get("ETag", '"version-1"')})
    step(7, "offer accepted (human command)", acc.status_code == 200, acc.text[:60] if acc.status_code != 200 else "ACCEPTED")
    agr = client.post("/v1/agreements", json={"offer_id": "off_demo"},
                      headers={"Authorization": f"Bearer {BUYER_TOKEN}", "Idempotency-Key": "agr-1"})
    step(8, "agreement formed", agr.status_code == 201, agr.text[:60] if agr.status_code != 201 else agr.json()["data"]["id"])
    agreement_id = agr.json()["data"]["id"]

    # 9-10. reservation + transaction
    res = client.post("/v1/reservations", headers=h("res-1"),
                      json={"agreement_id": agreement_id, "resource_state_id": "rst_demo",
                            "resource_state_version": 1, "quantity_value": "20.000",
                            "quantity_unit": "t", "unit_registry_version": REG,
                            "expires_at": END.isoformat()})
    step(9, "reservation on source quantity (yield-adjusted basis)", res.status_code == 201,
         res.text[:80] if res.status_code != 201 else f"{res.json()['data']['id']} qty={res.json()['data']['quantity']['value']}")
    txn = client.post("/v1/transactions", headers=h("txn-1"),
                      json={"agreement_id": agreement_id,
                            "reservation_ids": [res.json()["data"]["id"]]})
    step(10, "transaction (planned coordination)", txn.status_code == 201,
         txn.text[:60] if txn.status_code != 201 else txn.json()["data"]["id"])

    # 11-13. execution: schedule transaction -> plan -> planned op -> reported op
    txn_id = txn.json()["data"]["id"]
    sched = client.patch(f"/v1/transactions/{txn_id}",
                         json={"status": "SCHEDULED", "scheduled_for": (NOW + timedelta(days=1)).isoformat()},
                         headers=h("txn-sched") | {"If-Match": txn.headers.get("ETag", '"version-1"')})
    step("10b", "transaction scheduled (human command)", sched.status_code == 200,
         sched.text[:120] if sched.status_code != 200 else "SCHEDULED")
    ex = client.post("/v1/executions", headers=h("ex-1"),
                     json={"transaction_id": txn_id})
    ex_id = ex.json()["data"]["id"] if ex.status_code == 201 else ""
    step(11, "execution plan (PLANNED, not actual)", ex.status_code == 201 and ex.json()["data"]["status"] == "PLANNED", (ex_id or ex.text[:200]))
    etag = ex.headers.get("etag", '"version-1"')
    pop = client.post(f"/v1/executions/{ex_id}/operations/planned", headers=h("op-1") | {"If-Match": etag},
                      json={"operation_type": "PICKUP", "planned_for": (NOW + timedelta(days=1)).isoformat()})
    step(12, "planned operation recorded", pop.status_code == 201 and pop.json()["data"]["operations"][0]["mode"] == "PLANNED", pop.text[:200] if pop.status_code != 201 else "")
    rep = client.post(f"/v1/executions/{ex_id}/operations/reported",
                      headers=h("op-2") | {"If-Match": pop.headers.get("etag", '"version-2"')},
                      json={"planned_operation_id": pop.json()["data"]["operations"][0]["id"],
                            "occurred_at": (NOW + timedelta(days=1)).isoformat(),
                            "location_id": f"loc_{ORG}",
                            "quantity_value": "20.000", "quantity_unit": "t",
                            "unit_registry_version": REG})
    step(13, "reported operation (report != verified)", rep.status_code == 201,
         rep.text[:100] if rep.status_code != 201 else "REPORTED")

    # 14. workflow graph
    wf = client.get("/v1/opportunities/opp_demo/workflow", headers=h())
    wd = wf.json()["data"]
    step(14, "workflow reference graph", wf.status_code == 200
         and len(wd["offers"]) == 1 and len(wd["agreements"]) == 1 and len(wd["reservations"]) == 1
         and len(wd["executions"]) == 1 and len(wd["operations"]) >= 1,
         f"offers={len(wd['offers'])} agreements={len(wd['agreements'])} executions={len(wd['executions'])}")

    # 15. freshness revalidation after demand revision -> STALE
    with engine.begin() as connection:
        connection.execute(update(Demand).where(Demand.id == "dem_demo").values(version=2))
    rv2 = client.post("/v1/opportunities/opp_demo/revalidate", headers=h())
    step(15, "stale basis detected after canonical change", rv2.json()["data"]["verdict"] == "STALE"
         and any("DEMAND_VERSION_CHANGED" in x for x in rv2.json()["data"]["reasons"]))

    # 16. authorization denial: token without scopes
    denied = client.post("/v1/opportunities/opp_demo/revalidate",
                         headers={"Authorization": "Bearer wrong"})
    step(16, "authorization denial for unknown principal", denied.status_code in (401, 403))

    failed = [r for r in RESULTS if r[2] == "FAIL"]
    print(f"\n=== MD012 DEMO: {len(RESULTS) - len(failed)}/{len(RESULTS)} steps passed "
          "(synthetic only; no authorization granted) ===")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
