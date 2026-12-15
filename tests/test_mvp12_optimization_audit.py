"""MD012 CP02-CP04: independent mathematical audit of the MD011 planning optimizer.

Every expectation below is derived by hand from the declared model (single
shared linear constraint, optional source constraint, optional group bounds).
The engine is never its own oracle.
"""

from fractions import Fraction

from crr.domain.planning import (
    Objective,
    OptimizationStatus,
    PlanRouteInput,
    optimize,
)
from crr.unit_registry import load_unit_registry

REGISTRY = load_unit_registry()
REG = "CRR-UNITS-0.1"
F = Fraction


def _r(cid, value, inp=None, cap=None, mx=None, group=None, unsupported=()):
    inp = F(1) if inp is None else inp
    cap = F(1) if cap is None else cap
    mx = F(10**6) if mx is None else mx
    return PlanRouteInput(
        candidate_id=cid,
        value_per_output=F(value),
        input_per_output=F(inp),
        capacity_per_output=F(cap),
        max_output=F(mx),
        group_id=group,
        unsupported_features=tuple(unsupported),
    )


def test_cp03_case_a_ratio_not_value_ordering():
    """Case A (directive): capacity 60; A: 300/unit consuming 3 cap/unit; B: 200/unit
    consuming 1 cap/unit. Optimum = B x 60 = 12,000 (A alone would give only 6,000).
    The engine must order by contribution PER CAPACITY UNIT, not raw contribution."""
    res = optimize(
        routes=[_r("A", 300, cap=3), _r("B", 200, cap=1)],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(60),
        source_available=F(10**6),
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
    assert {p.candidate_id: p.planned_output for p in res.planned} == {"B": F(60)}
    assert res.total_value == F(12000)


def test_cp03_case_b_two_shared_constraints_are_unsupported():
    """Case B: two simultaneous shared constraints cannot be proven by single-
    constraint ratio ordering; the model must classify UNSUPPORTED_MODEL."""
    res = optimize(
        routes=[_r("A", 300, cap=3), _r("B", 200, cap=1)],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(60),
        extra_shared_constraint_count=1,
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.UNSUPPORTED_MODEL
    assert res.planned == ()


def test_cp03_case_c_source_binds_capacity_free_not_proven():
    """Case C: source is the binding constraint while capacity remains; the plan is
    feasible but optimality must NOT be claimed."""
    res = optimize(
        routes=[_r("A", 100, inp=2, cap=1, mx=F(50))],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(1000),
        source_available=F(60),  # only 30 output units possible
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.FEASIBLE_PLAN_NOT_PROVEN
    assert res.source_binding is True
    assert res.capacity_binding is False
    assert res.planned[0].planned_output == F(30)


def test_cp03_case_d_neither_constraint_binds_is_optimal():
    """Case D: with ample capacity and source, all positive routes max out, which
    is provably optimal for maximization."""
    res = optimize(
        routes=[_r("A", 100, mx=F(10)), _r("B", 50, mx=F(20))],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(10**6),
        source_available=F(10**6),
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.OPTIMAL_WITHIN_DECLARED_MODEL
    assert {p.candidate_id: p.planned_output for p in res.planned} == {"A": F(10), "B": F(20)}
    assert res.total_value == F(2000)


def test_cp03_case_e_negative_contribution_routes_get_zero():
    """Case E (confirmed defect corrected): under maximization a negative-value
    route must receive ZERO even when capacity is free; it must not consume
    capacity or drag down the total."""
    res = optimize(
        routes=[_r("good", 100, mx=F(10)), _r("bad", -500, mx=F(999))],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(10**6),
        source_available=F(10**6),
        unit_registry=REGISTRY,
    )
    assert {p.candidate_id: p.planned_output for p in res.planned} == {"good": F(10)}
    assert res.total_value == F(1000)
    assert "bad" in res.provenance["model"]  # exclusion disclosed


def test_cp03_case_f_same_demand_group_capped():
    """Case F: two routes serving the SAME demand must not jointly exceed the
    demand bound; when the group cap binds, optimality is not claimed."""
    res = optimize(
        routes=[
            _r("A", 300, cap=1, mx=F(40), group="dem1"),
            _r("B", 200, cap=1, mx=F(40), group="dem1"),
        ],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(1000),  # capacity free; group cap 60 binds
        source_available=F(10**6),
        group_bounds={"dem1": F(60)},
        unit_registry=REGISTRY,
    )
    total = sum((p.planned_output for p in res.planned), F(0))
    assert total == F(60)
    # best value-first allocation within the group: A gets 40, B gets 20
    assert {p.candidate_id: p.planned_output for p in res.planned} == {"A": F(40), "B": F(20)}
    assert res.total_value == F(16000)
    assert res.status is OptimizationStatus.FEASIBLE_PLAN_NOT_PROVEN  # group bound binding


def test_cp03_case_g_yield_adjusted_consumption():
    """Case G: yield-adjusted coefficients — a route with chained target yield 0.5
    consumes 2 input units and 2 capacity units per output unit; arithmetic stays
    exact even when the rational does not terminate in decimal."""
    res = optimize(
        routes=[
            _r("y50", 100, inp=F(1, 2) ** -1, cap=2, mx=F(10)),  # 1/0.5 = 2
            _r("y33", 90, inp=F(3), cap=3, mx=F(10)),  # 1/(1/3) = 3
        ],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(6),
        source_available=F(10**6),
        unit_registry=REGISTRY,
    )
    # ratios: y50 -> 100/2 = 50; y33 -> 90/3 = 30; y50 first: uses 2*10=20 > 6 -> 3 units
    assert {p.candidate_id: p.planned_output for p in res.planned} == {"y50": F(3)}
    assert res.total_value == F(300)
    assert res.capacity_used == F(6)


def test_cp03_case_h_fixed_costs_or_batches_are_unsupported():
    """Case H: fixed costs / indivisible batches are outside the linear model and
    must classify UNSUPPORTED_MODEL rather than silently plan around them."""
    res = optimize(
        routes=[_r("A", 100, unsupported=("fixed_costs",))],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(10),
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.UNSUPPORTED_MODEL
    res2 = optimize(
        routes=[_r("A", 100, unsupported=("minimum_batch",))],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        unit_registry=REGISTRY,
    )
    assert res2.status is OptimizationStatus.UNSUPPORTED_MODEL


def test_empty_search_is_not_industrial_infeasibility():
    """CP04: an empty candidate set is EMPTY, never proof of physical infeasibility."""
    res = optimize(
        routes=[],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(10),
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.EMPTY


def test_truncation_flag_is_reported_separately():
    res = optimize(
        routes=[_r("A", 1)],
        objective=Objective.MAXIMIZE_CONTRIBUTION,
        shared_capacity=F(5),
        candidate_truncated=True,
        unit_registry=REGISTRY,
    )
    assert res.status is OptimizationStatus.TRUNCATED_CANDIDATES
    assert res.truncated is True


# ------------------- CP05/CP06: intermediate-state and chained-quantity audit

from datetime import timedelta  # noqa: E402
from decimal import Decimal  # noqa: E402

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from test_assessment_api import LATER, NOW, PRICED, make_client, seed_demand, seed_state  # noqa: E402
from test_assessment_api import REG as REG_VERSION  # noqa: E402

from crr.capability_model import Capability  # noqa: E402
from crr.domain.multi_route import evaluate_depth_two_route  # noqa: E402
from crr.domain.quantity import Quantity  # noqa: E402
from crr.models import ResourceState  # noqa: E402
from crr.transformation_model import Transformation  # noqa: E402


def _chain(
    engine,
    org_id,
    *,
    t2_in_keys=None,
    t1_out_keys=None,
    t2_out_keys=None,
    t1_yields=("0.80", "0.80", "0.90"),
    t2_yields=("0.75", "0.75", "0.85"),
    cap1="200",
    cap2="200",
    batch2=None,
    t2_effects=None,
):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    loc = f"loc_{org_id}"
    with factory.begin() as session:
        session.add(
            Capability(
                id="c1",
                organization_id=org_id,
                accepted_inputs=[{"state_type": "SRC"}],
                output_specifications={"state_type": "MID"},
                transformation_ids=["t1"],
                capacity_value=Decimal(cap1),
                unit="t",
                unit_registry_version=REG_VERSION,
                minimum_batch_value=None,
                location_id=loc,
                operating_window_start=NOW - timedelta(hours=2),
                operating_window_end=LATER + timedelta(hours=2),
                processing_cost={"per_input_unit": {"value": "1", "currency": "SAR"}},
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
            Capability(
                id="c2",
                organization_id=org_id,
                accepted_inputs=[{"state_type": "MID"}],
                output_specifications={"state_type": "FIN"},
                transformation_ids=["t2"],
                capacity_value=Decimal(cap2),
                unit="t",
                unit_registry_version=REG_VERSION,
                minimum_batch_value=Decimal(batch2) if batch2 else None,
                location_id=loc,
                operating_window_start=NOW - timedelta(hours=2),
                operating_window_end=LATER + timedelta(hours=2),
                processing_cost={"per_input_unit": {"value": "1", "currency": "SAR"}},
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
        t1_out = [{"state_type": "MID"}]
        if t1_out_keys:
            t1_out[0]["established_quality_keys"] = t1_out_keys
        t2_in = [{"state_type": "MID"}]
        if t2_in_keys:
            t2_in[0]["required_quality_keys"] = t2_in_keys
        t2_out = [{"state_type": "FIN"}]
        if t2_out_keys:
            t2_out[0]["established_quality_keys"] = t2_out_keys
        session.add(
            Transformation(
                id="t1",
                organization_id=org_id,
                input_specifications=[{"state_type": "SRC"}],
                output_specifications=t1_out,
                yield_min_value=Decimal(t1_yields[0]),
                yield_target_value=Decimal(t1_yields[1]),
                yield_max_value=Decimal(t1_yields[2]),
                loss_residuals=[],
                duration_seconds=3600,
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=REG_VERSION,
                cost_metadata={},
                quality_effects={},
                regulatory_requirements={},
                eligible_capability_ids=["c1"],
                eligible_location_ids=[loc],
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
                id="t2",
                organization_id=org_id,
                input_specifications=t2_in,
                output_specifications=t2_out,
                yield_min_value=Decimal(t2_yields[0]),
                yield_target_value=Decimal(t2_yields[1]),
                yield_max_value=Decimal(t2_yields[2]),
                loss_residuals=[],
                duration_seconds=3600,
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=REG_VERSION,
                cost_metadata={},
                quality_effects=t2_effects or {},
                regulatory_requirements={},
                eligible_capability_ids=["c2"],
                eligible_location_ids=[loc],
                status="ACTIVE",
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )


def _load2(engine):
    from crr.routing_api import (
        _domain_capability,
        _domain_demand,
        _domain_state,
        _domain_transformation,
    )

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        src = _domain_state(
            session.scalar(select(ResourceState).where(ResourceState.id == "rst_a"))
        )
        dem = _domain_demand(
            session.scalar(select(__import__("crr.demand_model", fromlist=["Demand"]).Demand))
        )
        caps = {
            c.id: c
            for c in (_domain_capability(r) for r in session.scalars(select(Capability)).all())
        }
        trans = {
            t.id: t
            for t in (
                _domain_transformation(r) for r in session.scalars(select(Transformation)).all()
            )
        }
    return src, dem, caps, trans


def test_cp05_state_type_match_but_quality_unresolved_is_rejected():
    """CP05: MID matches MID, but t2 requires key 'mfi' that t1 does not establish
    -> INFEASIBLE with INTERMEDIATE_QUALITY_UNRESOLVED (fail closed)."""
    client, token, engine = make_client("org_cp05", scopes=["assessments:compute"])
    seed_state(engine, "org_cp05", state_type="SRC", quantity="100.000")
    seed_demand(
        engine,
        "org_cp05",
        demand_id="dem_a",
        required_state="FIN",
        minimum="10",
        target="20",
        maximum="60",
        pricing=PRICED,
    )
    _chain(engine, "org_cp05", t2_in_keys=["mfi"])
    src, dem, caps, trans = _load2(engine)
    route = evaluate_depth_two_route(
        source=src,
        demand=dem,
        first=trans["t1"],
        first_capability=caps["c1"],
        second=trans["t2"],
        second_capability=caps["c2"],
        available=Quantity(Decimal("100"), "t", REG_VERSION),
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    assert route.status.value == "INFEASIBLE"
    assert "INTERMEDIATE_QUALITY_UNRESOLVED" in {r.code for r in route.rejections}


def test_cp05_established_key_makes_route_feasible():
    client, token, engine = make_client("org_cp05b", scopes=["assessments:compute"])
    seed_state(engine, "org_cp05b", state_type="SRC", quantity="100.000")
    seed_demand(
        engine,
        "org_cp05b",
        demand_id="dem_a",
        required_state="FIN",
        minimum="10",
        target="20",
        maximum="60",
        pricing=PRICED,
    )
    _chain(engine, "org_cp05b", t2_in_keys=["mfi"], t1_out_keys=["mfi"])
    src, dem, caps, trans = _load2(engine)
    route = evaluate_depth_two_route(
        source=src,
        demand=dem,
        first=trans["t1"],
        first_capability=caps["c1"],
        second=trans["t2"],
        second_capability=caps["c2"],
        available=Quantity(Decimal("100"), "t", REG_VERSION),
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    assert route.status.value == "FEASIBLE", [r.code for r in route.rejections]


def test_cp06_min_yield_differs_from_target_and_step_capacities_differ():
    """CP06: guaranteed output uses yield_MIN (0.7*0.6=0.42 -> 42 t for 100 t),
    never the target; a 50 t second-step capacity rejects a route whose
    intermediate (80 t) exceeds it."""
    client, token, engine = make_client("org_cp06", scopes=["assessments:compute"])
    seed_state(engine, "org_cp06", state_type="SRC", quantity="100.000")
    seed_demand(
        engine,
        "org_cp06",
        demand_id="dem_a",
        required_state="FIN",
        minimum="40",
        target="42",
        maximum="60",
        pricing=PRICED,
    )
    _chain(
        engine,
        "org_cp06",
        t1_yields=("0.70", "0.80", "0.90"),
        t2_yields=("0.60", "0.75", "0.85"),
        cap2="50",
    )
    src, dem, caps, trans = _load2(engine)
    route = evaluate_depth_two_route(
        source=src,
        demand=dem,
        first=trans["t1"],
        first_capability=caps["c1"],
        second=trans["t2"],
        second_capability=caps["c2"],
        available=Quantity(Decimal("100"), "t", REG_VERSION),
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    # guaranteed = 100*0.7*0.6 = 42 >= min 40, but intermediate 70 (min-yield) or
    # target-path mid 80 exceeds cap2 50 -> CAPACITY_INSUFFICIENT on step 2
    assert route.status.value == "INFEASIBLE"
    assert "CAPACITY_INSUFFICIENT" in {r.code for r in route.rejections}


def test_cp06_minimum_batch_on_second_step_rejects():
    client, token, engine = make_client("org_cp06b", scopes=["assessments:compute"])
    seed_state(engine, "org_cp06b", state_type="SRC", quantity="100.000")
    seed_demand(
        engine,
        "org_cp06b",
        demand_id="dem_a",
        required_state="FIN",
        minimum="10",
        target="20",
        maximum="60",
        pricing=PRICED,
    )
    _chain(engine, "org_cp06b", cap2="200", batch2="100")  # mid is only 80 t < 100 batch
    src, dem, caps, trans = _load2(engine)
    route = evaluate_depth_two_route(
        source=src,
        demand=dem,
        first=trans["t1"],
        first_capability=caps["c1"],
        second=trans["t2"],
        second_capability=caps["c2"],
        available=Quantity(Decimal("100"), "t", REG_VERSION),
        unit_registry=REGISTRY,
        start_at=NOW,
    )
    assert route.status.value == "INFEASIBLE"
    assert "CAPACITY_INSUFFICIENT" in {r.code for r in route.rejections}
