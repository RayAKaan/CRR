"""Synthetic route counterfactuals. A transfer between parties creates no joint gain."""

from decimal import Decimal
from itertools import combinations, product

import pytest

from crr.industrial_economics import (
    IndustrialEconomicsError,
    OpportunityItem,
    participant_economics,
    select_opportunity_portfolio,
)


def test_buyer_extra_cost_can_reverse_a_purchase():
    inputs = dict(
        perspective="BUYER", conforming_output="10", price_per_unit="100", unit_cost="105"
    )
    base = participant_economics(**inputs)
    delivered = participant_economics(**inputs, fixed_cost="80")
    assert base.margin == 50
    assert delivered.revenue == base.revenue == 1050
    assert delivered.cost == 1080
    assert delivered.cost_per_conforming_unit == 108
    assert delivered.margin == -30


@pytest.mark.parametrize("price", ["501.25", "550", "620"])
def test_local_transfer_price_cancels_in_joint_surplus(price):
    common = dict(conforming_output="20", price_per_unit=price)
    seller = participant_economics(
        perspective="SUPPLIER", unit_cost="20", fixed_cost="300", **common
    )
    buyer = participant_economics(perspective="BUYER", unit_cost="600", fixed_cost="400", **common)
    seller_baseline = Decimal("10000")
    # 12000 avoided purchase less 10000 forgone proceeds and 1100 incremental costs.
    assert buyer.margin + seller.margin - seller_baseline == 900


def test_portfolio_matches_independent_enumeration_including_do_nothing():
    for values in product([Decimal("-0.50"), Decimal(0), Decimal(4)], repeat=3):
        items = [OpportunityItem(str(i), v, str(i + 1)) for i, v in enumerate(values)]
        for capacity, limit in product([0, 2, 6], [0, 1, 3]):
            feasible = [
                sum(values[i] for i in subset)
                for n in range(limit + 1)
                for subset in combinations(range(3), n)
                if sum(i + 1 for i in subset) <= capacity
            ]
            result = select_opportunity_portfolio(
                items=items, capacity=str(capacity), max_items=limit
            )
            assert Decimal(result["total_value"]) == max(feasible)
            selected = list(map(int, result["selected"]))
            assert sum(values[i] for i in selected) == max(feasible)
            assert Decimal(result["capacity_used"]) == sum(i + 1 for i in selected) <= capacity
            assert len(selected) <= limit
            if max(feasible) == 0:
                assert selected == []


def test_empty_portfolio_has_zero_value():
    assert select_opportunity_portfolio(items=[], capacity="1")["total_value"] == "0"


def test_duplicate_lot_cannot_be_credited_twice():
    item = OpportunityItem("LOT-1", "300", "2")
    with pytest.raises(IndustrialEconomicsError, match="unique"):
        select_opportunity_portfolio(items=[item, item], capacity="4")


@pytest.mark.parametrize("invalid", [-1, True, "1", 0.5])
def test_invalid_count_limits_rejected(invalid):
    with pytest.raises(IndustrialEconomicsError, match="max_items"):
        select_opportunity_portfolio(items=[], capacity="3", max_items=invalid)
