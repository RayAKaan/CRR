"""MD018 Genesis tests: intents, sessions, discovery loop, investigation policy,
budget reservations (atomic + idempotent), receipts, tenant isolation, scopes.

The concurrency test at the bottom runs only with CRR_TEST_POSTGRES_URL set
(real PostgreSQL), mirroring tests/test_postgres_foundation.py.
"""

from __future__ import annotations

import os
import threading
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.capability_model import Capability
from crr.database import make_engine
from crr.demand_model import Demand
from crr.genesis_model import BudgetReservation, InvestigationBudget
from crr.genesis_service import ScenarioBound, plan_investigations
from crr.models import Actor, APIKey, Base, Location, Organization, Resource, ResourceState
from crr.transformation_model import Transformation

NOW = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
LATER = NOW + timedelta(days=30)
REG = "CRR-UNITS-0.1"


def make_client(org_id: str = "org_a", scopes: list[str] | None = None):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    token = f"secret-{org_id}"
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="Tenant", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"act_{org_id}",
                organization_id=org_id,
                name="Admin",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            Location(
                id=f"loc_{org_id}",
                organization_id=org_id,
                name="Yard",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "TEST"},
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"key_{org_id}",
                organization_id=org_id,
                actor_id=f"act_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=scopes or ["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory)), token, engine


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed_tenant(engine, org_id="org_a"):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(
            Resource(
                id="res_a",
                organization_id=org_id,
                resource_type="HDPE_OFFCUT",
                description=None,
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
            )
        )
        session.add(
            ResourceState(
                id="rst_a",
                organization_id=org_id,
                resource_id="res_a",
                resource_version=1,
                state_type="HDPE_OFFCUT",
                quantity_value="100.000",
                unit="t",
                unit_registry_version=REG,
                location_id=f"loc_{org_id}",
                effective_at=NOW,
                recorded_at=NOW,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                quality={},
                physical_properties={},
                predecessor_state_ids=[],
            )
        )
        for dem_id, state in (("dem_direct", "HDPE_OFFCUT"), ("dem_pellet", "HDPE_PELLET")):
            session.add(
                Demand(
                    id=dem_id,
                    organization_id=org_id,
                    required_state=state,
                    quantity_min_value=Decimal("10.000"),
                    quantity_target_value=Decimal("20.000"),
                    quantity_max_value=Decimal("30.000"),
                    remaining_quantity_value=Decimal("20.000"),
                    unit="t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=NOW - timedelta(hours=1),
                    timing_end=LATER,
                    quality_requirements={},
                    pricing_constraints={},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by=f"act_{org_id}",
                    provenance={"source_type": "TEST"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
        session.add(
            Capability(
                id="cap_a",
                organization_id=org_id,
                accepted_inputs=[{"state_type": "HDPE_OFFCUT"}],
                output_specifications={"state_type": "HDPE_PELLET"},
                transformation_ids=["tr_a"],
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=REG,
                minimum_batch_value=None,
                location_id=f"loc_{org_id}",
                operating_window_start=NOW - timedelta(hours=2),
                operating_window_end=LATER + timedelta(hours=2),
                processing_cost={"per_input_unit": {"value": "50", "currency": "SAR"}},
                certifications=[],
                regulatory_constraints={},
                status="ACTIVE",
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )
        session.add(
            Transformation(
                id="tr_a",
                organization_id=org_id,
                input_specifications=[{"state_type": "HDPE_OFFCUT"}],
                output_specifications=[{"state_type": "HDPE_PELLET"}],
                yield_min_value=Decimal("0.70"),
                yield_target_value=Decimal("0.80"),
                yield_max_value=Decimal("0.90"),
                loss_residuals=[],
                duration_seconds=3600,
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=REG,
                cost_metadata={},
                quality_effects={},
                regulatory_requirements={},
                eligible_capability_ids=["cap_a"],
                eligible_location_ids=[f"loc_{org_id}"],
                status="ACTIVE",
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )


GENESIS_SCOPES = ["genesis:read", "genesis:write", "budgets:write", "genesis:decide"]


def test_intent_crud_and_tenant_isolation():
    client_a, token_a, _ = make_client("org_a", GENESIS_SCOPES)
    client_b, token_b, _ = make_client("org_b", GENESIS_SCOPES)
    r = client_a.post(
        "/v1/genesis/intents",
        headers=auth(token_a),
        json={
            "id": "int_1",
            "objective_text": "Find value for our HDPE offcut",
            "economic_perspective": "SUPPLIER",
            "currency": "SAR",
            "time_horizon_days": 60,
            "investigation_budget": {"total_amount": "1000"},
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()["data"]
    assert body["id"] == "int_1" and body["status"] == "ACTIVE" and body["version"] == 1
    assert (
        client_a.get("/v1/genesis/intents", headers=auth(token_a)).json()["data"][0]["id"]
        == "int_1"
    )
    assert client_a.get("/v1/genesis/intents/int_1", headers=auth(token_a)).status_code == 200
    # tenant isolation: org_b cannot see org_a's intent
    assert client_b.get("/v1/genesis/intents", headers=auth(token_b)).json()["data"] == []
    assert client_b.get("/v1/genesis/intents/int_1", headers=auth(token_b)).status_code == 404
    # duplicate id -> 409
    dup = client_a.post(
        "/v1/genesis/intents",
        headers=auth(token_a),
        json={"id": "int_1", "objective_text": "dup"},
    )
    assert dup.status_code == 409


def test_scope_enforcement():
    client, token, _ = make_client("org_c", ["genesis:read"])
    r = client.post(
        "/v1/genesis/intents", headers=auth(token), json={"id": "x", "objective_text": "y"}
    )
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "SCOPE_REQUIRED"
    noauth = client.post("/v1/genesis/intents", json={"id": "x", "objective_text": "y"})
    assert noauth.status_code == 401


def test_discovery_session_run_produces_programme_and_episode():
    client, token, engine = make_client("org_a", GENESIS_SCOPES)
    seed_tenant(engine)
    client.post(
        "/v1/genesis/intents",
        headers=auth(token),
        json={"id": "int_1", "objective_text": "Discover uses for HDPE offcut", "currency": "SAR"},
    )
    s = client.post(
        "/v1/genesis/sessions",
        headers={**auth(token)},
        json={"id": "ses_1", "intent_id": "int_1", "bounds": {"max_depth": 2}},
    )
    assert s.status_code == 200, s.text
    assert s.json()["data"]["objective"]["compiler"] == "CRR_OBJECTIVE_COMPILER_V1"
    run = client.post("/v1/genesis/sessions/ses_1/run", headers=auth(token))
    assert run.status_code == 200, run.text
    summary = run.json()["data"]
    assert summary["supported"] >= 1  # direct HDPE_OFFCUT demand is feasible
    assert summary["coverage"]["truncated"] is False
    assert "disclosure" in summary["coverage"]
    hyps = client.get("/v1/genesis/sessions/ses_1/hypotheses", headers=auth(token)).json()["data"]
    assert any(h["status"] == "SUPPORTED" for h in hyps)
    prog = client.get(
        f"/v1/genesis/programmes/{summary['programme_id']}", headers=auth(token)
    ).json()["data"]
    assert prog["ranked_opportunities"] and prog["coverage_disclosure"]["hypotheses_evaluated"] >= 1
    ep = client.get(f"/v1/genesis/episodes/{summary['episode_id']}", headers=auth(token)).json()[
        "data"
    ]
    assert ep["outcome"]["supported"] == summary["supported"]
    assert ep["reuse_permissions"]["share_cross_tenant"] is False
    vals = client.get("/v1/genesis/value", headers=auth(token)).json()["data"]
    assert vals and vals[0]["stage"] in ("IDENTIFIED", "CONDITIONAL")
    ses = client.get("/v1/genesis/sessions/ses_1", headers=auth(token)).json()["data"]
    assert ses["status"] == "COMPLETED" and ses["state"]["runs"] == 1
    # rerun on COMPLETED session is rejected (fail-closed)
    assert client.post("/v1/genesis/sessions/ses_1/run", headers=auth(token)).status_code == 409


def test_investigation_plan_abstains_without_declared_bounds():
    client, token, _ = make_client("org_a", GENESIS_SCOPES)
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_1", "objective_text": "x"}
    )
    r = client.post(
        "/v1/genesis/sessions/ses_1/plan",
        headers=auth(token),
        json={"actions": ["RETRIEVAL", "EXPERT_REVIEW"]},
    )
    assert r.status_code == 200
    planned = r.json()["data"]["planned"]
    assert planned[-1]["action_type"] == "STOP"
    assert "abstains" in planned[-1]["rationale"] or "early stopping" in planned[-1]["rationale"]


def test_investigation_plan_ranks_by_declared_lower_bound():
    client, token, _ = make_client("org_a", GENESIS_SCOPES)
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_1", "objective_text": "x"}
    )
    r = client.post(
        "/v1/genesis/sessions/ses_1/plan",
        headers=auth(token),
        json={
            "actions": ["RETRIEVAL", "EXPERT_REVIEW", "LAB_QUALIFICATION_PROPOSAL"],
            "scenarios": [
                {
                    "label": "optimistic",
                    "decision_value_after": "1000",
                    "decision_value_before": "800",
                },
                {
                    "label": "pessimistic",
                    "decision_value_after": "810",
                    "decision_value_before": "800",
                },
            ],
        },
    )
    assert r.status_code == 200, r.text
    planned = r.json()["data"]["planned"]
    # lower bound = min(200, 10) - cost; RETRIEVAL +5, EXPERT_REVIEW -90, LAB -490
    by_type = {p["action_type"]: p for p in planned}
    assert Decimal(by_type["RETRIEVAL"]["net_value_lower_bound"]) == Decimal("5")
    assert Decimal(by_type["EXPERT_REVIEW"]["net_value_lower_bound"]) == Decimal("-90")
    assert planned[0]["action_type"] == "RETRIEVAL"  # highest net lower bound first
    # unknown action rejected
    bad = client.post(
        "/v1/genesis/sessions/ses_1/plan",
        headers=auth(token),
        json={"actions": ["MAGIC"]},
    )
    assert bad.status_code == 422


def test_budget_reserve_idempotent_and_fail_closed():
    client, token, _ = make_client("org_a", GENESIS_SCOPES)
    b = client.post(
        "/v1/genesis/budgets",
        headers=auth(token),
        json={"id": "bud_1", "currency": "SAR", "total_amount": "100"},
    )
    assert b.status_code == 200, b.text
    assert b.json()["data"]["remaining_amount"] == "100"
    r1 = client.post(
        "/v1/genesis/budgets/bud_1/reserve",
        headers={**auth(token), "Idempotency-Key": "key-1"},
        json={"amount": "60"},
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["data"]["status"] == "RESERVED"
    # duplicate idempotency key replays the SAME reservation (no double spend)
    r1dup = client.post(
        "/v1/genesis/budgets/bud_1/reserve",
        headers={**auth(token), "Idempotency-Key": "key-1"},
        json={"amount": "60"},
    )
    assert r1dup.status_code == 200 and r1dup.json()["data"]["id"] == r1.json()["data"]["id"]
    bud = client.get("/v1/genesis/budgets/bud_1", headers=auth(token)).json()["data"]
    assert bud["reserved_amount"] == "60" and bud["remaining_amount"] == "40"
    # 60 more would exceed remaining 40 -> fail closed
    r2 = client.post(
        "/v1/genesis/budgets/bud_1/reserve",
        headers={**auth(token), "Idempotency-Key": "key-2"},
        json={"amount": "60"},
    )
    assert r2.status_code == 409 and r2.json()["error"]["code"] == "BUDGET_EXCEEDED"
    # same key with a different request body -> conflict, no cross-tenant/target leak
    r_conf = client.post(
        "/v1/genesis/budgets/bud_1/reserve",
        headers={**auth(token), "Idempotency-Key": "key-1"},
        json={"amount": "10"},
    )
    assert r_conf.status_code == 409 and r_conf.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    # a key used by another tenant is invisible (no existence leak): org_b uses key-1 fresh
    client_b, token_b, _ = make_client("org_b", GENESIS_SCOPES)
    client_b.post(
        "/v1/genesis/budgets",
        headers=auth(token_b),
        json={"id": "bud_1", "currency": "SAR", "total_amount": "100"},
    )
    r_cross = client_b.post(
        "/v1/genesis/budgets/bud_1/reserve",
        headers={**auth(token_b), "Idempotency-Key": "key-1"},
        json={"amount": "60"},
    )
    assert r_cross.status_code == 200  # created fresh in org_b; org_a's key not disclosed
    # missing idempotency key rejected
    r3 = client.post(
        "/v1/genesis/budgets/bud_1/reserve", headers=auth(token), json={"amount": "10"}
    )
    assert r3.status_code == 409
    # settle consume
    s = client.post(
        "/v1/genesis/budgets/settle",
        headers=auth(token),
        json={"idempotency_key": "key-1", "consume": True},
    )
    assert s.status_code == 200 and s.json()["data"]["status"] == "CONSUMED"
    bud = client.get("/v1/genesis/budgets/bud_1", headers=auth(token)).json()["data"]
    assert (
        bud["consumed_amount"] == "60"
        and bud["reserved_amount"] == "0"
        and bud["remaining_amount"] == "40"
    )
    # release path
    client.post(
        "/v1/genesis/budgets/bud_1/reserve",
        headers={**auth(token), "Idempotency-Key": "key-3"},
        json={"amount": "10"},
    )
    s2 = client.post(
        "/v1/genesis/budgets/settle",
        headers=auth(token),
        json={"idempotency_key": "key-3", "consume": False},
    )
    assert s2.json()["data"]["status"] == "RELEASED"
    bud = client.get("/v1/genesis/budgets/bud_1", headers=auth(token)).json()["data"]
    assert bud["remaining_amount"] == "40"


def test_decision_receipt_requires_human_scope():
    client, token, engine = make_client("org_a", GENESIS_SCOPES)
    seed_tenant(engine)
    client.post(
        "/v1/genesis/sessions", headers=auth(token), json={"id": "ses_1", "objective_text": "x"}
    )
    summary = client.post("/v1/genesis/sessions/ses_1/run", headers=auth(token)).json()["data"]
    prog_id = summary["programme_id"]
    rec = client.post(
        f"/v1/genesis/programmes/{prog_id}/receipt",
        headers=auth(token),
        json={"id": "rec_1", "decision": "APPROVED", "rationale": "Supported by Core evaluation."},
    )
    assert rec.status_code == 200, rec.text
    assert rec.json()["data"]["approver_actor_id"] == "act_org_a"
    assert rec.json()["data"]["applicable_knowledge_revision"] != ""
    prog = client.get(f"/v1/genesis/programmes/{prog_id}", headers=auth(token)).json()["data"]
    assert prog["status"] == "DECIDED"
    dup = client.post(
        f"/v1/genesis/programmes/{prog_id}/receipt",
        headers=auth(token),
        json={"id": "rec_2", "decision": "REJECTED", "rationale": "dup"},
    )
    assert dup.status_code == 409
    # a read-only key cannot decide
    ro_client, ro_token, _ = make_client("org_a", ["genesis:read"])
    blocked = ro_client.post(
        f"/v1/genesis/programmes/{prog_id}/receipt",
        headers=auth(ro_token),
        json={"id": "rec_3", "decision": "APPROVED", "rationale": "nope"},
    )
    assert blocked.status_code == 403


def test_policy_unit_no_invented_probabilities():
    stop = plan_investigations(
        candidate_actions=["RETRIEVAL"],
        scenarios=[],
        currency="SAR",
        remaining_budget=Decimal("100"),
    )
    assert stop[0].action_type == "STOP" and "abstains" in stop[0].rationale
    planned = plan_investigations(
        candidate_actions=["RETRIEVAL", "STOP"],
        scenarios=[ScenarioBound("s", "110", "100")],
        currency="SAR",
        remaining_budget=Decimal("100"),
    )
    assert planned[0].action_type == "RETRIEVAL" and planned[0].net_value_lower_bound == Decimal(
        "5"
    )


# --- real PostgreSQL concurrency test (PG-gated) -----------------------------


@pytest.fixture
def postgres_factory(monkeypatch):
    value = os.getenv("CRR_TEST_POSTGRES_URL")
    if not value:
        pytest.skip("requires CRR_TEST_POSTGRES_URL for isolated PostgreSQL tests")
    from uuid import uuid4

    url = make_url(value)
    admin = create_engine(url)
    schema = f"test_{uuid4().hex}"
    with admin.begin() as connection:
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
    scoped = url.update_query_dict({"options": f"-c search_path={schema},public"})
    engine = make_engine(scoped.render_as_string(hide_password=False))
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr("crr.database.SessionLocal", factory)
    yield factory, engine
    engine.dispose()
    with admin.begin() as connection:
        connection.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
    admin.dispose()


def test_budget_reservation_concurrent_atomic_on_postgres(postgres_factory):
    """Two concurrent reservations of 60 against a 100 budget: exactly one wins."""
    factory, engine = postgres_factory
    from uuid import uuid4

    from crr.genesis_service import open_budget, reserve
    from crr.models import Actor, Organization

    org = f"org_pg_{uuid4().hex[:8]}"
    bud = f"bud_{uuid4().hex[:8]}"
    keys = [f"k_{uuid4().hex[:12]}", f"k_{uuid4().hex[:12]}"]
    with factory.begin() as session:
        session.add(Organization(id=org, name="PG", status="ACTIVE", created_at=NOW))
        session.flush()  # PG enforces FKs; parents first
        session.add(
            Actor(
                id=f"act_{org}",
                organization_id=org,
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
    with factory.begin() as session:
        open_budget(
            session,
            org=org,
            actor=f"act_{org}",
            budget_id=bud,
            currency="SAR",
            total_amount="100",
            session_id=None,
            now=NOW,
        )
    results: list[str] = []
    errors: list[str] = []

    def worker(key: str):
        try:
            with factory.begin() as session:
                reserve(
                    session,
                    org=org,
                    actor=f"act_{org}",
                    budget_id=bud,
                    amount="60",
                    currency="SAR",
                    idempotency_key=key,
                    action_id=None,
                    operation="budget_reserve",
                    request_digest=(key * 8)[:64],
                    now=NOW,
                )
            results.append(key)
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))

    threads = [threading.Thread(target=worker, args=(keys[i],)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(results) == 1 and len(errors) == 1, f"results={results} errors={errors}"
    assert "BUDGET_EXCEEDED" in errors[0], errors
    with factory.begin() as session:
        budget = session.scalar(
            select(InvestigationBudget).where(
                InvestigationBudget.organization_id == org, InvestigationBudget.id == bud
            )
        )
        assert str(budget.reserved_amount) == "60"
        rows = session.scalars(
            select(BudgetReservation).where(
                BudgetReservation.organization_id == org, BudgetReservation.budget_id == bud
            )
        ).all()
        assert len(rows) == 1
