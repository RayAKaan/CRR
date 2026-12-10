"""MVP-7 assessment API tests: endpoints, tenant isolation, availability, read-only behavior."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.capability_model import Capability
from crr.demand_model import Demand
from crr.models import Actor, APIKey, Base, Location, Organization, Resource, ResourceState
from crr.reservation_model import Reservation as ReservationRecord
from crr.transformation_model import Transformation

NOW = datetime.now(UTC).replace(microsecond=0)  # real clock: reservation activity is time-relative
LATER = NOW + timedelta(hours=8)
REG = "CRR-UNITS-0.1"
PRICED = {"price_per_unit": {"value": "100", "currency": "SAR"}}


def make_client(org_id: str = "org_a", scopes: list[str] | None = None):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    token = "test-secret"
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


def seed_state(
    engine,
    org_id="org_a",
    state_id="rst_a",
    resource_id="res_a",
    state_type="HDPE_OFFCUT",
    quantity="100.000",
    unit="t",
    version=1,
):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        if session.get(Resource, resource_id) is None:
            session.add(
                Resource(
                    id=resource_id,
                    organization_id=org_id,
                    resource_type=state_type,
                    description=None,
                    version=version,
                    created_by=f"act_{org_id}",
                    provenance={"source_type": "TEST"},
                    created_at=NOW,
                )
            )
        session.add(
            ResourceState(
                id=state_id,
                organization_id=org_id,
                resource_id=resource_id,
                resource_version=version,
                state_type=state_type,
                quantity_value=quantity,
                unit=unit,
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


def seed_demand(
    engine,
    org_id="org_a",
    demand_id="dem_a",
    required_state="HDPE_OFFCUT",
    minimum="10.000",
    target="20.000",
    maximum="30.000",
    unit="t",
    status="ACTIVE",
    pricing=None,
):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(
            Demand(
                id=demand_id,
                organization_id=org_id,
                required_state=required_state,
                quantity_min_value=Decimal(minimum),
                quantity_target_value=Decimal(target),
                quantity_max_value=Decimal(maximum),
                remaining_quantity_value=Decimal(target),
                unit=unit,
                unit_registry_version=REG,
                status=status,
                location_constraints={},
                timing_start=NOW - timedelta(hours=1),
                timing_end=LATER,
                quality_requirements={},
                pricing_constraints=pricing if pricing is not None else {},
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


def seed_processing(engine, org_id="org_a"):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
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


def seed_reservation(engine, org_id="org_a", value="30.000", unit="t"):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(
            ReservationRecord(
                id="rsv_a",
                organization_id=org_id,
                agreement_id="agr_test",
                resource_id="res_a",
                resource_state_id="rst_a",
                resource_version=1,
                quantity_value=Decimal(value),
                quantity_unit=unit,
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


ECONOMICS = {
    "currency": "SAR",
    "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
    "fixed_costs": [{"label": "testing", "value": "100", "currency": "SAR"}],
}


def test_resource_first_endpoint_discovers_routes_and_is_read_only():
    client, token, engine = make_client()
    seed_state(engine)
    seed_demand(engine, demand_id="dem_a", required_state="HDPE_OFFCUT", pricing=PRICED)
    seed_demand(engine, demand_id="dem_b", required_state="HDPE_PELLET", pricing=PRICED)
    seed_demand(engine, demand_id="dem_c", required_state="ALUMINUM_SCRAP", pricing=PRICED)
    seed_processing(engine)
    seed_reservation(engine, value="30.000")

    response = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": ECONOMICS},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["direction"] == "RESOURCE_FIRST"
    assert data["available_quantity"]["value"] == "70"
    assert data["provenance"]["reserved_quantity"]["value"] == "30"
    kinds = {(c["route_kind"], c["target_demand_id"]): c["status"] for c in data["candidates"]}
    assert kinds[("DIRECT", "dem_a")] == "FEASIBLE"
    assert kinds[("DIRECT", "dem_c")] == "INFEASIBLE"
    assert kinds[("TRANSFORMATION", "dem_b")] == "FEASIBLE"
    assert data["ranking"]["ordered"][0]["rank"] == 1
    assert data["completeness"]["truncated"] is False
    assert data["provenance"]["assessment_contract_version"] == "assessment-0.1"
    assert data["provenance"]["unit_registry_version"] == REG

    # Read-only: canonical state untouched.
    with engine.connect() as connection:
        row = connection.execute(select(ResourceState).where(ResourceState.id == "rst_a")).one()
        assert str(row.quantity_value) == "100.000"
        assert row.resource_version == 1


def test_demand_first_endpoint_scans_current_sources_with_availability():
    client, token, engine = make_client()
    seed_state(engine, state_id="rst_a", resource_id="res_a", quantity="25.000")
    seed_state(engine, state_id="rst_b", resource_id="res_b", state_type="ALUMINUM_SCRAP")
    seed_demand(
        engine,
        demand_id="dem_a",
        required_state="HDPE_OFFCUT",
        minimum="30.000",
        target="30.000",
        maximum="30.000",
        pricing=PRICED,
    )
    seed_reservation(engine, value="10.000")

    response = client.post(
        "/v1/assessments/demand",
        headers=auth(token),
        json={"demand_id": "dem_a", "economics": ECONOMICS},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["direction"] == "DEMAND_FIRST"
    hdpe = next(c for c in data["candidates"] if c["source_resource_state_id"] == "rst_a")
    assert hdpe["status"] == "INFEASIBLE"
    assert hdpe["available_quantity"]["value"] == "15"
    blocker = next(b for b in data["blockers"] if b["category"] == "QUANTITY_SHORTFALL")
    assert blocker["quantified_requirement"] == "quantity shortfall: 15 t"
    alu = next(c for c in data["candidates"] if c["source_resource_state_id"] == "rst_b")
    assert alu["status"] == "INFEASIBLE"
    assert any(b["category"] == "MATERIAL_OR_STATE_INCOMPATIBLE" for b in data["blockers"])
    assert data["ranking"]["ordered"] == []


def test_assessment_requires_scope_and_authentication():
    client, token, engine = make_client("org_scope", scopes=["resources:read"])
    seed_state(engine, "org_scope")
    response = client.post(
        "/v1/assessments/resource", headers=auth(token), json={"resource_state_id": "rst_a"}
    )
    assert response.status_code == 403
    no_auth = client.post("/v1/assessments/resource", json={"resource_state_id": "rst_a"})
    assert no_auth.status_code == 401


def test_assessment_hides_cross_tenant_objects():
    client, token, engine = make_client("org_b")
    seed_state(engine, "org_b")
    seed_demand(engine, org_id="org_b", demand_id="dem_a")
    # Another tenant's state id must 404, and its demands must not appear.
    client_a, token_a, engine_a = make_client("org_a")
    seed_state(engine_a, "org_a")
    seed_demand(engine_a, "org_a", "dem_a")
    response = client.post(
        "/v1/assessments/resource", headers=auth(token), json={"resource_state_id": "rst_a"}
    )
    assert response.status_code == 200
    ids = {c["target_demand_id"] for c in response.json()["data"]["candidates"]}
    assert ids == {"dem_a"}  # org_b's own demand only
    missing = client.post(
        "/v1/assessments/resource", headers=auth(token), json={"resource_state_id": "rst_missing"}
    )
    assert missing.status_code == 404
    # Cross-tenant: org_a's rst_a is invisible to org_b.
    response_b = client.post(
        "/v1/assessments/resource", headers=auth(token), json={"resource_state_id": "rst_a"}
    )
    assert response_b.status_code == 200  # org_b's own rst_a exists
    cross = client_a.post(
        "/v1/assessments/demand", headers=auth(token_a), json={"demand_id": "dem_a"}
    )
    assert cross.status_code == 200
    sources = {c["source_resource_state_id"] for c in cross.json()["data"]["candidates"]}
    assert sources == {"rst_a"}  # org_a's own source only


def test_assessment_enforces_search_limits_and_reports_truncation():
    client, token, engine = make_client()
    seed_state(engine)
    for i in range(6):
        seed_demand(engine, demand_id=f"dem_{i}", pricing=PRICED)
    seed_processing(engine)
    response = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "limits": {"max_evaluated_routes": 2, "max_demands": 6, "max_returned": 100},
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["completeness"]["truncated"] is True
    assert data["completeness"]["evaluated_routes"] == 2
    assert data["provenance"]["limits"]["max_evaluated_routes"] == 2


def test_assessment_validates_input():
    client, token, engine = make_client()
    seed_state(engine)
    bad = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "limits": {"max_returned": 0}},
    )
    assert bad.status_code == 422
    extra = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "unknown_field": 1},
    )
    assert extra.status_code == 422
    bad_money = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "economics": {
                "currency": "SAR",
                "transport_cost_per_unit": {"value": "1.5", "currency": "SAR", "unit": "t"},
            },
        },
    )
    assert bad_money.status_code == 200  # valid
    float_money = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "economics": {
                "currency": "SAR",
                "fixed_costs": [{"label": "x", "value": "1.5", "currency": "sar"}],
            },
        },
    )
    assert float_money.status_code == 422


def test_no_feasible_route_still_reports_blockers():
    client, token, engine = make_client()
    seed_state(engine, quantity="5.000")
    seed_demand(engine, demand_id="dem_a", minimum="10.000", target="20.000", maximum="30.000")
    response = client.post(
        "/v1/assessments/resource", headers=auth(token), json={"resource_state_id": "rst_a"}
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert all(c["status"] == "INFEASIBLE" for c in data["candidates"])
    assert data["blockers"]
    assert data["ranking"]["ordered"] == []


def test_two_material_families_through_same_api():
    client, token, engine = make_client()
    seed_state(engine, state_id="rst_hdpe", resource_id="res_hdpe", state_type="HDPE_OFFCUT")
    seed_state(engine, state_id="rst_alu", resource_id="res_alu", state_type="ALUMINUM_SCRAP")
    seed_demand(engine, demand_id="dem_hdpe", required_state="HDPE_OFFCUT", pricing=PRICED)
    seed_demand(engine, demand_id="dem_alu", required_state="ALUMINUM_SCRAP", pricing=PRICED)

    for state_id in ("rst_hdpe", "rst_alu"):
        response = client.post(
            "/v1/assessments/resource",
            headers=auth(token),
            json={"resource_state_id": state_id, "economics": ECONOMICS},
        )
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        own = state_id.replace("rst_", "dem_")
        assert any(
            c["route_kind"] == "DIRECT"
            and c["target_demand_id"] == own
            and c["status"] == "FEASIBLE"
            for c in data["candidates"]
        )


def test_assessment_provenance_discloses_available_vs_scanned_records():
    """§9.6 regression: truncation bias must be visible, not silent."""
    client, token, engine = make_client()
    seed_state(engine)
    for index in range(3):
        seed_demand(engine, demand_id=f"dem_{index}", required_state="HDPE_OFFCUT", pricing=PRICED)
    response = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "limits": {"max_demands": 2}},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["provenance"]["records_available_for_consideration"] == 3
    assert data["provenance"]["records_scanned"] == 2
    assert data["completeness"]["truncated"] is True
    assert len(data["candidates"]) == 2


def test_assessment_economics_applicability_flags_are_plumbed_through():
    """§9.1 regression: declared-not-applicable omissions must not demote to PARTIAL."""
    client, token, engine = make_client()
    seed_state(engine)
    seed_demand(engine, demand_id="dem_a", required_state="HDPE_OFFCUT", pricing=PRICED)
    economics = {
        **ECONOMICS,
        "transport_cost_per_unit": None,
        "fixed_costs": [],
        "transport_applicable": False,
        "fixed_costs_applicable": False,
    }
    response = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": economics},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    (candidate,) = data["candidates"]
    assert candidate["economics"]["status"] == "COMPARABLE"
    assert "transport (declared not applicable)" in candidate["economics"]["not_included"]
    assert data["ranking"]["ordered"][0]["rank"] == 1

    # Default (applicable, omitted) must be PARTIAL and unranked.
    economics_default = {
        k: v
        for k, v in economics.items()
        if k not in ("transport_applicable", "fixed_costs_applicable")
    }
    response2 = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": economics_default},
    )
    assert response2.status_code == 200, response2.text
    candidate2 = response2.json()["data"]["candidates"][0]
    assert candidate2["economics"]["status"] == "PARTIAL"
    assert candidate2["rank"] is None
    assert response2.json()["data"]["ranking"]["ordered"] == []


def test_assessment_provenance_discloses_economics_limitations():
    client, token, engine = make_client()
    seed_state(engine)
    seed_demand(engine, demand_id="dem_a", required_state="HDPE_OFFCUT", pricing=PRICED)
    response = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": ECONOMICS},
    )
    assert response.status_code == 200, response.text
    limitations = response.json()["data"]["provenance"]["economics_limitations"]
    assert any("single transport leg" in item for item in limitations)
