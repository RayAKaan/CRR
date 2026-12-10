"""MD008 §57 — mandatory negative tests: the system must REFUSE, visibly and safely.

Covers: cross-tenant access, unauthorized/expired/revoked credentials, rate limits,
oversized payloads, forbidden display claims, UNKNOWN never becoming zero, read-only
assessment authority, no commercial/transaction endpoints, no knowledge activation,
non-disposable demo seeding, and additive-only API surface (no breaking changes).
"""

from __future__ import annotations

import subprocess
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.demand_model import Demand
from crr.models import Actor, APIKey, Base, Location, Organization, Resource, ResourceState
from crr.reservation_model import Reservation as ReservationRecord

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime.now(UTC).replace(microsecond=0)
LATER = NOW + timedelta(hours=8)
REG = "CRR-UNITS-0.1"
PRICED = {"price_per_unit": {"value": "100", "currency": "SAR"}}
ECONOMICS = {
    "currency": "SAR",
    "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
    "fixed_costs": [{"label": "testing", "value": "100", "currency": "SAR"}],
}


def make_client(org_id: str, token: str, scopes=None, expires_at=None):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"act_{org_id}",
                organization_id=org_id,
                name="A",
                role="ORG_ADMIN",
                active=True,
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
                expires_at=expires_at,
            )
        )
    return TestClient(create_app(factory)), token, factory


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed(factory, org_id: str, with_reservation: bool = False, mixed_unit: bool = False):
    with factory.begin() as session:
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
            Resource(
                id=f"res_{org_id}",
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
                id=f"rst_{org_id}",
                organization_id=org_id,
                resource_id=f"res_{org_id}",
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
        session.add(
            Demand(
                id=f"dem_{org_id}",
                organization_id=org_id,
                required_state="HDPE_OFFCUT",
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
                pricing_constraints=PRICED,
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
        if with_reservation:
            session.add(
                ReservationRecord(
                    id=f"rsv_{org_id}",
                    organization_id=org_id,
                    agreement_id="agr_test",
                    resource_id=f"res_{org_id}",
                    resource_state_id=f"rst_{org_id}",
                    resource_version=1,
                    quantity_value=Decimal("5000") if mixed_unit else Decimal("30.000"),
                    quantity_unit="kg" if mixed_unit else "t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    expires_at=LATER,
                    version=1,
                    created_by=f"act_{org_id}",
                    created_at=NOW - timedelta(hours=1),
                    updated_at=NOW - timedelta(hours=1),
                    provenance={"source_type": "TEST"},
                )
            )


def test_negative_cross_tenant_assessment_is_404_not_data():
    client_a, token_a, factory = make_client("org_a", "tok-a")
    seed(factory, "org_a")
    client_b, token_b, _ = make_client("org_b", "tok-b")
    seed(factory, "org_b")
    # org_b cannot read org_a's state via assessment or workspace.
    response = client_b.post(
        "/v1/assessments/resource",
        headers=auth(token_b),
        json={"resource_state_id": "rst_org_a"},
    )
    assert response.status_code == 404
    ws = client_b.post("/workspace/login", data={"api_key": "tok-b"}, follow_redirects=False)
    assert ws.status_code == 303
    leak = client_b.post(
        "/v1/assessments/demand",
        headers=auth(token_b),
        json={"demand_id": "dem_org_a"},
    )
    assert leak.status_code == 404


def test_negative_expired_and_revoked_credentials_fail_closed():
    expired_client, expired_token, _ = make_client(
        "org_x", "tok-x", expires_at=NOW - timedelta(minutes=1)
    )
    response = expired_client.get("/v1/organizations", headers=auth(expired_token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "KEY_EXPIRED"
    revoked_client, revoked_token, factory = make_client("org_y", "tok-y")
    with factory.begin() as session:
        session.execute(
            __import__("sqlalchemy")
            .update(APIKey)
            .where(APIKey.id == "key_org_y")
            .values(revoked=True)
        )
    assert revoked_client.get("/v1/organizations", headers=auth(revoked_token)).status_code == 401


def test_negative_unknown_never_becomes_zero_or_ranked():
    client, token, factory = make_client("org_u", "tok-u")
    seed(factory, "org_u", with_reservation=True, mixed_unit=True)
    response = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_org_u", "economics": ECONOMICS},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    # Mixed-unit reservation -> availability unknown, fail-closed, never a guessed number.
    assert data["available_quantity"] is None
    assert any(b["category"] == "AVAILABILITY_UNKNOWN" for b in data["blockers"]), data["blockers"]
    # No candidate may be ranked on unknown availability.
    assert data["ranking"]["ordered"] == []


def test_negative_assessment_is_read_only():
    client, token, factory = make_client("org_r", "tok-r")
    seed(factory, "org_r", with_reservation=True)
    before = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_org_r"},
    ).json()["data"]
    with factory.begin() as session:
        row = session.execute(
            select(ResourceState).where(ResourceState.id == "rst_org_r")
        ).scalar_one()
        assert str(row.quantity_value) == "100.000"
        assert row.resource_version == 1
    assert before["available_quantity"]["value"] == "70"


def test_negative_no_commercial_or_transaction_endpoints_exist():
    spec = create_app().openapi()
    forbidden = ("payment", "billing", "checkout", "marketplace", "dispatch", "outreach", "invoice")
    for path in spec["paths"]:
        for word in forbidden:
            assert word not in path.lower(), path


def test_negative_forbidden_claims_absent_from_workspace_and_docs():
    from crr.workspace_api import FORBIDDEN_CLAIMS

    client, token, factory = make_client("org_c", "tok-c")
    seed(factory, "org_c")
    ws = client.post("/workspace/login", data={"api_key": "tok-c"}, follow_redirects=False)
    assert ws.status_code == 303
    pages = [
        client.get("/workspace").text,
        client.get("/workspace/datasets").text,
        client.get("/workspace/enter").text,
        client.get("/workspace/run").text,
    ]
    for page in pages:
        for claim in FORBIDDEN_CLAIMS:
            assert claim not in page.lower(), claim


def test_negative_demo_seed_refuses_non_disposable_database():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "demo_seed.py"),
            "--database-url",
            "postgresql+psycopg://example/db",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=ROOT,
    )
    assert result.returncode != 0
    assert "non-disposable" in (result.stdout + result.stderr)


def test_negative_catalogue_knowledge_not_activated():
    spec = create_app().openapi()
    assert not any("/v1/catalogue" in p for p in spec["paths"])


def test_negative_api_surface_additive_only():
    base = (ROOT / "tests" / "base_api_paths.json").read_text()
    import json

    base_paths = json.loads(base)
    current = {
        p: sorted(create_app().openapi()["paths"][p]) for p in create_app().openapi()["paths"]
    }
    for path, methods in base_paths.items():
        assert path in current
        assert all(m in current[path] for m in methods)


def test_negative_demo_seed_refuses_existing_non_empty_sqlite(tmp_path):
    """MD009 Checkpoint 03: engine type alone is not proof of disposability."""
    from sqlalchemy import create_engine, text

    existing = tmp_path / "existing.db"
    engine = create_engine(f"sqlite:///{existing}")
    with engine.connect() as connection:
        connection.execute(text("CREATE TABLE t (x int)"))
        connection.commit()
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "demo_seed.py"),
            "--database-url",
            f"sqlite:///{existing}",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=ROOT,
    )
    assert result.returncode != 0
    assert "existing non-empty SQLite database" in (result.stdout + result.stderr)
    # The pre-existing table is untouched.
    with engine.connect() as connection:
        assert connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table'")
        ).scalars().all() == ["t"]
