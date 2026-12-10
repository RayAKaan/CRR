"""MVP-7 assessment engine domain tests: availability, discovery, economics, blockers."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction

import pytest

from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    EconomicsStatus,
    FixedCost,
    PerUnitCost,
    assess_demand_first,
    assess_resource_first,
    available_quantity,
)
from crr.domain.capability import Capability, CapabilityStatus
from crr.domain.demand import Demand, DemandStatus
from crr.domain.economics import Money
from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity
from crr.domain.reservation import Reservation, ReservationStatus
from crr.domain.resource_state import ResourceState
from crr.domain.routing import RouteStatus
from crr.domain.transformation import Transformation, TransformationStatus
from crr.unit_registry import load_unit_registry

REGISTRY = load_unit_registry()
NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=6)


def qty(value: str, unit: str = "t") -> Quantity:
    return Quantity(Decimal(value), unit, REGISTRY.version)


def state(
    state_id: str = "rst_1",
    state_type: str = "HDPE_OFFCUT",
    quantity: str = "100.000",
    unit: str = "t",
    org: str = "org_a",
    version: int = 1,
    quality: dict | None = None,
) -> ResourceState:
    return ResourceState(
        id=state_id,
        resource_id=f"res_{state_id}",
        organization_id=org,
        version=version,
        state_type=state_type,
        quantity=qty(quantity, unit),
        location_id="loc_1",
        effective_at=NOW,
        recorded_at=NOW,
        created_by="act_a",
        provenance={"source_type": "TEST"},
        quality=quality or {},
        physical_properties={},
        predecessor_state_ids=(),
    )


def demand(
    demand_id: str = "dem_1",
    required_state: str = "HDPE_OFFCUT",
    minimum: str = "10.000",
    target: str = "20.000",
    maximum: str = "30.000",
    unit: str = "t",
    org: str = "org_a",
    status: DemandStatus = DemandStatus.ACTIVE,
    pricing: dict | None = None,
    quality_requirements: dict | None = None,
) -> Demand:
    return Demand(
        id=demand_id,
        organization_id=org,
        required_state=required_state,
        quantity_min=qty(minimum, unit),
        quantity_target=qty(target, unit),
        quantity_max=qty(maximum, unit),
        remaining_quantity=qty(target, unit),
        status=status,
        location_constraints={},
        timing_start=NOW - timedelta(hours=1),
        timing_end=LATER,
        quality_requirements=quality_requirements or {},
        pricing_constraints=pricing if pricing is not None else {},
        certifications=(),
        regulatory_constraints={},
        substitutions=(),
        recurrence={},
        version=1,
        created_by="act_a",
        provenance={"source_type": "TEST"},
        created_at=NOW,
        updated_at=NOW,
    )


def capability(
    capability_id: str = "cap_1",
    transformation_ids: tuple[str, ...] = ("tr_1",),
    capacity: str = "200",
    unit: str = "t",
    processing_cost: dict | None = None,
    org: str = "org_a",
) -> Capability:
    return Capability(
        id=capability_id,
        organization_id=org,
        accepted_inputs=({"state_type": "HDPE_OFFCUT"},),
        output_specifications={"state_type": "HDPE_PELLET"},
        transformation_ids=transformation_ids,
        capacity=qty(capacity, unit),
        minimum_batch=None,
        location_id="loc_1",
        operating_window_start=NOW - timedelta(hours=2),
        operating_window_end=LATER + timedelta(hours=2),
        processing_cost=(
            processing_cost
            if processing_cost is not None
            else {"per_input_unit": {"value": "50", "currency": "SAR"}}
        ),
        certifications=(),
        regulatory_constraints={},
        status=CapabilityStatus.ACTIVE,
        version=1,
        created_by="act_a",
        provenance={"source_type": "TEST"},
        created_at=NOW,
        updated_at=NOW,
    )


def transformation(
    transformation_id: str = "tr_1",
    input_state: str = "HDPE_OFFCUT",
    output_state: str = "HDPE_PELLET",
    yield_target: str = "0.80",
    yield_min: str = "0.70",
    yield_max: str = "0.90",
    eligible_capability_ids: tuple[str, ...] = ("cap_1",),
    org: str = "org_a",
) -> Transformation:
    return Transformation(
        id=transformation_id,
        organization_id=org,
        input_specifications=({"state_type": input_state},),
        output_specifications=({"state_type": output_state},),
        yield_min=Decimal(yield_min),
        yield_target=Decimal(yield_target),
        yield_max=Decimal(yield_max),
        loss_residuals=(),
        duration_seconds=3600,
        capacity=qty("200"),
        cost_metadata={},
        quality_effects={},
        regulatory_requirements={},
        eligible_capability_ids=eligible_capability_ids,
        eligible_location_ids=("loc_1",),
        status=TransformationStatus.ACTIVE,
        version=1,
        created_by="act_a",
        provenance={"source_type": "TEST"},
        created_at=NOW,
        updated_at=NOW,
    )


def reservation(
    reservation_id: str = "rsv_1",
    state_id: str = "rst_1",
    value: str = "30.000",
    unit: str = "t",
    status: ReservationStatus = ReservationStatus.ACTIVE,
    expires_at: datetime = LATER,
) -> Reservation:
    return Reservation(
        id=reservation_id,
        organization_id="org_a",
        agreement_id="agr_test",
        resource_id="res_rst_1",
        resource_state_id=state_id,
        resource_version=1,
        quantity=qty(value, unit),
        status=status,
        expires_at=expires_at,
        version=1,
        created_by="act_a",
        created_at=NOW - timedelta(hours=1),
        updated_at=NOW - timedelta(hours=1),
        provenance={"source_type": "TEST"},
    )


def buyer_economics(
    transport: str = "5",
    perspective: EconomicPerspectiveChoice = EconomicPerspectiveChoice.BUYER,
) -> EconomicAssumptions:
    return EconomicAssumptions(
        currency="SAR",
        perspective=perspective,
        transport_cost_per_unit=PerUnitCost(Decimal(transport), "SAR", "t"),
        fixed_costs=(FixedCost("testing", Money(Decimal("100"), "SAR")),),
    )


PRICED = {"price_per_unit": {"value": "100", "currency": "SAR"}}


# --- Checkpoint 02: availability -------------------------------------------------


def test_available_quantity_full_partial_and_fully_allocated() -> None:
    base = state()
    assert available_quantity(state=base, reservations=[], now=NOW) == qty("100.000")
    partial = available_quantity(state=base, reservations=[reservation(value="30.000")], now=NOW)
    assert partial == qty("70.000")
    full = available_quantity(state=base, reservations=[reservation(value="100.000")], now=NOW)
    assert full == qty("0")


def test_available_quantity_ignores_expired_and_released_holds() -> None:
    base = state()
    expired = reservation(status=ReservationStatus.ACTIVE, expires_at=NOW - timedelta(minutes=1))
    released = reservation(reservation_id="rsv_2", status=ReservationStatus.RELEASED)
    assert available_quantity(state=base, reservations=[expired, released], now=NOW) == qty(
        "100.000"
    )


def test_available_quantity_mixed_unit_hold_fails_closed() -> None:
    # The authoritative hold ledger uses the source canonical unit; a mismatched
    # hold must never be silently converted or ignored.
    base = state(quantity="2.500", unit="t")
    hold_kg = reservation(value="500000", unit="kg")
    with pytest.raises(DomainError):
        available_quantity(state=base, reservations=[hold_kg], now=NOW)


def test_unreliable_availability_yields_explicit_blocker_not_zero_supply() -> None:
    source = state(quantity="2.500", unit="t")
    demands = [demand("dem_1", pricing=PRICED)]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[reservation(value="500000", unit="kg")],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    assert result.candidates == ()
    assert result.available_quantity is None
    assert result.blockers[0].category == "AVAILABILITY_UNKNOWN"


# --- Checkpoints 03/04: discovery --------------------------------------------------


def test_resource_first_discovers_direct_and_transformation_routes() -> None:
    source = state()
    demands = [
        demand("dem_direct", required_state="HDPE_OFFCUT", pricing=PRICED),
        demand("dem_pellet", required_state="HDPE_PELLET", pricing=PRICED),
        demand("dem_other", required_state="ALUMINUM_SCRAP", pricing=PRICED),
    ]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[capability()],
        transformations=[transformation()],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    kinds = {
        (c.route_kind, c.candidate.target_demand_id): c.candidate.status for c in result.candidates
    }
    assert kinds[("DIRECT", "dem_direct")] is RouteStatus.FEASIBLE
    assert kinds[("DIRECT", "dem_other")] is RouteStatus.INFEASIBLE  # STATE_MISMATCH
    assert kinds[("TRANSFORMATION", "dem_pellet")] is RouteStatus.FEASIBLE
    assert result.available_quantity == qty("100.000")
    assert result.evaluated_at == NOW
    assert result.truncated is False


def test_resource_first_respects_partial_availability() -> None:
    source = state(quantity="25.000")
    demands = [demand("dem_1", minimum="30.000", target="30.000", maximum="30.000", pricing=PRICED)]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[reservation(value="0.000".replace("0.000", "10.000"))],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    assert result.available_quantity == qty("15.000")
    (candidate,) = result.candidates
    assert candidate.candidate.status is RouteStatus.INFEASIBLE
    blocker = result.blockers[0]
    assert blocker.category == "QUANTITY_SHORTFALL"
    assert blocker.quantified_requirement == "quantity shortfall: 15 t"


def test_demand_first_discovers_multiple_sources_and_stays_consistent() -> None:
    target = demand("dem_pellet", required_state="HDPE_PELLET", pricing=PRICED)
    sources = [
        (state("rst_a", quantity="100.000"), []),
        (state("rst_b", quantity="5.000"), []),  # below transformation min output
        (state("rst_c", state_type="ALUMINUM_SCRAP", quantity="100.000"), []),
    ]
    result = assess_demand_first(
        demand=target,
        sources=sources,
        capabilities=[capability()],
        transformations=[transformation()],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    by_source: dict[str, list] = {}
    for c in result.candidates:
        by_source.setdefault(c.candidate.source_resource_state_id, []).append(c.candidate.status)
    assert RouteStatus.FEASIBLE in by_source["rst_a"]
    assert all(s is RouteStatus.INFEASIBLE for s in by_source["rst_b"])
    assert all(s is RouteStatus.INFEASIBLE for s in by_source["rst_c"])  # input state mismatch
    # Consistency: the same pair evaluated resource-first gives the same verdict.
    reverse = assess_resource_first(
        source=state("rst_a", quantity="100.000"),
        demands=[target],
        capabilities=[capability()],
        transformations=[transformation()],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    reverse_trans = next(c for c in reverse.candidates if c.route_kind == "TRANSFORMATION")
    demand_trans = next(c for c in result.candidates if c.route_kind == "TRANSFORMATION")
    assert reverse_trans.candidate.status is RouteStatus.FEASIBLE
    assert demand_trans.candidate.status is RouteStatus.FEASIBLE
    assert reverse_trans.candidate.id == demand_trans.candidate.id


def test_fully_allocated_source_is_not_offered_as_supply() -> None:
    target = demand("dem_1", required_state="HDPE_OFFCUT", pricing=PRICED)
    sources = [(state("rst_a", quantity="10.000"), [reservation(value="10.000")])]
    result = assess_demand_first(
        demand=target,
        sources=sources,
        capabilities=[],
        transformations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status is RouteStatus.INFEASIBLE
    assert candidate.available_quantity == qty("0")
    assert result.blockers[0].category == "QUANTITY_SHORTFALL"


def test_expired_demand_is_rejected_and_categorized() -> None:
    source = state()
    demands = [demand("dem_1", status=DemandStatus.EXPIRED)]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    assert result.candidates[0].candidate.status is RouteStatus.INFEASIBLE
    assert result.blockers[0].category == "EXPIRED_OR_INACTIVE_DEMAND"


def test_search_truncation_is_visible_and_bounded() -> None:
    source = state()
    demands = [demand(f"dem_{i:02d}", pricing=PRICED) for i in range(10)]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[capability()],
        transformations=[transformation()],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(max_evaluated_routes=3, max_demands=10),
        economics=None,
        now=NOW,
    )
    assert result.truncated is True
    assert result.evaluated_routes == 3
    assert result.provenance["truncated"] is True


def test_cross_tenant_records_are_never_evaluated() -> None:
    source = state(org="org_a")
    demands = [demand("dem_x", org="org_b", pricing=PRICED)]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=None,
        now=NOW,
    )
    assert result.candidates == ()
    assert result.provenance["scanned_demands"] == 0


def test_mandatory_unknown_quality_blocks_ranking_but_not_feasibility() -> None:
    source = state(quality={"melt_flow_index": "0.8"})
    demands = [
        demand(
            "dem_1",
            pricing=PRICED,
            quality_requirements={"required_keys": ["melt_flow_index", "density_certificate"]},
        )
    ]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status is RouteStatus.FEASIBLE
    assert candidate.mandatory_unknowns and "density_certificate" in candidate.mandatory_unknowns[0]
    assert result.ranking == ()
    assert candidate.candidate.id in result.excluded_candidate_ids


# --- Checkpoint 06: economics -----------------------------------------------------


def test_economics_direct_cheaper_than_transformed_and_yield_matters() -> None:
    source = state()
    demands = [
        demand("dem_direct", required_state="HDPE_OFFCUT", pricing=PRICED),
        demand("dem_pellet", required_state="HDPE_PELLET", pricing=PRICED),
    ]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[capability()],
        transformations=[
            transformation("tr_good", yield_target="0.80"),
            transformation("tr_poor", yield_target="0.50", yield_min="0.40", yield_max="0.60"),
        ],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(transport="5"),
        now=NOW,
    )
    direct = next(
        c
        for c in result.candidates
        if c.route_kind == "DIRECT" and c.candidate.target_demand_id == "dem_direct"
    )
    # direct: 20 t * 100 SAR/t material + 20 t * 5 transport + 100 fixed = 2200 SAR
    assert direct.economics is not None
    assert direct.economics.status is EconomicsStatus.COMPARABLE
    assert direct.economics.total is not None
    assert direct.economics.total.amount == Decimal("2200")
    good = next(c for c in result.candidates if c.candidate.legs[0].object_id == "tr_good")
    # transformation: input = 20 / 0.8 = 25 t; material 2000 + processing 25*50=1250
    # + transport 25*5=125 + fixed 100 = 3475 SAR
    assert good.economics is not None
    assert good.economics.total.amount == Decimal("3475")
    poor = next(c for c in result.candidates if c.candidate.legs[0].object_id == "tr_poor")
    assert poor.economics.total.amount == Decimal("4300")  # input 40 t: 2000+2000+200+100
    # Ranking: buyer minimizes delivered cost per output unit; direct first.
    assert [r.candidate_id for r in result.ranking][0] == direct.candidate.id
    assert result.ranking[0].rank == 1


def test_cheaper_acquisition_price_can_still_lose_on_delivered_cost() -> None:
    source = state()
    demands = [
        demand("dem_direct", required_state="HDPE_OFFCUT", pricing=PRICED),
        demand(
            "dem_pellet",
            required_state="HDPE_PELLET",
            pricing={"price_per_unit": {"value": "90", "currency": "SAR"}},
        ),
    ]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[capability()],
        transformations=[transformation()],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    direct = next(c for c in result.candidates if c.route_kind == "DIRECT")
    transformed = next(c for c in result.candidates if c.route_kind == "TRANSFORMATION")
    # Pellet acquisition is cheaper per unit (90 < 100) but delivered cost is higher.
    assert transformed.economics.total.amount > direct.economics.total.amount
    assert result.ranking[0].candidate_id == direct.candidate.id


def test_missing_price_makes_economics_unknown_not_zero() -> None:
    source = state()
    demands = [demand("dem_1", pricing={})]  # no price_per_unit
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status is RouteStatus.FEASIBLE  # physical feasibility intact
    assert candidate.economics is not None
    assert candidate.economics.status is EconomicsStatus.UNKNOWN
    assert any("material_price" in item for item in candidate.economics.missing)
    assert result.ranking == ()


def test_missing_transport_is_disclosed_not_zero() -> None:
    source = state()
    demands = [demand("dem_1", pricing=PRICED)]
    economics = EconomicAssumptions(currency="SAR", perspective=EconomicPerspectiveChoice.BUYER)
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=economics,
        now=NOW,
    )
    (candidate,) = result.candidates
    # Regression test for confirmed defect (§9.1 MD008-E): an applicable-but-omitted
    # cost must yield PARTIAL, never COMPARABLE, and the candidate must not be ranked.
    assert candidate.economics.status is EconomicsStatus.PARTIAL
    assert "transport (applicable, not supplied)" in candidate.economics.not_included
    assert "fixed_costs (applicable, not supplied)" in candidate.economics.not_included
    assert candidate.economics.total.amount == Decimal("2000")  # material only
    assert candidate.rank is None
    assert result.ranking == ()


def test_currency_mismatch_is_incomparable() -> None:
    source = state()
    demands = [demand("dem_1", pricing={"price_per_unit": {"value": "100", "currency": "USD"}})]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.economics.status is EconomicsStatus.INCOMPARABLE
    assert result.ranking == ()


def test_supplier_perspective_ranks_by_net_recovery_descending() -> None:
    source = state()
    demands = [
        demand("dem_a", required_state="HDPE_OFFCUT", pricing=PRICED),
        demand(
            "dem_b",
            required_state="HDPE_OFFCUT",
            pricing={"price_per_unit": {"value": "300", "currency": "SAR"}},
        ),
    ]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(perspective=EconomicPerspectiveChoice.SUPPLIER),
        now=NOW,
    )
    assert len(result.ranking) == 2
    assert result.ranking[0].per_output_unit > result.ranking[1].per_output_unit
    assert "dem_b" in result.ranking[0].candidate_id


def test_economics_never_overrides_physical_rejection() -> None:
    source = state(quantity="5.000")  # below demand minimum
    demands = [demand("dem_1", minimum="10.000", target="20.000", maximum="30.000", pricing=PRICED)]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status is RouteStatus.INFEASIBLE
    assert result.ranking == ()
    assert result.blockers[0].category == "QUANTITY_SHORTFALL"


def test_mixed_unit_economics_use_exact_conversion() -> None:
    source = state(quantity="100.000", unit="t")
    demands = [
        demand(
            "dem_1",
            unit="kg",
            minimum="10000",
            target="20000",
            maximum="30000",
            pricing={"price_per_unit": {"value": "0.1", "currency": "SAR"}},
        )
    ]
    economics = EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.BUYER,
        transport_cost_per_unit=PerUnitCost(Decimal("0.005"), "SAR", "kg"),
    )
    # Transport unit (kg) does not match source unit (t) -> disclosed incomparable.
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=economics,
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.candidate.status is RouteStatus.FEASIBLE
    assert candidate.economics.status is EconomicsStatus.INCOMPARABLE


# --- Checkpoint 05: two material families, one core --------------------------------


def test_hdpe_and_aluminum_families_share_one_core() -> None:
    hdpe_source = state("rst_hdpe", state_type="HDPE_OFFCUT", quantity="100.000")
    alu_source = state("rst_alu", state_type="ALUMINUM_SCRAP", quantity="50.000")
    demands = [
        demand("dem_hdpe", required_state="HDPE_OFFCUT", pricing=PRICED),
        demand("dem_alu", required_state="ALUMINUM_SCRAP", pricing=PRICED),
    ]
    alu_transformation = transformation(
        "tr_alu",
        input_state="ALUMINUM_SCRAP",
        output_state="ALU_INGOT",
        yield_target="0.90",
        eligible_capability_ids=("cap_alu",),
    )
    alu_capability = capability(
        "cap_alu",
        transformation_ids=("tr_alu",),
        processing_cost={"per_input_unit": {"value": "20", "currency": "SAR"}},
    )
    caps = [capability(), alu_capability]
    trans = [transformation(), alu_transformation]

    hdpe_result = assess_resource_first(
        source=hdpe_source,
        demands=demands,
        capabilities=caps,
        transformations=trans,
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    alu_result = assess_resource_first(
        source=alu_source,
        demands=demands,
        capabilities=caps,
        transformations=trans,
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    hdpe_kinds = {
        (c.route_kind, c.candidate.target_demand_id): c.candidate.status
        for c in hdpe_result.candidates
    }
    alu_kinds = {
        (c.route_kind, c.candidate.target_demand_id): c.candidate.status
        for c in alu_result.candidates
    }
    assert ("DIRECT", "dem_hdpe") in hdpe_kinds
    assert hdpe_kinds[("TRANSFORMATION", "dem_alu")] is RouteStatus.INFEASIBLE
    assert ("DIRECT", "dem_alu") in alu_kinds
    # HDPE transformation exists; aluminum has its own transformation route only via cap_alu.
    assert any(c.route_kind == "TRANSFORMATION" for c in hdpe_result.candidates)
    assert all(
        c.candidate.status is RouteStatus.FEASIBLE or c.blockers for c in alu_result.candidates
    )


def test_limits_validation_rejects_out_of_range() -> None:
    with pytest.raises(DomainError):
        AssessmentLimits(max_evaluated_routes=0)
    with pytest.raises(DomainError):
        AssessmentLimits(max_returned=10001)


# --- MD008-E regression tests: confirmed defects only ------------------------------


def test_declared_not_applicable_omission_stays_comparable_and_ranked() -> None:
    """§9.1: an explicitly justified omission is disclosed, not penalized as PARTIAL."""
    source = state()
    demands = [demand("dem_1", pricing=PRICED)]
    economics = EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.BUYER,
        transport_applicable=False,  # e.g. same-site pickup agreed out of band
        fixed_costs_applicable=False,
    )
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=economics,
        now=NOW,
    )
    (candidate,) = result.candidates
    assert candidate.economics.status is EconomicsStatus.COMPARABLE
    assert "transport (declared not applicable)" in candidate.economics.not_included
    assert "fixed_costs (declared not applicable)" in candidate.economics.not_included
    assert candidate.rank == 1
    assert len(result.ranking) == 1


def test_supplied_transport_with_not_applicable_flag_is_rejected() -> None:
    """A supplied cost is applicable by definition; contradictory input must fail closed."""
    with pytest.raises(DomainError):
        EconomicAssumptions(
            currency="SAR",
            perspective=EconomicPerspectiveChoice.BUYER,
            transport_cost_per_unit=PerUnitCost(Decimal("5"), "SAR", "t"),
            transport_applicable=False,
        )


def test_partial_economics_discloses_partial_total_and_stays_unranked() -> None:
    """§9.1: transport supplied but applicable fixed costs omitted -> PARTIAL, unranked."""
    source = state()
    demands = [demand("dem_1", pricing=PRICED)]
    economics = EconomicAssumptions(
        currency="SAR",
        perspective=EconomicPerspectiveChoice.BUYER,
        transport_cost_per_unit=PerUnitCost(Decimal("5"), "SAR", "t"),
        # fixed_costs applicable (default) but not supplied
    )
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[],
        transformations=[],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=economics,
        now=NOW,
    )
    (candidate,) = result.candidates
    eco = candidate.economics
    assert eco.status is EconomicsStatus.PARTIAL
    assert eco.total is not None
    # material 20 t * 100 SAR/t + transport 20 t * 5 SAR/t = 2100 SAR (partial)
    assert eco.total.amount == Decimal("2100")
    assert eco.per_output_unit == Fraction(2100, 20)
    assert candidate.rank is None
    assert result.ranking == ()
    assert candidate.candidate.id in result.excluded_candidate_ids


def test_transformation_route_mandatory_unknowns_block_ranking() -> None:
    """§9.4 defect fix: mandatory unknowns previously applied to DIRECT routes only;
    TRANSFORMATION routes must be held to the same evidence standard."""
    source = state(quality={"melt_flow_index": "0.8"})
    demands = [
        demand(
            "dem_pellet",
            required_state="HDPE_PELLET",
            pricing=PRICED,
            quality_requirements={"required_keys": ["melt_flow_index", "density_certificate"]},
        )
    ]
    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=[capability()],
        transformations=[transformation()],
        reservations=[],
        unit_registry=REGISTRY,
        limits=AssessmentLimits(),
        economics=buyer_economics(),
        now=NOW,
    )
    candidates = [c for c in result.candidates if c.route_kind == "TRANSFORMATION"]
    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.candidate.status is RouteStatus.FEASIBLE
    assert candidate.mandatory_unknowns and "density_certificate" in candidate.mandatory_unknowns[0]
    assert candidate.rank is None
    assert result.ranking == ()
    assert candidate.candidate.id in result.excluded_candidate_ids
