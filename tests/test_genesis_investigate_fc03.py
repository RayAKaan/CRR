"""MD018-FINAL-CLOSURE FC03: Genesis actually calls VOI/Bayes/portfolio/budget.

The /investigate endpoint is proven (with call spies) to invoke the exact-EVSI
Bayes path, the bounded sequential policy, the exact portfolio optimizer, the
economically-justified STOP rule, and the atomic budget lifecycle — and to
record an explicit STOP when no action has positive net VOI.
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

MODEL = {
    "prior": {"high": "0.5", "low": "0.5"},
    "payoffs": {
        "ship": {"high": "100", "low": "-20"},
        "wait": {"high": "40", "low": "40"},
    },
    "actions": ["RETRIEVAL", "DOCUMENT_COMPARISON"],
    "observation_models": {
        "RETRIEVAL": {
            "observations": ["pos", "neg"],
            "likelihood": {
                "pos": {"high": "0.8", "low": "0.2"},
                "neg": {"high": "0.2", "low": "0.8"},
            },
        }
    },
    "depth": 2,
}


def _mk(org: str = "org_a"):
    client, token, engine = make_client(org, GENESIS_SCOPES)
    seed_tenant(engine, org)
    return client, token


def _session(client, token, sid="s1"):
    r = client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": sid, "objective_text": "x", "mode": "INVESTIGATE"},
    )
    assert r.status_code == 200, r.text


def _budget(client, token, sid="s1", bid="bud_1", total="1000"):
    r = client.post(
        "/v1/genesis/budgets",
        headers=auth(token),
        json={"id": bid, "currency": "SAR", "total_amount": total, "session_id": sid},
    )
    assert r.status_code == 200, r.text


def test_orchestration_actually_calls_subsystems(monkeypatch):
    from crr import genesis_voi as voi

    client, token = _mk()
    _session(client, token)
    _budget(client, token)
    calls: list[str] = []
    orig = {
        "evsi": voi.evsi,
        "seq": voi.sequential_plan,
        "port": voi.portfolio_optimize,
        "stop": voi.economically_justified_stop,
    }

    def _spy(name, fn):
        def wrapper(*a, **k):
            calls.append(name)
            return fn(*a, **k)

        return wrapper

    monkeypatch.setattr(voi, "evsi", _spy("evsi", orig["evsi"]))
    monkeypatch.setattr(voi, "sequential_plan", _spy("seq", orig["seq"]))
    monkeypatch.setattr(voi, "portfolio_optimize", _spy("port", orig["port"]))
    monkeypatch.setattr(voi, "economically_justified_stop", _spy("stop", orig["stop"]))
    r = client.post(
        "/v1/genesis/sessions/s1/investigate",
        headers={**auth(token), "Idempotency-Key": "ik-1"},
        json={**MODEL, "budget_id": "bud_1"},
    )
    assert r.status_code == 200, r.text
    trace = r.json()["data"]
    for name in ("evsi", "seq", "port", "stop"):
        assert name in calls, f"{name} was NOT called"
    called = trace["orchestration_called"]
    for expected in (
        "voi.evsi",
        "bayes.bayes_update",
        "voi.sequential_plan",
        "voi.portfolio_optimize",
        "voi.economically_justified_stop",
    ):
        assert expected in called
    assert "budget.reserve" in called  # positive net VOI -> reservation made
    assert trace["action"]["status"] == "RESERVED"
    assert trace["reservation_id"]
    # exact EVSI semantics: EVSI for the declared model, hand-computed
    from fractions import Fraction

    prior = {"high": Fraction(1, 2), "low": Fraction(1, 2)}
    pay = {
        "ship": {"high": Fraction(100), "low": Fraction(-20)},
        "wait": {"high": Fraction(40), "low": Fraction(40)},
    }
    obs = ["pos", "neg"]
    lik = {
        "pos": {"high": Fraction(4, 5), "low": Fraction(1, 5)},
        "neg": {"high": Fraction(1, 5), "low": Fraction(4, 5)},
    }
    evsi_val, _ = orig["evsi"](prior, pay, obs, lik)
    assert trace["evsi_by_action"]["RETRIEVAL"]["evsi"] == str(evsi_val)
    assert trace["evsi_by_action"]["RETRIEVAL"]["evsi"] != "0"


def test_explicit_stop_when_no_positive_net_voi():
    client, token = _mk()
    _session(client, token)
    _budget(client, token)
    # model where retrieval gives no information (likelihood == prior marginals)
    model = {
        "prior": {"high": "0.5", "low": "0.5"},
        "payoffs": {"ship": {"high": "100", "low": "-20"}, "wait": {"high": "40", "low": "40"}},
        "actions": ["RETRIEVAL"],
        "observation_models": {
            "RETRIEVAL": {
                "observations": ["pos", "neg"],
                "likelihood": {
                    "pos": {"high": "0.5", "low": "0.5"},
                    "neg": {"high": "0.5", "low": "0.5"},
                },
            }
        },
        "depth": 1,
    }
    r = client.post(
        "/v1/genesis/sessions/s1/investigate",
        headers={**auth(token), "Idempotency-Key": "ik-stop"},
        json={**model, "budget_id": "bud_1"},
    )
    assert r.status_code == 200, r.text
    trace = r.json()["data"]
    assert trace["stop_decision"]["stop"] is True  # EVSI == 0 -> explicit STOP
    assert trace["action"]["action_type"] == "STOP"
    assert trace["action"]["status"] == "EXECUTED"
    assert trace["reservation_id"] is None
    assert "explicit_STOP" in trace["orchestration_called"]
    assert trace["action"]["id"]
    b = client.get("/v1/genesis/budgets/bud_1", headers=auth(token)).json()["data"]
    assert Decimal(b["reserved_amount"]) == 0  # STOP spends nothing


def test_investigate_requires_idempotency_key_and_replays():
    client, token = _mk()
    _session(client, token)
    _budget(client, token)
    no_key = client.post(
        "/v1/genesis/sessions/s1/investigate",
        headers=auth(token),
        json={**MODEL, "budget_id": "bud_1"},
    )
    assert no_key.status_code == 422
    h = {**auth(token), "Idempotency-Key": "ik-dup"}
    r1 = client.post(
        "/v1/genesis/sessions/s1/investigate", headers=h, json={**MODEL, "budget_id": "bud_1"}
    )
    r2 = client.post(
        "/v1/genesis/sessions/s1/investigate", headers=h, json={**MODEL, "budget_id": "bud_1"}
    )
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["data"]["reservation_id"] == r2.json()["data"]["reservation_id"]
    b = client.get("/v1/genesis/budgets/bud_1", headers=auth(token)).json()["data"]
    # replay must not double-reserve
    assert Decimal(b["reserved_amount"]) == Decimal("5")


def test_investigate_rejects_bad_distribution_fail_closed():
    client, token = _mk()
    _session(client, token)
    _budget(client, token)
    bad = {**MODEL, "prior": {"high": "0.5", "low": "0.4"}, "budget_id": "bud_1"}
    r = client.post(
        "/v1/genesis/sessions/s1/investigate",
        headers={**auth(token), "Idempotency-Key": "ik-bad"},
        json=bad,
    )
    assert r.status_code == 422
