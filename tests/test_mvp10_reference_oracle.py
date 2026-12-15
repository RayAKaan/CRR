"""MVP-10 reference computational oracle (Checkpoint 13).

Small exhaustive scenarios whose expected outcomes are derived by hand here,
independently of the production implementation. The engine is never its own
oracle: every expected value below is computed from the scenario definition
and the documented contract semantics.

All scenarios use synthetic data only. No commercial or operational claim is
made by any test.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from test_assessment_api import (
    LATER,
    NOW,
    PRICED,
    REG,
    auth,
    make_client,
    seed_demand,
    seed_processing,
    seed_reservation,
    seed_state,
)

from crr.capability_model import Capability
from crr.demand_model import Demand
from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    HypotheticalOverrides,
    PerUnitCost,
    assess_resource_first,
    assess_resource_first_hypothetical,
)
from crr.domain.quantity import Quantity
from crr.knowledge import NOT_ADMITTED, SYNTHETIC_MATERIAL_FIXTURES, knowledge_revision
from crr.models import ResourceState
from crr.reservation_model import Reservation as ReservationRecord
from crr.transformation_model import Transformation
from crr.unit_registry import load_unit_registry

REGISTRY = load_unit_registry()


# ---------------------------------------------------------------- helpers


def _domain_state_row(engine, state_id="rst_a"):
    from crr.routing_api import _domain_state

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        row = session.scalar(select(ResourceState).where(ResourceState.id == state_id))
        return _domain_state(row)


def _domain_demand_row(engine, demand_id="dem_a"):
    from crr.routing_api import _domain_demand

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        row = session.scalar(select(Demand).where(Demand.id == demand_id))
        return _domain_demand(row)


def _reservations(engine, org_id="org_a"):
    from crr.reservation_api import _domain as _domain_reservation

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        rows = session.scalars(
            select(ReservationRecord).where(ReservationRecord.organization_id == org_id)
        ).all()
        return [_domain_reservation(r) for r in rows]


def _capabilities(engine, org_id="org_a"):
    from crr.routing_api import _domain_capability

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        rows = session.scalars(select(Capability).where(Capability.organization_id == org_id)).all()
        return [_domain_capability(r) for r in rows]


def _transformations(engine, org_id="org_a"):
    from crr.routing_api import _domain_transformation

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        rows = session.scalars(
            select(Transformation).where(Transformation.organization_id == org_id)
        ).all()
        return [_domain_transformation(r) for r in rows]


def _econ(currency="SAR", perspective=EconomicPerspectiveChoice.BUYER, transport="5"):
    return EconomicAssumptions(
        currency=currency,
        perspective=perspective,
        transport_cost_per_unit=(
            PerUnitCost(amount=Decimal(transport), currency=currency, unit="t")
            if transport is not None
            else None
        ),
        fixed_costs_applicable=False,  # no fixed costs in these oracle scenarios
    )


# ------------------------------------------------- oracle: direct economics


def test_oracle_direct_route_economics_hand_derived():
    """Hand-derived: 20 t target @ 100 SAR/t + 5 SAR/t transport = 2100 SAR total."""
    client, token, engine = make_client("org_oracle1")
    seed_state(engine, "org_oracle1", quantity="100.000")
    seed_demand(
        engine, "org_oracle1", minimum="10.000", target="20.000", maximum="30.000", pricing=PRICED
    )
    source = _domain_state_row(engine)
    demand = _domain_demand_row(engine)
    result = assess_resource_first(
        source=source,
        demands=[demand],
        capabilities=[],
        transformations=[],
        reservations=_reservations(engine, "org_oracle1"),
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status.value == "FEASIBLE"
    # 100 SAR/t * 20 t material + 5 SAR/t * 20 t transport = 2000 + 100 = 2100 SAR
    assert candidate.economics.status.value == "COMPARABLE"
    assert candidate.economics.total.amount == Decimal("2100")
    assert candidate.economics.per_output_unit == 2100 / 20
    assert result.ranking[0].total.amount == Decimal("2100")
    # knowledge_revision is added by the API layer, not the domain engine


def test_oracle_reservation_reduces_availability_exactly():
    """Hand-derived: head 100 t - reservation 30 t = 70 t available."""
    client, token, engine = make_client("org_oracle2")
    seed_state(engine, "org_oracle2", quantity="100.000")
    seed_demand(
        engine, "org_oracle2", minimum="10.000", target="20.000", maximum="30.000", pricing=PRICED
    )
    seed_reservation(engine, "org_oracle2", value="30.000")
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=_reservations(engine, "org_oracle2"),
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    assert result.available_quantity.value == Decimal("70")
    assert result.candidates[0].available_quantity.value == Decimal("70")


def test_oracle_quantity_shortfall_is_quantified_in_source_unit():
    """Hand-derived: demand min 80 t vs available 70 t -> shortfall 10 t."""
    client, token, engine = make_client("org_oracle3")
    seed_state(engine, "org_oracle3", quantity="100.000")
    seed_demand(
        engine, "org_oracle3", minimum="80.000", target="90.000", maximum="95.000", pricing=PRICED
    )
    seed_reservation(engine, "org_oracle3", value="30.000")
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=_reservations(engine, "org_oracle3"),
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status.value == "INFEASIBLE"
    blocker = next(b for b in result.blockers if b.category == "QUANTITY_SHORTFALL")
    assert blocker.quantified_requirement == "quantity shortfall: 10 t"
    assert blocker.remediation is not None and "quantity" in blocker.remediation.lower()


# ------------------------------------------- oracle: mandatory unknowns


def test_oracle_mandatory_unknown_quality_blocks_ranking():
    """A missing required quality key must never be treated as compatibility."""
    client, token, engine = make_client("org_oracle4")
    seed_state(engine, "org_oracle4", quantity="100.000")
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(
            Demand(
                id="dem_q",
                organization_id="org_oracle4",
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
                quality_requirements={"required_keys": ["melt_flow_index"]},
                pricing_constraints=PRICED,
                certifications=[],
                regulatory_constraints={},
                substitutions=[],
                recurrence={},
                version=1,
                created_by="act_org_oracle4",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine, "dem_q")],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status.value == "FEASIBLE"
    assert candidate.mandatory_unknowns and "melt_flow_index" in candidate.mandatory_unknowns[0]
    assert result.ranking == ()  # mandatory unknown blocks ranking


# ------------------------------- oracle: transformation yield economics


def test_oracle_yield_change_flips_preferred_route():
    """Hand-derived: yield 0.8 vs 0.5 changes the transformation route's economics
    and therefore which route ranks first."""
    # Supplier perspective (net recovery per output unit, higher ranks first).
    # Contract semantics: net = material - (processing + transport + fixed).
    # yield 0.8: transformation net = 3200 - (1000 + 100) = 2100 SAR (131.25/t);
    #           direct net = 2000 - 100 = 1900 SAR (95/t) -> transformation first.
    # yield 0.5: transformation net = 3200 - (1600 + 160) = 1440 SAR (90/t)
    #           -> direct (95/t) wins. The yield change flips the preferred route.
    for org, yld, expect_first in (
        ("org_y80", "0.80", "TRANSFORMATION"),
        ("org_y50", "0.50", "DIRECT"),
    ):
        client, token, engine = make_client(org)
        seed_state(engine, org, quantity="100.000")
        # direct demand: 20 t HDPE_OFFCUT @ 100 SAR/t
        seed_demand(
            engine, org, demand_id="dem_direct", required_state="HDPE_OFFCUT", pricing=PRICED
        )
        # pellet demand: 16 t HDPE_PELLET @ 200 SAR/t via transformation
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        with factory.begin() as session:
            session.add(
                Demand(
                    id="dem_pellet",
                    organization_id=org,
                    required_state="HDPE_PELLET",
                    quantity_min_value=Decimal("16.000"),
                    quantity_target_value=Decimal("16.000"),
                    quantity_max_value=Decimal("16.000"),
                    remaining_quantity_value=Decimal("16.000"),
                    unit="t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=NOW - timedelta(hours=1),
                    timing_end=LATER,
                    quality_requirements={},
                    pricing_constraints={"price_per_unit": {"value": "200", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by=f"act_{org}",
                    provenance={"source_type": "TEST"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
        seed_processing(engine, org)
        # adjust the transformation yield per scenario
        with factory.begin() as session:
            tr = session.scalar(select(Transformation).where(Transformation.id == "tr_a"))
            tr.yield_target_value = Decimal(yld)
            tr.yield_min_value = Decimal(yld)
            tr.yield_max_value = Decimal("0.95")
        demands = [
            _domain_demand_row(engine, "dem_direct"),
            _domain_demand_row(engine, "dem_pellet"),
        ]
        result = assess_resource_first(
            source=_domain_state_row(engine),
            demands=demands,
            capabilities=_capabilities(engine, org),
            transformations=_transformations(engine, org),
            reservations=[],
            unit_registry=REGISTRY,
            limits=AssessmentLimits(),
            economics=_econ(perspective=EconomicPerspectiveChoice.SUPPLIER),
            now=NOW,
        )
        assert result.ranking, org
        first = next(
            c for c in result.candidates if c.candidate.id == result.ranking[0].candidate_id
        )
        assert first.route_kind == expect_first, (org, yld, first.route_kind)
        if expect_first == "TRANSFORMATION":
            assert first.economics.total.amount == Decimal("2100")
            assert first.economics.per_output_unit == 2100 / 16
        else:
            tr_cand = next(c for c in result.candidates if c.route_kind == "TRANSFORMATION")
            assert tr_cand.economics.total.amount == Decimal("1440")
            direct = next(c for c in result.candidates if c.route_kind == "DIRECT")
            assert direct.economics.total.amount == Decimal("1900")


# ------------------------------------- oracle: PARTIAL never ranked


def test_oracle_partial_economics_excluded_from_ranking():
    """Omitting an applicable transport cost yields PARTIAL and no rank."""
    client, token, engine = make_client("org_oracle5")
    seed_state(engine, "org_oracle5", quantity="100.000")
    seed_demand(engine, "org_oracle5", pricing=PRICED)
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(transport=None),  # applicable but not supplied
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.economics.status.value == "PARTIAL"
    assert any("transport" in item for item in candidate.economics.not_included)
    assert result.ranking == ()
    assert candidate.candidate.id in result.excluded_candidate_ids


# ------------------------------------------- oracle: units and bounds


def test_oracle_unit_conversion_shortfall_in_source_unit():
    """Hand-derived: source 500 kg, demand min 1 t -> shortfall 500 kg."""
    client, token, engine = make_client("org_oracle6")
    seed_state(engine, "org_oracle6", quantity="500.000", unit="kg")
    seed_demand(
        engine, "org_oracle6", minimum="1.000", target="2.000", maximum="3.000", pricing=PRICED
    )
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(transport=None),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status.value == "INFEASIBLE"
    blocker = next(b for b in result.blockers if b.category == "QUANTITY_SHORTFALL")
    assert blocker.quantified_requirement == "quantity shortfall: 500 kg"


def test_oracle_bounded_scan_discloses_available_vs_scanned():
    """60 ACTIVE demands, max_demands=50 -> scanned 50, truncated, available 60."""
    client, token, engine = make_client("org_oracle7")
    seed_state(engine, "org_oracle7", quantity="10000.000")
    for i in range(60):
        seed_demand(
            engine,
            "org_oracle7",
            demand_id=f"dem_{i:03d}",
            minimum="1.000",
            target="2.000",
            maximum="3.000",
            pricing=PRICED,
        )
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine, f"dem_{i:03d}") for i in range(60)],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(max_demands=50),
        economics=None,
        now=NOW,
    )
    assert result.provenance["scanned_demands"] == 50
    # Domain-level truncation flags evaluation-budget truncation; the API layer
    # additionally discloses available != scanned in completeness.truncated.
    assert result.truncated is False
    assert len(result.candidates) == 50


def test_oracle_tenant_isolation_excludes_other_org_demands():
    client, token, engine = make_client("org_oracle8")
    seed_state(engine, "org_oracle8", quantity="100.000")
    seed_demand(engine, "org_oracle8", demand_id="dem_own", pricing=PRICED)
    seed_demand(engine, "org_other", demand_id="dem_other", pricing=PRICED)
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine, "dem_own"), _domain_demand_row(engine, "dem_other")],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    assert result.provenance["scanned_demands"] == 1
    assert all(c.candidate.target_demand_id == "dem_own" for c in result.candidates)


# ------------------------------- oracle: industry-agnostic core (OCC)


def test_oracle_core_is_industry_agnostic_occ_direct_match():
    """A synthetic OCC stream matches an OCC demand with no core changes."""
    client, token, engine = make_client("org_occ")
    seed_state(engine, "org_occ", state_type="OCC_BALE", quantity="50.000")
    seed_demand(engine, "org_occ", required_state="OCC_BALE", pricing=PRICED)
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status.value == "FEASIBLE"
    assert result.ranking[0].rank == 1
    fixture = SYNTHETIC_MATERIAL_FIXTURES["synthetic_occ_bales"]
    assert fixture["admission"] == NOT_ADMITTED
    assert fixture["state_types"] == ["OCC_BALE"]


# ------------------------------- oracle: hypothetical scenario isolation


def test_oracle_scenario_makes_blocker_resolvable_without_mutation():
    """Hand-derived: 70 t available vs 80 t min is blocked; +20 t hypothetical
    makes it feasible (90 >= 80). Canonical state must remain 70 t afterwards."""
    client, token, engine = make_client("org_scen")
    seed_state(engine, "org_scen", quantity="100.000")
    seed_demand(
        engine, "org_scen", minimum="80.000", target="85.000", maximum="90.000", pricing=PRICED
    )
    seed_reservation(engine, "org_scen", value="30.000")
    base = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=_reservations(engine, "org_scen"),
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    assert base.candidates[0].candidate.status.value == "INFEASIBLE"
    scenario = assess_resource_first_hypothetical(
        source=_domain_state_row(engine),
        overrides=HypotheticalOverrides(
            additional_quantity=Quantity(
                value=Decimal("20.000"), unit="t", unit_registry_version=REG
            )
        ),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=_reservations(engine, "org_scen"),
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    # head 100 + 20 hypothetical = 120; minus reservation 30 = 90 available >= 80 min
    assert scenario.available_quantity.value == Decimal("90")
    assert scenario.candidates[0].candidate.status.value == "FEASIBLE"
    assert scenario.provenance["hypothetical"]["active"] is True
    assert scenario.provenance["hypothetical"]["mutates_canonical_state"] is False
    # canonical state untouched
    again = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine)],
        capabilities=[],
        transformations=[],
        reservations=_reservations(engine, "org_scen"),
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    assert again.available_quantity.value == Decimal("70")
    assert again.candidates[0].candidate.status.value == "INFEASIBLE"


def test_oracle_scenario_established_quality_unblocks_ranking_only_hypothetically():
    client, token, engine = make_client("org_scenq")
    seed_state(engine, "org_scenq", quantity="100.000")
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(
            Demand(
                id="dem_q",
                organization_id="org_scenq",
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
                quality_requirements={"required_keys": ["mfi"]},
                pricing_constraints=PRICED,
                certifications=[],
                regulatory_constraints={},
                substitutions=[],
                recurrence={},
                version=1,
                created_by="act_org_scenq",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )
    demand = _domain_demand_row(engine, "dem_q")
    base = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[demand],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    assert base.ranking == ()
    scenario = assess_resource_first_hypothetical(
        source=_domain_state_row(engine),
        overrides=HypotheticalOverrides(established_quality_keys=("mfi",)),
        demands=[demand],
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(),
        now=NOW,
    )
    assert scenario.ranking != ()
    assert scenario.candidates[0].mandatory_unknowns == ()
    # the canonical source still lacks the key
    assert "mfi" not in _domain_state_row(engine).quality


def test_oracle_empty_overrides_rejected():
    client, token, engine = make_client("org_scen0")
    seed_state(engine, "org_scen0")
    seed_demand(engine, "org_scen0", pricing=PRICED)
    from crr.domain.errors import DomainError

    with pytest.raises(DomainError):
        assess_resource_first_hypothetical(
            source=_domain_state_row(engine),
            overrides=HypotheticalOverrides(),
            demands=[_domain_demand_row(engine)],
            capabilities=[],
            transformations=[],
            reservations=[],
            unit_registry=REGISTRY,
            limits=AssessmentLimits(),
            economics=_econ(),
            now=NOW,
        )


# ------------------------------- API-level scenario endpoint tests


def test_api_scenario_endpoint_end_to_end_and_read_only():
    client, token, engine = make_client("org_api_scen", scopes=["assessments:compute"])
    seed_state(engine, "org_api_scen", quantity="100.000")
    seed_demand(
        engine, "org_api_scen", minimum="80.000", target="85.000", maximum="90.000", pricing=PRICED
    )
    seed_reservation(engine, "org_api_scen", value="30.000")
    base = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": {"currency": "SAR"}},
    )
    assert base.status_code == 200
    assert base.json()["data"]["candidates"][0]["status"] == "INFEASIBLE"
    assert base.json()["data"]["provenance"]["knowledge_revision"] == knowledge_revision()
    assert base.json()["data"]["hypothetical"] is None
    scenario = client.post(
        "/v1/assessments/scenario",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "hypothetical": {"additional_quantity": {"value": "20.000", "unit": "t"}},
            "economics": {"currency": "SAR"},
        },
    )
    assert scenario.status_code == 200, scenario.text
    data = scenario.json()["data"]
    assert data["hypothetical"]["active"] is True
    assert data["hypothetical"]["mutates_canonical_state"] is False
    assert data["available_quantity"]["value"] == "90"
    assert data["candidates"][0]["status"] == "FEASIBLE"
    assert data["provenance"]["hypothetical"]["overrides"]["additional_quantity"] == {
        "value": "20.000",
        "unit": "t",
    }
    # read-only: the normal endpoint still sees 70 t and INFEASIBLE
    again = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": {"currency": "SAR"}},
    )
    assert again.json()["data"]["available_quantity"]["value"] == "70"
    assert again.json()["data"]["candidates"][0]["status"] == "INFEASIBLE"
    # blockers carry remediation hints
    blockers = again.json()["data"]["blockers"]
    assert blockers and all(
        b.get("remediation") for b in blockers if b["category"] == "QUANTITY_SHORTFALL"
    )


def test_api_scenario_requires_override_and_economics_for_transport():
    client, token, engine = make_client("org_api_scen2", scopes=["assessments:compute"])
    seed_state(engine, "org_api_scen2")
    seed_demand(engine, "org_api_scen2", pricing=PRICED)
    empty = client.post(
        "/v1/assessments/scenario",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "hypothetical": {}},
    )
    assert empty.status_code == 422
    no_econ = client.post(
        "/v1/assessments/scenario",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "hypothetical": {
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"}
            },
        },
    )
    assert no_econ.status_code == 422
    wrong_scope = client.post(
        "/v1/assessments/scenario",
        headers={"Authorization": "Bearer other"},
        json={
            "resource_state_id": "rst_a",
            "hypothetical": {"additional_quantity": {"value": "1", "unit": "t"}},
        },
    )
    assert wrong_scope.status_code in (401, 403)


def test_api_scenario_contract_validates_against_schema():
    import json
    from pathlib import Path

    import jsonschema

    client, token, engine = make_client("org_api_scen3", scopes=["assessments:compute"])
    seed_state(engine, "org_api_scen3")
    seed_demand(engine, "org_api_scen3", pricing=PRICED)
    response = client.post(
        "/v1/assessments/scenario",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "hypothetical": {"established_quality_keys": ["mfi"]},
            "economics": {"currency": "SAR"},
        },
    )
    assert response.status_code == 200, response.text
    schema = json.loads(
        (Path(__file__).parent.parent / "contracts" / "assessment_response.schema.json").read_text()
    )
    jsonschema.validate(response.json()["data"], schema)


def test_regression_supplier_net_subtracts_processing_and_transport():
    """MD010 confirmed-defect regression: supplier net recovery must be
    material - (processing + transport + fixed), per the assessment contract.
    The pre-fix implementation returned the gross material price."""
    client, token, engine = make_client("org_netfix")
    seed_state(engine, "org_netfix", quantity="100.000")
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(
            Demand(
                id="dem_pellet",
                organization_id="org_netfix",
                required_state="HDPE_PELLET",
                quantity_min_value=Decimal("16.000"),
                quantity_target_value=Decimal("16.000"),
                quantity_max_value=Decimal("16.000"),
                remaining_quantity_value=Decimal("16.000"),
                unit="t",
                unit_registry_version=REG,
                status="ACTIVE",
                location_constraints={},
                timing_start=NOW - timedelta(hours=1),
                timing_end=LATER,
                quality_requirements={},
                pricing_constraints={"price_per_unit": {"value": "200", "currency": "SAR"}},
                certifications=[],
                regulatory_constraints={},
                substitutions=[],
                recurrence={},
                version=1,
                created_by="act_org_netfix",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )
    seed_processing(engine, "org_netfix")
    result = assess_resource_first(
        source=_domain_state_row(engine),
        demands=[_domain_demand_row(engine, "dem_pellet")],
        capabilities=_capabilities(engine, "org_netfix"),
        transformations=_transformations(engine, "org_netfix"),
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=_econ(perspective=EconomicPerspectiveChoice.SUPPLIER),
        now=NOW,
    )
    candidate = next(c for c in result.candidates if c.route_kind == "TRANSFORMATION")
    # yield 0.8 -> required input 20 t; material 3200; processing 50*20=1000;
    # transport 5*20=100; net = 3200 - 1000 - 100 = 2100 SAR (not 3200).
    assert candidate.economics.status.value == "COMPARABLE"
    assert candidate.economics.total.amount == Decimal("2100")
    assert candidate.economics.per_output_unit == 2100 / 16
