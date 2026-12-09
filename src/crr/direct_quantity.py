"""Exact quantity basis for the opt-in, synthetic P3-N02 direct profile."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.demand_model import Demand
from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity, UnitRegistry
from crr.models import Resource, ResourceState
from crr.opportunity_model import Opportunity

PROFILE = "p3-n02-direct-v1"
BASIS_KEY = "direct_quantity_basis"


def require_development_tenant(request: Request, organization_id: str) -> None:
    if request.app.state.direct_quantity_development_tenant != organization_id:
        raise DomainError("Direct quantity profile requires the configured synthetic tenant.")


def quantity_record(quantity: Quantity) -> dict[str, str]:
    return {
        "value": str(quantity.value),
        "unit": quantity.unit,
        "unit_registry_version": quantity.unit_registry_version,
    }


def _check_envelope(quantity: Quantity) -> None:
    _, digits, exponent = quantity.value.as_tuple()
    end = len(digits)
    while exponent < 0 and end > 0 and digits[end - 1] == 0:
        end -= 1
        exponent += 1
    if quantity.value and (end + exponent > 24 or exponent < -12):
        raise DomainError("Direct profile quantity exceeds its exact decimal envelope.")


@dataclass(frozen=True)
class DirectQuantityBasis:
    source: ResourceState
    demand: Demand
    registry: UnitRegistry

    def normalize(self, quantity: Quantity, *, check_demand: bool = True) -> Quantity:
        if quantity.value <= 0:
            raise DomainError("Direct profile quantity must be positive.")
        _check_envelope(quantity)
        source_amount = self.registry.convert(quantity, self.source.unit)
        demand_amount = self.registry.convert(quantity, self.demand.unit)
        _check_envelope(source_amount)
        _check_envelope(demand_amount)
        if source_amount.value > self.source.quantity_value:
            raise DomainError("Direct profile quantity exceeds the source snapshot.")
        if check_demand and not (
            self.demand.quantity_min_value
            <= demand_amount.value
            <= min(self.demand.quantity_max_value, self.demand.remaining_quantity_value)
        ):
            raise DomainError("Direct profile quantity falls outside current demand bounds.")
        return source_amount

    def snapshot(self, quantity: Quantity) -> dict:
        source_amount = self.normalize(quantity)
        return {
            "profile": PROFILE,
            "source_state_id": self.source.id,
            "source_state_version": self.source.resource_version,
            "demand_id": self.demand.id,
            "demand_version": self.demand.version,
            "dimension": self.registry.units[self.source.unit].dimension,
            "original": quantity_record(quantity),
            "source": quantity_record(source_amount),
            "demand": quantity_record(self.registry.convert(quantity, self.demand.unit)),
        }


def resolve_basis(
    session: Session,
    request: Request,
    organization_id: str,
    source_id: str,
    source_version: int,
    demand_id: str,
    demand_version: int,
    *,
    allocation: bool = False,
) -> DirectQuantityBasis:
    require_development_tenant(request, organization_id)
    source = session.scalar(
        select(ResourceState).where(
            ResourceState.organization_id == organization_id, ResourceState.id == source_id
        )
    )
    demand_query = select(Demand).where(
        Demand.organization_id == organization_id, Demand.id == demand_id
    )
    # Allocation callers already own the Resource lock. Demand PATCH uses its existing row write.
    demand = session.scalar(demand_query.with_for_update(read=True) if allocation else demand_query)
    if source is None or demand is None:
        raise DomainError("Direct profile source or demand is unavailable to this tenant.")
    head = session.scalar(
        select(Resource.version).where(
            Resource.organization_id == organization_id, Resource.id == source.resource_id
        )
    )
    if (
        head != source_version
        or source.resource_version != source_version
        or demand.version != demand_version
    ):
        raise DomainError("Direct profile source or demand revision changed.")
    now = datetime.now(UTC)
    if source.effective_at > now or demand.status != "ACTIVE" or demand.timing_end <= now:
        raise DomainError("Direct profile source or demand is outside current eligibility.")
    if (
        source.state_type != demand.required_state
        or demand.certifications
        or demand.regulatory_constraints
        or any(
            key not in source.quality or source.quality[key] != value
            for key, value in demand.quality_requirements.items()
        )
        or demand.location_constraints not in ({}, {"location_id": source.location_id})
    ):
        raise DomainError("Direct profile lacks matching material, quality or eligibility facts.")
    registry = request.app.state.unit_registry
    registry.validate(Quantity(source.quantity_value, source.unit, source.unit_registry_version))
    registry.validate(
        Quantity(demand.quantity_min_value, demand.unit, demand.unit_registry_version)
    )
    return DirectQuantityBasis(source, demand, registry)


def opportunity_basis(
    session: Session, request: Request, opportunity: Opportunity, *, allocation: bool = False
) -> DirectQuantityBasis | None:
    if BASIS_KEY not in opportunity.route_provenance:
        return None
    return resolve_basis(
        session,
        request,
        opportunity.organization_id,
        opportunity.source_resource_state_id,
        opportunity.source_resource_state_version,
        opportunity.target_demand_id,
        opportunity.target_demand_version,
        allocation=allocation,
    )


def agreement_basis(
    session: Session,
    request: Request,
    opportunity: Opportunity,
    terms_snapshot: str,
    commercial_quantity: Quantity,
) -> DirectQuantityBasis | None:
    basis = opportunity_basis(session, request, opportunity, allocation=True)
    snapshot = json.loads(terms_snapshot).get(BASIS_KEY)
    if basis is None:
        if snapshot is not None:
            raise DomainError("Direct quantity profile Opportunity basis is missing.")
    elif snapshot != basis.snapshot(commercial_quantity):
        raise DomainError("Direct quantity profile no longer matches accepted terms.")
    return basis
