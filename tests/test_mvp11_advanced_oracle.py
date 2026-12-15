"""MD011 advanced computational oracle: depth-2 routing, PROCESSOR economics,
bounded read-only optimization and extended counterfactuals.

Every expected value below is derived by hand from the scenario definition and
the documented contract semantics — the engine is never its own oracle. All
scenarios are synthetic; no commercial or operational claim is made. MD011-D
artifacts are derived recommendations only and are asserted non-mutating.
"""

from datetime import timedelta
from decimal import Decimal
from fractions import Fraction

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker
from test_assessment_api import LATER, NOW, PRICED, REG, auth, make_client, seed_demand, seed_state

from crr.capability_model import Capability
from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    PerUnitCost,
    assess_resource_first,
)
from crr.domain.errors import DomainError
from crr.domain.multi_route import (
    MAX_ROUTE_DEPTH,
    evaluate_depth_two_route,
    guaranteed_output,
    required_input_for,
)
from crr.domain.planning import (
    MAX_OPTIMIZATION_CANDIDATES,
    Objective,
    OptimizationStatus,
    PlanRouteInput,
    optimize,
)
from crr.domain.quantity import Quantity
from crr.models import ResourceState
from crr.reservation_model import Reservation as ReservationRecord
from crr.transformation_model import Transformation
from crr.unit_registry import load_unit_registry

REGISTRY = load_unit_registry()


# ---------------------------------------------------------------- helpers


def _seed_chain(
    engine,
    org_id,
    *,
    first_id="tr1",
    second_id="tr2",
    cap1_id="cap1",
    cap2_id="cap2",
    first_yields=("0.80", "0.80", "0.90"),  # min, target, max
    second_yields=("0.75", "0.75", "0.85"),
    first_in="HDPE_OFFCUT",
    first_out="HDPE_FLAKE",
    second_in="HDPE_FLAKE",
    second_out="HDPE_PELLET",
    cap1_capacity="200",
    cap2_capacity="200",
    proc1="100",
    proc2="150",
    duration=3600,
):
    """Seed a two-step single-site chain (synthetic)."""
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    loc = f"loc_{org_id}"
    with factory.begin() as session:
        for cap_id, capacity, proc, transf_id in (
            (cap1_id, cap1_capacity, proc1, first_id),
            (cap2_id, cap2_capacity, proc2, second_id),
        ):
            session.add(
                Capability(
                    id=cap_id,
                    organization_id=org_id,
                    accepted_inputs=[{"state_type": first_in if cap_id == cap1_id else second_in}],
                    output_specifications={
                        "state_type": first_out if cap_id == cap1_id else second_out
                    },
                    transformation_ids=[transf_id],
                    capacity_value=Decimal(capacity),
                    unit="t",
                    unit_registry_version=REG,
                    minimum_batch_value=None,
                    location_id=loc,
                    operating_window_start=NOW - timedelta(hours=2),
                    operating_window_end=LATER + timedelta(hours=2),
                    processing_cost={"per_input_unit": {"value": proc, "currency": "SAR"}},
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
        for tr_id, (ymin, yt, ymax), ins, outs, caps in (
            (first_id, first_yields, first_in, first_out, [cap1_id]),
            (second_id, second_yields, second_in, second_out, [cap2_id]),
        ):
            session.add(
                Transformation(
                    id=tr_id,
                    organization_id=org_id,
                    input_specifications=[{"state_type": ins}],
                    output_specifications=[{"state_type": outs}],
                    yield_min_value=Decimal(ymin),
                    yield_target_value=Decimal(yt),
                    yield_max_value=Decimal(ymax),
                    loss_residuals=[],
                    duration_seconds=duration,
                    capacity_value=Decimal("200"),
                    unit="t",
                    unit_registry_version=REG,
                    cost_metadata={},
                    quality_effects={},
                    regulatory_requirements={},
                    eligible_capability_ids=caps,
                    eligible_location_ids=[loc],
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{org_id}",
                    provenance={"source_type": "TEST"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )


def _load(engine, org_id):
    from crr.reservation_api import _domain as _domain_reservation
    from crr.routing_api import (
        _domain_capability,
        _domain_demand,
        _domain_state,
        _domain_transformation,
    )

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        source = _domain_state(
            session.scalar(select(ResourceState).where(ResourceState.id == "rst_a"))
        )
        demands = [
            _domain_demand(r)
            for r in session.scalars(
                select(__import__("crr.demand_model", fromlist=["Demand"]).Demand).where(
                    __import__("crr.demand_model", fromlist=["Demand"]).Demand.organization_id
                    == org_id
                )
            ).all()
        ]
        caps = [
            _domain_capability(r)
            for r in session.scalars(
                select(Capability).where(Capability.organization_id == org_id)
            ).all()
        ]
        trans = [
            _domain_transformation(r)
            for r in session.scalars(
                select(Transformation).where(Transformation.organization_id == org_id)
            ).all()
        ]
        reservations = [
            _domain_reservation(r)
            for r in session.scalars(
                select(ReservationRecord).where(ReservationRecord.organization_id == org_id)
            ).all()
        ]
    return source, demands, caps, trans, reservations


def _proc_econ(acquisition="500", transport=None, fixed=()):
    return EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.PROCESSOR,
        transport_cost_per_unit=(
            PerUnitCost(amount=Decimal(transport), currency="SAR", unit="t")
            if transport is not None
            else None
        ),
        fixed_costs=tuple(fixed),
        transport_applicable=transport is not None,
        fixed_costs_applicable=True,
        acquisition_cost_per_unit=(
            PerUnitCost(amount=Decimal(acquisition), currency="SAR", unit="t")
            if acquisition is not None
            else None
        ),
    )


# ------------------------------------------- CP51: exact chained yield math


def test_cp51_chained_yield_arithmetic_is_exact():
    """Hand-derived: 100 t x 0.8 x 0.75 -> guaranteed 60 t, target 80 t.

    For a 30 t output demand: required input = 30 / (0.8*0.75) = 50 t and the
    intermediate quantity = 50 x 0.8 = 40 t.
    """

    def tr(ymin, yt):
        from crr.domain.transformation import Transformation as DomainT
        from crr.domain.transformation import TransformationStatus

        return DomainT(
            id="x",
            organization_id="o",
            input_specifications=({"state_type": "A"},),
            output_specifications=({"state_type": "B"},),
            yield_min=Decimal(ymin),
            yield_target=Decimal(yt),
            yield_max=Decimal("1"),
            loss_residuals=(),
            duration_seconds=60,
            capacity=Quantity(Decimal("1000"), "t", REG),
            cost_metadata={},
            quality_effects={},
            regulatory_requirements={},
            eligible_capability_ids=(),
            eligible_location_ids=(),
            status=TransformationStatus.ACTIVE,
            version=1,
            created_by="a",
            provenance={"source_type": "TEST"},
            created_at=NOW,
            updated_at=NOW,
        )

    t1, t2 = tr("0.80", "0.80"), tr("0.75", "0.75")
    # 100 t x 0.8 = 80 t intermediate; x 0.75 = 60 t guaranteed final
    assert guaranteed_output(Decimal("100"), t1, t2) == Fraction(60)  # 100*.8*.75
    assert guaranteed_output(Decimal("100"), t1) == Fraction(80)  # intermediate at target yield
    assert required_input_for(Fraction(80), t1, t2) == Fraction(400, 3)  # 80/(.8*.75)
    assert required_input_for(Fraction(30), t1, t2) == Fraction(50)  # 30/.6
    assert Fraction(50) * Fraction(t1.yield_target) == Fraction(40)  # intermediate 40 t


def test_cp51_depth_two_route_feasible_candidate_shape():
    client, token, engine = make_client("org_cp51a", scopes=["assessments:compute"])
    seed_state(engine, "org_cp51a", quantity="100.000")
    seed_demand(
        engine,
        "org_cp51a",
        demand_id="dem_p",
        required_state="HDPE_PELLET",
        minimum="30.000",
        target="30.000",
        maximum="60.000",
        pricing=PRICED,
    )
    _seed_chain(engine, "org_cp51a")
    source, demands, caps, trans, reservations = _load(engine, "org_cp51a")
    demand = next(d for d in demands if d.id == "dem_p")
    t1 = next(t for t in trans if t.id == "tr1")
    t2 = next(t for t in trans if t.id == "tr2")
    c1 = next(c for c in caps if c.id == "cap1")
    c2 = next(c for c in caps if c.id == "cap2")
    available = Quantity(Decimal("100"), "t", REG)
    route = evaluate_depth_two_route(
        source=source,
        demand=demand,
        first=t1,
        first_capability=c1,
        second=t2,
        second_capability=c2,
        available=available,
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    assert route.status.value == "FEASIBLE"
    assert route.id == "route_rst_a_tr1_tr2_dem_p"
    assert len(route.legs) == 2
    assert route.legs[0].output_state_type == "HDPE_FLAKE" == route.legs[1].input_state_type
    assert route.provenance["route_depth"] == 2
    assert "excluded" in route.provenance["cycle_policy"]
    # guaranteed chained output 100*.8*.75 = 60 t >= demand min 30 t
    assert guaranteed_output(available.value, t1, t2) == Fraction(60)


def test_cp51_cycle_policy_excludes_return_to_source_state_and_repeats():
    client, token, engine = make_client("org_cp51b", scopes=["assessments:compute"])
    seed_state(engine, "org_cp51b", quantity="100.000")
    seed_demand(
        engine,
        "org_cp51b",
        demand_id="dem_p",
        required_state="HDPE_OFFCUT",
        minimum="10.000",
        target="20.000",
        maximum="60.000",
        pricing=PRICED,
    )
    # second step outputs the SOURCE state type -> A->B->A excluded by policy
    _seed_chain(engine, "org_cp51b", second_out="HDPE_OFFCUT")
    source, demands, caps, trans, reservations = _load(engine, "org_cp51b")
    demand = next(d for d in demands if d.id == "dem_p")
    t1 = next(t for t in trans if t.id == "tr1")
    t2 = next(t for t in trans if t.id == "tr2")
    c1 = next(c for c in caps if c.id == "cap1")
    c2 = next(c for c in caps if c.id == "cap2")
    available = Quantity(Decimal("100"), "t", REG)
    route = evaluate_depth_two_route(
        source=source,
        demand=demand,
        first=t1,
        first_capability=c1,
        second=t2,
        second_capability=c2,
        available=available,
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    assert route.status.value == "INFEASIBLE"
    codes = {r.code for r in route.rejections}
    assert "CYCLE_EXCLUDED" in codes
    # repeated transformation id is also excluded
    route2 = evaluate_depth_two_route(
        source=source,
        demand=demand,
        first=t1,
        first_capability=c1,
        second=t1,
        second_capability=c1,
        available=available,
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    assert route2.status.value == "INFEASIBLE"
    assert "CYCLE_EXCLUDED" in {r.code for r in route2.rejections}


# ------------------------------------- CP52: depth-2 PROCESSOR economics


def test_cp52_two_step_processor_economics_hand_derived():
    """Hand-derived CP52: 100 t in; acq 500/t + proc 100/t step1 + 150/t step2
    + transport 6000 (fixed) => total cost 78,000 for 60 t out (1,300/t).

    Target output 60 t at chained target yield 0.8*0.75=0.6 requires 100 t in;
    step-2 input = 100*0.8 = 80 t. With a 0 SAR/t output price the PROCESSOR
    contribution is exactly -78,000 SAR (-1,300 SAR per output t).
    """
    client, token, engine = make_client("org_cp52", scopes=["assessments:compute"])
    seed_state(engine, "org_cp52", quantity="100.000")
    seed_demand(
        engine,
        "org_cp52",
        demand_id="dem_p",
        required_state="HDPE_PELLET",
        minimum="60.000",
        target="60.000",
        maximum="60.000",
        pricing={"price_per_unit": {"value": "0", "currency": "SAR"}},
    )
    _seed_chain(engine, "org_cp52")
    source, demands, caps, trans, reservations = _load(engine, "org_cp52")
    from crr.domain.assessment import FixedCost
    from crr.domain.economics import Money

    econ = _proc_econ(
        acquisition="500",
        transport=None,
        fixed=(FixedCost(label="transport", amount=Money(Decimal("6000"), "SAR")),),
    )
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=caps,
        transformations=trans,
        reservations=reservations,
        unit_registry=REGISTRY,
        limits=AssessmentLimits(max_depth=2),
        economics=econ,
        now=NOW,
    )
    two_step = [c for c in result.candidates if len(c.candidate.legs) == 2]
    assert two_step, "depth-2 candidate must be generated when max_depth=2"
    eco = two_step[0].economics
    assert two_step[0].candidate.status.value == "FEASIBLE"
    assert eco.status.value == "COMPARABLE"
    assert eco.perspective.value == "PROCESSOR"
    # acquisition 500*100=50000; step1 100*100=10000; step2 150*80=12000; fixed 6000
    assert eco.total.amount == Decimal("-78000")
    assert eco.per_output_unit == Fraction(-1300)
    labels = dict(eco.components)
    assert labels["input_acquisition"].amount == Decimal("50000")
    assert labels["processing_step1"].amount == Decimal("10000")
    assert labels["processing_step2"].amount == Decimal("12000")
    assert labels["fixed:transport"].amount == Decimal("6000")


def test_processor_perspective_never_infers_acquisition_cost():
    """PROCESSOR without a declared acquisition cost is UNKNOWN, never ranked."""
    client, token, engine = make_client("org_cp52b", scopes=["assessments:compute"])
    seed_state(engine, "org_cp52b", quantity="100.000")
    seed_demand(
        engine,
        "org_cp52b",
        demand_id="dem_p",
        required_state="HDPE_PELLET",
        minimum="60.000",
        target="60.000",
        maximum="60.000",
        pricing=PRICED,
    )
    _seed_chain(engine, "org_cp52b")
    source, demands, caps, trans, reservations = _load(engine, "org_cp52b")
    econ = _proc_econ(acquisition=None, transport="5")
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=caps,
        transformations=trans,
        reservations=reservations,
        unit_registry=REGISTRY,
        limits=AssessmentLimits(max_depth=2),
        economics=econ,
        now=NOW,
    )
    two_step = [c for c in result.candidates if len(c.candidate.legs) == 2]
    assert two_step and two_step[0].economics.status.value == "UNKNOWN"
    assert any("acquisition" in m for m in two_step[0].economics.missing)
    assert not result.ranking  # UNKNOWN never receives a rank


def test_max_depth_is_bounded_and_validated():
    assert MAX_ROUTE_DEPTH == 2
    with pytest.raises(DomainError):
        AssessmentLimits(max_depth=3)
    with pytest.raises(DomainError):
        AssessmentLimits(max_depth=0)
    # default stays at the accepted baseline depth of 1
    assert AssessmentLimits().max_depth == 1


def test_depth_two_candidates_only_when_max_depth_two():
    client, token, engine = make_client("org_depth", scopes=["assessments:compute"])
    seed_state(engine, "org_depth", quantity="100.000")
    seed_demand(
        engine,
        "org_depth",
        demand_id="dem_p",
        required_state="HDPE_PELLET",
        minimum="10.000",
        target="20.000",
        maximum="60.000",
        pricing=PRICED,
    )
    _seed_chain(engine, "org_depth")
    source, demands, caps, trans, reservations = _load(engine, "org_depth")
    econ = EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.BUYER,
        transport_applicable=False,
        fixed_costs_applicable=False,
    )
    shallow = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=caps,
        transformations=trans,
        reservations=reservations,
        unit_registry=REGISTRY,
        limits=AssessmentLimits(max_depth=1),
        economics=econ,
        now=NOW,
    )
    assert all(len(c.candidate.legs) <= 1 for c in shallow.candidates)
    deep = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=caps,
        transformations=trans,
        reservations=reservations,
        unit_registry=REGISTRY,
        limits=AssessmentLimits(max_depth=2),
        economics=econ,
        now=NOW,
    )
    assert any(len(c.candidate.legs) == 2 for c in deep.candidates)
    assert deep.provenance["limits"]["max_depth"] == 2


# ------------------------------------- CP53: bounded shared-capacity plan


def test_cp53_shared_capacity_plan_is_exact_and_optimal_within_model():
    """Hand-derived CP53: shared capacity 60 t; route A 40 t @ 300 + route B
    40 t @ 200 per output unit => plan A=40, B=20, total contribution 16,000."""
    routes = [
        PlanRouteInput(
            candidate_id="route_A",
            value_per_output=Fraction(300),
            input_per_output=Fraction(1),
            capacity_per_output=Fraction(1),
            max_output=Fraction(40),
        ),
        PlanRouteInput(
            candidate_id="route_B",
            value_per_output=Fraction(200),
            input_per_output=Fraction(1),
            capacity_per_output=Fraction(1),
            max_output=Fraction(40),
        ),
    ]
    result = optimize(
        routes=routes,
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=Fraction(60),
        source_available=Fraction(1000),
        unit_registry=REGISTRY,
    )
    by_id = {p.candidate_id: p for p in result.planned}
    assert by_id["route_A"].planned_output == Fraction(40)
    assert by_id["route_B"].planned_output == Fraction(20)
    assert result.total_value == Fraction(16000)  # 40*300 + 20*200
    assert result.status is OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
    assert result.capacity_binding is True
    assert result.source_binding is False
    assert result.capacity_used == Fraction(60)
    assert result.unused_source == Fraction(940)


def test_optimize_candidate_bound_is_enforced_and_disclosed():
    routes = [
        PlanRouteInput(
            candidate_id=f"r{i}",
            value_per_output=Fraction(1),
            input_per_output=Fraction(1),
            capacity_per_output=Fraction(1),
            max_output=Fraction(1),
        )
        for i in range(MAX_OPTIMIZATION_CANDIDATES + 1)
    ]
    with pytest.raises(DomainError):
        optimize(
            routes=routes,
            objective=Objective.MAXIMIZE_CONTRIBUTION,
            shared_capacity=Fraction(10),
            unit_registry=REGISTRY,
        )


def test_optimize_minimize_without_requirement_is_unsupported_not_optimal():
    """CP03/CP04: minimization without a fulfillment requirement is degenerate;
    it must be classified UNSUPPORTED_MODEL, never reported as an optimum."""
    routes = [
        PlanRouteInput(
            candidate_id="cheap",
            value_per_output=Fraction(10),
            input_per_output=Fraction(1),
            capacity_per_output=Fraction(1),
            max_output=Fraction(30),
        ),
    ]
    result = optimize(
        routes=routes,
        objective=Objective.MINIMIZE_DELIVERED_COST,
        source_available=Fraction(100),
        unit_registry=REGISTRY,
    )
    assert result.status is OptimizationStatus.UNSUPPORTED_MODEL
    assert result.planned == ()


def test_optimize_minimize_with_requirement_is_best_observed_exact():
    routes = [
        PlanRouteInput(
            candidate_id="cheap",
            value_per_output=Fraction(10),
            input_per_output=Fraction(1),
            capacity_per_output=Fraction(1),
            max_output=Fraction(30),
        ),
        PlanRouteInput(
            candidate_id="dear",
            value_per_output=Fraction(20),
            input_per_output=Fraction(1),
            capacity_per_output=Fraction(1),
            max_output=Fraction(30),
        ),
    ]
    result = optimize(
        routes=routes,
        objective=Objective.MINIMIZE_DELIVERED_COST,
        source_available=Fraction(100),
        unit_registry=REGISTRY,
        min_output_required=Fraction(30),
    )
    # cheapest route covers the requirement; dear stays at zero
    assert result.status is OptimizationStatus.BEST_OBSERVED_PLAN
    assert {p.candidate_id: p.planned_output for p in result.planned} == {"cheap": Fraction(30)}
    assert result.total_value == Fraction(-300)  # engine sign convention: -cost


# ------------------------------------- API-level MD011 tests


def _seed_shared_cap(engine, org_id, capacity="60"):
    """One transformation (yield 1.0) on one capability with shared capacity."""
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    loc = f"loc_{org_id}"
    with factory.begin() as session:
        session.add(
            Capability(
                id="cap_shared",
                organization_id=org_id,
                accepted_inputs=[{"state_type": "HDPE_OFFCUT"}],
                output_specifications={"state_type": "HDPE_PELLET"},
                transformation_ids=["tr_y1"],
                capacity_value=Decimal(capacity),
                unit="t",
                unit_registry_version=REG,
                minimum_batch_value=None,
                location_id=loc,
                operating_window_start=NOW - timedelta(hours=2),
                operating_window_end=LATER + timedelta(hours=2),
                processing_cost={"per_input_unit": {"value": "0", "currency": "SAR"}},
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
                id="tr_y1",
                organization_id=org_id,
                input_specifications=[{"state_type": "HDPE_OFFCUT"}],
                output_specifications=[{"state_type": "HDPE_PELLET"}],
                yield_min_value=Decimal("1"),
                yield_target_value=Decimal("1"),
                yield_max_value=Decimal("1"),
                loss_residuals=[],
                duration_seconds=3600,
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=REG,
                cost_metadata={},
                quality_effects={},
                regulatory_requirements={},
                eligible_capability_ids=["cap_shared"],
                eligible_location_ids=[loc],
                status="ACTIVE",
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )


def test_api_optimize_cp53_end_to_end_and_read_only():
    """CP53 over the API: two 40 t demands, shared capability 60 t, supplier net
    300/t and 200/t => plan A=40, B=20, objective value 16,000; read-only."""
    client, token, engine = make_client("org_cp53api", scopes=["assessments:compute"])
    seed_state(engine, "org_cp53api", quantity="100.000")
    seed_demand(
        engine,
        "org_cp53api",
        demand_id="dem_a",
        required_state="HDPE_PELLET",
        minimum="40.000",
        target="40.000",
        maximum="40.000",
        pricing={"price_per_unit": {"value": "305", "currency": "SAR"}},  # net 300/t
    )
    seed_demand(
        engine,
        "org_cp53api",
        demand_id="dem_b",
        required_state="HDPE_PELLET",
        minimum="40.000",
        target="40.000",
        maximum="40.000",
        pricing={"price_per_unit": {"value": "205", "currency": "SAR"}},  # net 200/t
    )
    # capability declares 200 t; the CP53 planning budget is a declared 60 t
    _seed_shared_cap(engine, "org_cp53api", capacity="200")

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        before = {
            "reservations": session.scalar(select(func.count()).select_from(ReservationRecord)),
            "state_qty": session.scalar(
                select(ResourceState.quantity_value).where(ResourceState.id == "rst_a")
            ),
        }

    response = client.post(
        "/v1/assessments/optimize",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "objective": "MAXIMIZE_CONTRIBUTION",
            "shared_capability_id": "cap_shared",
            "shared_capacity_override": {"value": "60", "unit": "t"},
            "economics": {
                "currency": "SAR",
                "perspective": "SUPPLIER",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["status"] == "OPTIMAL_WITHIN_DECLARED_MODEL"
    assert data["candidates_truncated"] is False
    planned = {p["candidate_id"]: p["planned_output"] for p in data["planned"]}
    assert planned["route_rst_a_tr_y1_dem_a"] == "40"
    assert planned["route_rst_a_tr_y1_dem_b"] == "20"
    assert data["totals"]["objective_value"] == "16000"
    assert data["totals"]["capacity_used"] == "60"
    assert data["binding"]["shared_capacity"] is True
    # CP30: search completeness disclosed separately from optimization truncation
    assert "assessment_completeness" in data
    assert data["assessment_completeness"]["max_depth"] == 1
    assert data["provenance"]["non_mutating"] is True

    # negative non-mutation: nothing persisted, nothing reserved, nothing authorized
    with factory.begin() as session:
        after = {
            "reservations": session.scalar(select(func.count()).select_from(ReservationRecord)),
            "state_qty": session.scalar(
                select(ResourceState.quantity_value).where(ResourceState.id == "rst_a")
            ),
        }
    assert before == after


def test_api_optimize_rejects_unknown_shared_capability_and_bad_depth():
    client, token, engine = make_client("org_optneg", scopes=["assessments:compute"])
    seed_state(engine, "org_optneg")
    seed_demand(engine, "org_optneg", pricing=PRICED)
    econ = {"currency": "SAR"}
    missing = client.post(
        "/v1/assessments/optimize",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "shared_capability_id": "cap_nope",
            "economics": econ,
        },
    )
    assert missing.status_code == 404
    bad_depth = client.post(
        "/v1/assessments/optimize",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "limits": {"max_depth": 3}, "economics": econ},
    )
    assert bad_depth.status_code == 422
    no_econ = client.post(
        "/v1/assessments/optimize",
        headers=auth(token),
        json={"resource_state_id": "rst_a"},
    )
    assert no_econ.status_code == 422
    wrong_scope = client.post(
        "/v1/assessments/optimize",
        headers={"Authorization": "Bearer nope"},
        json={"resource_state_id": "rst_a", "economics": econ},
    )
    assert wrong_scope.status_code in (401, 403)


def test_api_scenario_compare_extended_overrides_read_only():
    """Baseline vs hypothetical with MD011-E overrides; canonical state untouched."""
    client, token, engine = make_client("org_cmp", scopes=["assessments:compute"])
    seed_state(engine, "org_cmp", quantity="100.000")
    seed_demand(
        engine,
        "org_cmp",
        demand_id="dem_p",
        required_state="HDPE_PELLET",
        minimum="30.000",
        target="30.000",
        maximum="60.000",
        pricing=PRICED,
    )
    _seed_chain(engine, "org_cmp")
    response = client.post(
        "/v1/assessments/scenario/compare",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "limits": {"max_depth": 2},
            "hypothetical": {
                "additional_quantity": {"value": "20.000", "unit": "t"},
                "disable_transformation_ids": ["tr2"],
            },
            "economics": {
                "currency": "SAR",
                "perspective": "SUPPLIER",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["provenance"]["non_mutating"] is True
    assert data["provenance"]["hypothetical_only"] is True
    assert data["hypothetical"]["disable_transformation_ids"] == ["tr2"]
    assert data["hypothetical"]["additional_quantity"]["value"] == "20.000"
    # scenario sees 120 t available; baseline sees 100 t
    assert data["scenario"]["available_quantity"]["value"] == "120"
    assert data["baseline"]["available_quantity"]["value"] == "100"
    # tr2 disabled in the scenario: no two-leg candidates there, still present at baseline
    assert any(len(c["legs"]) == 2 for c in data["baseline"]["candidates"])
    assert all(len(c["legs"]) <= 1 for c in data["scenario"]["candidates"])
    assert data["comparison"]["top_ranked_per_demand"]
    # canonical state untouched: plain resource endpoint still sees 100 t
    again = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "limits": {"max_depth": 2},
            "economics": {"currency": "SAR"},
        },
    )
    assert again.json()["data"]["available_quantity"]["value"] == "100"
    assert any(len(c["legs"]) == 2 for c in again.json()["data"]["candidates"])


def test_api_scenario_compare_validation_gaps():
    client, token, engine = make_client("org_cmpneg", scopes=["assessments:compute"])
    seed_state(engine, "org_cmpneg")
    seed_demand(engine, "org_cmpneg", pricing=PRICED)
    empty = client.post(
        "/v1/assessments/scenario/compare",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "hypothetical": {}},
    )
    assert empty.status_code == 422
    assert empty.json()["error"]["code"] == "EMPTY_HYPOTHETICAL"
    acq_without_econ = client.post(
        "/v1/assessments/scenario/compare",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "hypothetical": {
                "acquisition_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"}
            },
        },
    )
    assert acq_without_econ.status_code == 422
    assert acq_without_econ.json()["error"]["code"] == "ECONOMICS_REQUIRED"


def test_api_depth_two_visible_over_resource_endpoint_with_max_depth_two():
    client, token, engine = make_client("org_depthapi", scopes=["assessments:compute"])
    seed_state(engine, "org_depthapi", quantity="100.000")
    seed_demand(
        engine,
        "org_depthapi",
        demand_id="dem_p",
        required_state="HDPE_PELLET",
        minimum="30.000",
        target="30.000",
        maximum="60.000",
        pricing=PRICED,
    )
    _seed_chain(engine, "org_depthapi")
    shallow = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "economics": {"currency": "SAR"}},
    )
    assert shallow.status_code == 200
    assert all(len(c["legs"]) <= 1 for c in shallow.json()["data"]["candidates"])
    deep = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={
            "resource_state_id": "rst_a",
            "limits": {"max_depth": 2},
            "economics": {"currency": "SAR"},
        },
    )
    assert deep.status_code == 200, deep.text
    legs2 = [c for c in deep.json()["data"]["candidates"] if len(c["legs"]) == 2]
    assert legs2, "depth-2 routes must be returned when max_depth=2"
    assert legs2[0]["id"] == "route_rst_a_tr1_tr2_dem_p"
    assert legs2[0]["provenance"]["route_depth"] == 2
    assert deep.json()["data"]["completeness"]["limits"]["max_depth"] == 2
    over = client.post(
        "/v1/assessments/resource",
        headers=auth(token),
        json={"resource_state_id": "rst_a", "limits": {"max_depth": 5}},
    )
    assert over.status_code == 422
