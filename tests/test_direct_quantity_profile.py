"""Exercise the same direct development contract against SQLite."""

import pytest
from test_postgres_foundation import exercise_direct_commercial_chain


@pytest.mark.parametrize("opportunity_unit", ["kg", "t"])
def test_direct_commercial_profile_round_trip(opportunity_unit):
    exercise_direct_commercial_chain(None, opportunity_unit)


def test_exact_basis_fails_closed_on_inexact_or_incompatible_conversion():
    from decimal import Decimal, localcontext

    from crr.demand_model import Demand
    from crr.direct_quantity import DirectQuantityBasis
    from crr.domain.errors import DomainError
    from crr.domain.quantity import Quantity, UnitDefinition, UnitRegistry
    from crr.models import ResourceState

    registry = UnitRegistry(
        "test-registry",
        {
            code: UnitDefinition(code, dimension, Decimal(factor))
            for code, dimension, factor in [
                ("kg", "mass", "1"),
                ("t", "mass", "1000"),
                ("three", "mass", "3"),
                ("l", "volume", "1"),
            ]
        },
    )
    source = ResourceState(unit="t", quantity_value=Decimal("20"))
    demand = Demand(
        unit="kg",
        quantity_min_value=Decimal("0"),
        quantity_max_value=Decimal("20000"),
        remaining_quantity_value=Decimal("20000"),
    )
    basis = DirectQuantityBasis(source, demand, registry)
    with localcontext() as context:
        context.prec = 2
        assert basis.normalize(Quantity(Decimal("19999.9999"), "kg", registry.version)).value == (
            Decimal("19.9999999")
        )
    for unit, version in [("l", registry.version), ("kg", "unknown")]:
        with pytest.raises(DomainError):
            basis.normalize(Quantity(Decimal("1"), unit, version))

    source.unit = "three"
    with pytest.raises(DomainError, match="non-terminating"):
        basis.normalize(Quantity(Decimal("1"), "kg", registry.version))
