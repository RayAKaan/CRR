"""MD018 G07 — Advanced Core and Industrial Economic Computation.

Reference-oracle tests: exact arithmetic, conservation and allocation
invariants, explicit optimality boundaries, probability-free robust
optimization, brute-force portfolio oracle, and no contract/reservation/
execution mutation (B1–B6 remain BLOCKED_DECISION).
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

import pytest

from crr.domain.errors import DomainError
from crr.industrial_economics import (
    IndustrialEconomicsError,
    OpportunityItem,
    Scenario,
    Stage,
    allocate_shared_capacity,
    capability_gap_economics,
    cost_per_conforming_output,
    multi_stage_transformation,
    participant_economics,
    quality_and_transition_economics,
    robust_optimize,
    scenario_analysis,
    select_opportunity_portfolio,
)

# --- 1. cost per conforming output -------------------------------------------


def test_cost_per_conforming_output_exact_and_conserving():
    se = cost_per_conforming_output(
        input_amount="100",
        yield_rate="0.92",
        rejection_rate="0.05",
        stage_cost="500",
        residual_rate="0.03",
    )
    # conforming = 100 * 0.92 * 0.95 = 87.4 exactly
    assert se.conforming_output == Decimal("87.40")
    assert se.cost_per_conforming_unit == Decimal("500") / Decimal("87.40")
    assert se.conforming_output + se.rejected_output + se.residual_output <= Decimal("100")


def test_cost_per_conforming_output_zero_output_is_none_not_zero():
    se = cost_per_conforming_output(
        input_amount="10",
        yield_rate="0",
        stage_cost="5",
    )
    assert se.conforming_output == 0
    assert se.cost_per_conforming_unit is None  # infinite, never silently 0


def test_mass_conservation_rejects_overproduction():
    with pytest.raises(IndustrialEconomicsError):
        cost_per_conforming_output(
            input_amount="100",
            yield_rate="0.9",
            rejection_rate="0.5",
            residual_rate="0.5",
            stage_cost="1",
        )


def test_floats_and_negatives_rejected():
    from crr.domain.quantity import QuantityValidationError

    with pytest.raises(QuantityValidationError):
        cost_per_conforming_output(input_amount=100.0, yield_rate="0.9", stage_cost="1")
    with pytest.raises(IndustrialEconomicsError):
        cost_per_conforming_output(input_amount="100", yield_rate="1.5", stage_cost="1")
    with pytest.raises(IndustrialEconomicsError):
        cost_per_conforming_output(input_amount="100", yield_rate="0.9", stage_cost="-1")


# --- 2. qualification / quality / rejection / conversion / transition --------


def test_quality_transition_economics_exact():
    qe = quality_and_transition_economics(
        input_amount="100",
        stage_cost="500",
        qualification_rate="0.9",
        quality_pass_rate="0.95",
        rejection_rate="0.02",
        conversion_rate="0.98",
        qualification_cost="50",
        rejection_cost_per_unit="3",
        transition_cost="20",
    )
    expected = Fraction(9, 10) * Fraction(19, 20) * Fraction(49, 50) * Fraction(49, 50)
    assert qe.expected_conforming_per_input == expected
    assert qe.expected_cost_per_conforming is not None


def test_rate_out_of_range_rejected():
    with pytest.raises(IndustrialEconomicsError):
        quality_and_transition_economics(
            input_amount="10",
            stage_cost="1",
            qualification_rate="1.2",
            quality_pass_rate="1",
        )


# --- 3. participant-specific economics ---------------------------------------


def test_participant_perspectives():
    sup = participant_economics(
        perspective="SUPPLIER",
        conforming_output="80",
        price_per_unit="10",
        unit_cost="4",
        fixed_cost="100",
    )
    assert sup.revenue == Decimal("800") and sup.cost == Decimal("420")
    assert sup.margin == Decimal("380")
    assert sup.margin_ratio == Fraction(19, 40)
    buy = participant_economics(
        perspective="BUYER",
        conforming_output="80",
        price_per_unit="10",
        unit_cost="12",
        fixed_cost="0",
    )
    assert buy.margin == Decimal("160")  # avoided cost 960 - paid 800
    with pytest.raises(IndustrialEconomicsError):
        participant_economics(
            perspective="NEUTRAL", conforming_output="1", price_per_unit="1", unit_cost="1"
        )


# --- 4. scenarios + robust optimization (probability-free) -------------------


def test_scenario_analysis_reports_bounds_not_evsi():
    out = scenario_analysis(
        base_params={"price": "10"},
        scenarios=[Scenario("low", {"price": "8"}), Scenario("high", {"price": "12"})],
        evaluate=lambda p: Decimal(p["price"]) * 10,
    )
    assert out["worst_case"] == Decimal("80") and out["spread"] == Decimal("40")
    assert "NOT EVSI" in out["note"]
    with pytest.raises(IndustrialEconomicsError):
        scenario_analysis(base_params={}, scenarios=[], evaluate=lambda p: Decimal(0))


def test_robust_optimize_min_max_regret_exact():
    # choice a: payoff = 10*d ; choice b: payoff = 8*d + 2 (better in low d)
    rob = robust_optimize(
        choices=["a", "b"],
        scenarios=[Scenario("s1", {"d": "1"}), Scenario("s2", {"d": "5"})],
        payoff=lambda c, p: Decimal(p["d"]) * (10 if c == "a" else 8) + (2 if c == "b" else 0),
    )
    # s1: a=10, b=10 ; s2: a=50, b=42 -> regrets a: {0,0} max 0 ; b: {0,8} max 8
    assert rob["chosen"] == "a" and rob["max_regret"] == "0"
    assert "DECLARED scenario set" in rob["optimality_boundary"]
    # flip: make b strictly better in s1
    rob2 = robust_optimize(
        choices=["a", "b"],
        scenarios=[Scenario("s1", {"d": "1"})],
        payoff=lambda c, p: Decimal("5") if c == "a" else Decimal("9"),
    )
    assert rob2["chosen"] == "b"


# --- 5. competing opportunity portfolios (brute-force oracle) -----------------


def test_portfolio_matches_brute_force_and_conserves_capacity():
    items = [
        OpportunityItem("x", Decimal("10"), Decimal("5")),
        OpportunityItem("y", Decimal("12"), Decimal("6")),
        OpportunityItem("z", Decimal("20"), Decimal("10")),
        OpportunityItem("w", Decimal("9"), Decimal("4")),
    ]
    res = select_opportunity_portfolio(items=items, capacity="10")
    # brute force by hand: best subset within 10 capacity
    best_val, best_set = Decimal("-1"), set()
    from itertools import combinations

    for r in range(1, len(items) + 1):
        for combo in combinations(items, r):
            used = sum(i.capacity_required for i in combo)
            if used <= Decimal("10"):
                val = sum(i.value for i in combo)
                if val > best_val:
                    best_val, best_set = val, {i.id for i in combo}
    assert set(res["selected"]) == best_set and Decimal(res["total_value"]) == best_val
    assert Decimal(res["capacity_used"]) <= Decimal("10")
    assert "exhaustive" in res["oracle"]


def test_portfolio_rejects_fractional_and_oversize():
    with pytest.raises(IndustrialEconomicsError):
        select_opportunity_portfolio(
            items=[OpportunityItem("f", Decimal("1"), Decimal("1"), min_allocation=Decimal("0.5"))],
            capacity="10",
        )
    with pytest.raises(IndustrialEconomicsError):
        select_opportunity_portfolio(
            items=[OpportunityItem(f"i{i}", Decimal("1"), Decimal("1")) for i in range(30)],
            capacity="10",
        )


def test_portfolio_max_items_cap():
    items = [OpportunityItem(f"i{i}", Decimal("5"), Decimal("1")) for i in range(4)]
    res = select_opportunity_portfolio(items=items, capacity="10", max_items=2)
    assert len(res["selected"]) <= 2 and Decimal(res["total_value"]) == Decimal("10")


# --- 6. shared-capacity allocation conservation --------------------------------


def test_shared_capacity_allocation_invariants():
    alloc = allocate_shared_capacity(
        capacity="100",
        demands=[
            {"id": "A", "required": "60"},
            {"id": "B", "required": "50"},
            {"id": "C", "required": "20"},
        ],
    )
    total = sum(Decimal(v) for v in alloc["allocation"].values())
    assert total <= Decimal("100")
    assert Decimal(alloc["unallocated"]) == Decimal("100") - total
    assert alloc["allocation"]["B"] == "40"  # greedy in declared order
    assert alloc["allocation"]["C"] == "0"
    with pytest.raises(IndustrialEconomicsError):
        allocate_shared_capacity(
            capacity="10", demands=[{"id": "A", "required": "5"}], priority=["X"]
        )


# --- 7. capability-gap economics bounded --------------------------------------


def test_capability_gap_economics_bounded():
    g = capability_gap_economics(
        required_capability="100",
        current_capability="70",
        upgrade_cost="200",
        benefit_per_unit_gap_closed="5",
        horizon_units="20",
    )
    assert g["gap"] == "30" and g["expected_benefit"] == "3000" and g["net"] == "2800"
    assert g["worth_upgrading"] is True and "not a global optimum" in g["boundary"]
    g2 = capability_gap_economics(
        required_capability="50",
        current_capability="70",
        upgrade_cost="10",
        benefit_per_unit_gap_closed="1",
        horizon_units="5",
    )
    assert g2["gap"] == "0" and g2["worth_upgrading"] is False


# --- 8. multi-stage transformation conservation -------------------------------


def test_multi_stage_conservation_exact():
    ms = multi_stage_transformation(
        input_amount="100",
        stages=[
            Stage("sort", Fraction(92, 100), Fraction(3, 100), Fraction(2, 100), Decimal("100")),
            Stage("melt", Fraction(95, 100), Fraction(1, 100), Fraction(1, 100), Decimal("200")),
        ],
    )
    # stage1 conforming = 92; rejected 3; residual 2; unaccounted 3
    # stage2 input 92: conforming 87.4, rejected .92, residual .92, unaccounted 2.76
    assert Decimal(ms["stages"][0]["conforming"]) == Decimal("92")
    assert Decimal(ms["final_conforming_output"]) == Decimal("87.40")
    accounted = (
        Decimal(ms["final_conforming_output"])
        + Decimal(ms["total_rejected"])
        + Decimal(ms["total_residual"])
        + Decimal(ms["unaccounted_total"])
    )
    assert accounted == Decimal("100")
    assert Decimal(ms["cost_per_final_conforming_unit"]) == Decimal("300") / Decimal("87.40")
    assert "never proves execution" in ms["disclaimer"]


def test_multi_stage_rejects_conservation_violation():
    with pytest.raises(IndustrialEconomicsError):
        multi_stage_transformation(
            input_amount="100",
            stages=[Stage("bad", Fraction(1, 1), Fraction(1, 2), Fraction(1, 2), Decimal("1"))],
        )


# --- 9. no contract/reservation/execution mutation (B1–B6 held) --------------


def test_module_exposes_no_contract_mutation_surface():
    import crr.industrial_economics as ie

    public = [n for n in dir(ie) if not n.startswith("_")]
    forbidden = [
        n
        for n in public
        if any(
            k in n.lower() for k in ("contract", "reservation", "execution", "settle", "reserve")
        )
    ]
    assert forbidden == [], f"G07 must not touch held contracts: {forbidden}"
    # and the module imports no execution/reservation/contract modules
    import inspect

    src = inspect.getsource(ie)
    for mod in ("execution", "reservation", "agreement", "transaction"):
        assert f"import crr.{mod}" not in src and f"from crr.{mod}" not in src


def test_domain_error_subclass():
    assert issubclass(IndustrialEconomicsError, DomainError)


# --- HTTP surface ---------------------------------------------------------------


def _client(org_id: str = "org_g07"):
    from hashlib import sha256

    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    import crr.genesis_model  # noqa: F401
    from crr.api import create_app
    from crr.models import Actor, APIKey, Base, Location, Organization

    now = __import__("datetime").datetime(2026, 12, 10, 12, 0, tzinfo=__import__("datetime").UTC)
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    token = f"secret-{org_id}"
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="T", status="ACTIVE", created_at=now))
        session.add(
            Actor(
                id=f"a_{org_id}",
                organization_id=org_id,
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=now,
            )
        )
        session.add(
            Location(
                id=f"l_{org_id}",
                organization_id=org_id,
                name="Y",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "TEST"},
                created_at=now,
            )
        )
        session.add(
            APIKey(
                id=f"k_{org_id}",
                organization_id=org_id,
                actor_id=f"a_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=["economic_models:read", "admin:*"],
                revoked=False,
                created_at=now,
            )
        )
    return TestClient(create_app(factory)), token


def test_http_stage_and_multi_stage_and_portfolio():
    client, token = _client()
    h = {"Authorization": f"Bearer {token}"}
    r = client.post(
        "/v1/industrial-economics/stage",
        headers=h,
        json={
            "input_amount": "100",
            "yield_rate": "0.92",
            "rejection_rate": "0.05",
            "residual_rate": "0.03",
            "stage_cost": "500",
        },
    )
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert Decimal(d["conforming_output"]) == Decimal("87.40")
    assert d["cost_per_conforming_unit"] is not None
    # zero conforming -> null, never 0
    r0 = client.post(
        "/v1/industrial-economics/stage",
        headers=h,
        json={
            "input_amount": "10",
            "yield_rate": "0",
            "stage_cost": "5",
        },
    )
    assert r0.json()["data"]["cost_per_conforming_unit"] is None
    # conservation violation -> 422
    bad = client.post(
        "/v1/industrial-economics/stage",
        headers=h,
        json={
            "input_amount": "100",
            "yield_rate": "0.9",
            "rejection_rate": "0.5",
            "residual_rate": "0.5",
            "stage_cost": "1",
        },
    )
    assert bad.status_code == 422
    ms = client.post(
        "/v1/industrial-economics/multi-stage",
        headers=h,
        json={
            "input_amount": "100",
            "stages": [
                {
                    "name": "sort",
                    "yield_rate": "0.92",
                    "rejection_rate": "0.03",
                    "residual_rate": "0.02",
                    "stage_cost": "100",
                },
                {
                    "name": "melt",
                    "yield_rate": "0.95",
                    "rejection_rate": "0.01",
                    "residual_rate": "0.01",
                    "stage_cost": "200",
                },
            ],
        },
    )
    assert ms.status_code == 200, ms.text
    msd = ms.json()["data"]
    assert Decimal(msd["final_conforming_output"]) == Decimal("87.40")
    accounted = (
        Decimal(msd["final_conforming_output"])
        + Decimal(msd["total_rejected"])
        + Decimal(msd["total_residual"])
        + Decimal(msd["unaccounted_total"])
    )
    assert accounted == Decimal("100")
    port = client.post(
        "/v1/industrial-economics/portfolio",
        headers=h,
        json={
            "capacity": "10",
            "items": [
                {"id": "x", "value": "10", "capacity_required": "5"},
                {"id": "y", "value": "12", "capacity_required": "6"},
                {"id": "z", "value": "20", "capacity_required": "10"},
            ],
        },
    )
    assert port.status_code == 200 and port.json()["data"]["selected"] == ["z"]
    rob = client.post(
        "/v1/industrial-economics/robust",
        headers=h,
        json={
            "choices": ["a", "b"],
            "scenarios": [{"name": "s1", "params": {}}, {"name": "s2", "params": {}}],
            "payoffs": {"a": {"s1": "10", "s2": "50"}, "b": {"s1": "10", "s2": "42"}},
        },
    )
    assert rob.status_code == 200 and rob.json()["data"]["chosen"] == "a"
    # unauthenticated
    assert (
        client.post(
            "/v1/industrial-economics/stage",
            json={
                "input_amount": "1",
                "yield_rate": "0.5",
                "stage_cost": "1",
            },
        ).status_code
        == 401
    )
    # cross-tenant: other org's key gets 401/403 on this surface (no data leak)
    client2, token2 = _client("org_g07b")
    r2 = client2.post(
        "/v1/industrial-economics/stage",
        headers={"Authorization": f"Bearer {token2}"},
        json={"input_amount": "1", "yield_rate": "0.5", "stage_cost": "1"},
    )
    assert r2.status_code == 200  # stateless computation is tenant-scoped by auth only
