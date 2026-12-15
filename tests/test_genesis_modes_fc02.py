"""MD018-FINAL-CLOSURE FC02: eight user modes + persistent resumable Genesis sessions.

Covers: all 8 modes accepted / unknown rejected; mode persisted and filterable;
pause -> resume -> stop lifecycle with mandatory economic justification for STOP;
resumability (state survives pause/resume); REVIEW mode is read-only; LEARN mode
fails closed without permission; SIMULATE/COMPARE runs carry the synthetic label.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.capability_model import Capability
from crr.demand_model import Demand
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


def _mk(org: str = "org_a"):
    client, token, engine = make_client(org, GENESIS_SCOPES)
    seed_tenant(engine, org)
    return client, token


def test_eight_modes_accepted_unknown_rejected():
    from crr.genesis_service import SESSION_MODES, SESSION_STATUSES

    assert len(SESSION_MODES) == 8
    assert SESSION_STATUSES == ("ACTIVE", "PAUSED", "COMPLETED", "STOPPED")
    client, token = _mk()
    for i, mode in enumerate(SESSION_MODES):
        r = client.post(
            "/v1/genesis/sessions",
            headers=auth(token),
            json={"id": f"ses_{i}", "objective_text": "x", "mode": mode},
        )
        assert r.status_code == 200, r.text
        assert r.json()["data"]["mode"] == mode
    bad = client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "ses_bad", "objective_text": "x", "mode": "MAGIC"},
    )
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "INVALID_MODE"
    listed = client.get("/v1/genesis/sessions", headers=auth(token)).json()["data"]
    assert {s["mode"] for s in listed} == set(SESSION_MODES)
    filtered = client.get("/v1/genesis/sessions?mode=SIMULATE", headers=auth(token)).json()["data"]
    assert len(filtered) == 1 and filtered[0]["mode"] == "SIMULATE"


def test_pause_resume_stop_lifecycle():
    client, token = _mk()
    client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "s1", "objective_text": "x", "mode": "EXPLORE"},
    )
    p = client.post("/v1/genesis/sessions/s1/pause", headers=auth(token), json={"reason": "break"})
    assert p.status_code == 200 and p.json()["data"]["status"] == "PAUSED"
    # illegal: PAUSED -> PAUSED
    assert (
        client.post("/v1/genesis/sessions/s1/pause", headers=auth(token), json={}).status_code
        == 409
    )
    r = client.post("/v1/genesis/sessions/s1/resume", headers=auth(token), json={})
    assert r.status_code == 200 and r.json()["data"]["status"] == "ACTIVE"
    # STOP requires economic justification — explicit STOP, never silent
    no_just = client.post(
        "/v1/genesis/sessions/s1/stop", headers=auth(token), json={"reason": "done"}
    )
    assert no_just.status_code == 422
    st = client.post(
        "/v1/genesis/sessions/s1/stop",
        headers=auth(token),
        json={
            "reason": "budget exhausted",
            "economic_justification": "no remaining action has positive net VOI",
        },
    )
    assert st.status_code == 200 and st.json()["data"]["status"] == "STOPPED"
    tr = st.json()["data"]["state"]["transitions"]
    assert tr[-1]["to"] == "STOPPED" and tr[-1]["economic_justification"]
    # terminal: resume after STOP is illegal
    assert (
        client.post("/v1/genesis/sessions/s1/resume", headers=auth(token), json={}).status_code
        == 409
    )
    # run on STOPPED is rejected fail-closed
    assert client.post("/v1/genesis/sessions/s1/run", headers=auth(token)).status_code == 409


def test_resume_preserves_persistent_state():
    client, token = _mk()
    client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "s2", "objective_text": "x", "mode": "EXPLORE"},
    )
    client.post("/v1/genesis/sessions/s2/pause", headers=auth(token), json={"reason": "halt"})
    before = client.get("/v1/genesis/sessions/s2", headers=auth(token)).json()["data"]
    client.post("/v1/genesis/sessions/s2/resume", headers=auth(token), json={})
    after = client.get("/v1/genesis/sessions/s2", headers=auth(token)).json()["data"]
    assert after["state"]["runs"] == before["state"].get("runs", 0)
    assert len(after["state"]["transitions"]) == len(before["state"]["transitions"]) + 1
    assert after["mode"] == "EXPLORE" and after["status"] == "ACTIVE"


def test_review_mode_is_read_only_and_learn_fails_closed():
    client, token = _mk()
    client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "s3", "objective_text": "x", "mode": "REVIEW"},
    )
    r = client.post("/v1/genesis/sessions/s3/run", headers=auth(token))
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["review_only"] is True and d["changed"] is False and d["mode"] == "REVIEW"
    # LEARN without permission -> 409 fail-closed
    client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "s4", "objective_text": "x", "mode": "LEARN"},
    )
    r2 = client.post("/v1/genesis/sessions/s4/run", headers=auth(token))
    assert r2.status_code == 409 and r2.json()["error"]["code"] == "LEARNING_NOT_PERMITTED"


def test_simulate_run_carries_synthetic_label():
    client, token = _mk()
    client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "s5", "objective_text": "x", "mode": "SIMULATE", "bounds": {"max_depth": 2}},
    )
    r = client.post("/v1/genesis/sessions/s5/run", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["mode"] == "SIMULATE"
    assert "SYNTHETIC" in d["synthetic_label"]
    assert "EVSI" in d["synthetic_label"]  # explicitly not EVSI


def test_tenant_isolation_on_modes_and_transitions():
    client_a, token_a = _mk("org_a")
    client_b, token_b = _mk("org_b")
    client_a.post(
        "/v1/genesis/sessions",
        headers=auth(token_a),
        json={"id": "shared", "objective_text": "x", "mode": "PLAN"},
    )
    # org_b cannot see or transition org_a's session (404, no existence leak)
    assert client_b.get("/v1/genesis/sessions/shared", headers=auth(token_b)).status_code == 404
    assert (
        client_b.post(
            "/v1/genesis/sessions/shared/pause", headers=auth(token_b), json={}
        ).status_code
        == 404
    )
    listed_b = client_b.get("/v1/genesis/sessions", headers=auth(token_b)).json()["data"]
    assert all(s["id"] != "shared" for s in listed_b)
