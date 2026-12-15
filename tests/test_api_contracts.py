"""MD008-D contract tests: envelope/error/assessment schemas + additive-only API surface.

Schemas live in contracts/. The base path/method snapshot (tests/base_api_paths.json,
captured at main 2a782b1) proves the branch only ADDS endpoints — no breaking removals.
The example client is executed end-to-end against a live uvicorn server as an
independent stdlib-only consumer.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import jsonschema
import uvicorn
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization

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


def load_schema(name: str) -> dict:
    return json.loads((ROOT / "contracts" / name).read_text())


def make_client(org_id: str = "org_a", scopes: list[str] | None = None, token: str = "t"):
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
            )
        )
    return TestClient(create_app(factory)), token, factory


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed(factory, org_id: str = "org_a") -> None:
    from crr.demand_model import Demand
    from crr.models import Location, Resource, ResourceState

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


def test_success_envelope_matches_contract():
    client, token, _ = make_client()
    response = client.get("/v1/organizations", headers=auth(token))
    assert response.status_code == 200
    jsonschema.validate(response.json(), load_schema("envelope.schema.json"))


def test_error_envelope_matches_contract():
    client, token, _ = make_client()
    response = client.get("/v1/resources/does-not-exist", headers=auth(token))
    assert response.status_code == 404
    jsonschema.validate(response.json(), load_schema("error.schema.json"))
    unauthenticated = client.get("/v1/resources/x")
    assert unauthenticated.status_code == 401
    jsonschema.validate(unauthenticated.json(), load_schema("error.schema.json"))


def test_assessment_responses_match_contract_schema():
    client, token, factory = make_client()
    seed(factory)
    resource_first = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_org_a", "economics": ECONOMICS},
    )
    assert resource_first.status_code == 200, resource_first.text
    envelope = resource_first.json()
    jsonschema.validate(envelope, load_schema("envelope.schema.json"))
    jsonschema.validate(envelope["data"], load_schema("assessment_response.schema.json"))
    assert envelope["data"]["ranking"]["ordered"]

    demand_first = client.post(
        "/v1/assessments/demand",
        headers=auth(token),
        json={"demand_id": "dem_org_a", "economics": ECONOMICS},
    )
    assert demand_first.status_code == 200, demand_first.text
    jsonschema.validate(demand_first.json()["data"], load_schema("assessment_response.schema.json"))


def test_workspace_export_matches_assessment_contract():
    client, token, factory = make_client()
    seed(factory)
    ws = TestClient(create_app(factory))
    login = ws.post("/workspace/login", data={"api_key": token}, follow_redirects=False)
    assert login.status_code == 303
    run = ws.post(
        "/workspace/run",
        data={
            "mode": "resource_first",
            "resource_state_id": "rst_org_a",
            "demand_id": "dem_org_a",
            "currency": "SAR",
            "perspective": "BUYER",
            "transport": "5",
            "transport_unit": "t",
            "transport_applicable": "on",
            "fixed_label": "testing",
            "fixed_value": "100",
            "fixed_applicable": "on",
        },
        follow_redirects=False,
    )
    assert run.status_code == 303
    run_id = run.headers["location"].rsplit("/", 1)[-1]
    export = ws.get(f"/workspace/runs/{run_id}/export.json")
    assert export.status_code == 200
    payload = export.json()
    jsonschema.validate(payload["data"], load_schema("assessment_response.schema.json"))
    assert payload["meta"]["synthetic_demo"] is True


def test_api_surface_is_additive_relative_to_base_main():
    """No endpoint or method present at main 2a782b1 may disappear or change method."""
    base = json.loads((ROOT / "tests" / "base_api_paths.json").read_text())
    spec = create_app().openapi()
    current = {path: sorted(spec["paths"][path].keys()) for path in spec["paths"]}
    for path, methods in base.items():
        assert path in current, f"breaking removal: {path}"
        for method in methods:
            assert method in current[path], f"breaking method removal: {method} {path}"
    # The MVP-7/MVP-8 additions are present.
    for added in ("/v1/assessments/resource", "/v1/assessments/demand"):
        assert added in current


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_example_client_runs_end_to_end_against_live_server(tmp_path):
    """Independent stdlib-only consumer (examples/assessment_client.py) over real HTTP."""
    db_url = f"sqlite:///{tmp_path}/consumer.db"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    token = "example-consumer-secret"
    with factory.begin() as session:
        session.add(Organization(id="org_c", name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id="act_org_c",
                organization_id="org_c",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id="key_org_c",
                organization_id="org_c",
                actor_id="act_org_c",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    port = _free_port()
    server = uvicorn.Server(
        uvicorn.Config(create_app(factory), host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.2)
        env = dict(os.environ)
        env["CRR_BASE_URL"] = f"http://127.0.0.1:{port}"
        env["CRR_API_KEY"] = token
        result = subprocess.run(
            [sys.executable, str(ROOT / "examples" / "assessment_client.py")],
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
            cwd=ROOT,
        )
        assert result.returncode == 0, result.stderr + result.stdout
        assert "rank 1" in result.stdout
        assert "RESOURCE_FIRST" in result.stdout
        assert "assessment-0.1" in result.stdout
        assert "not network-wide" in result.stdout
    finally:
        server.should_exit = True
        thread.join(timeout=10)
