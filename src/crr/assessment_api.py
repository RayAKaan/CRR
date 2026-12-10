"""Read-only MVP-7 assessment API: resource-first and demand-first discovery.

Additive contracts under Master Directive 007 (MD007-D). These endpoints never
mutate canonical state and never create commercial objects; they compose the
existing deterministic evaluators with scoped availability and economics.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from fractions import Fraction
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from crr.assessment_schemas import (
    DemandAssessmentInput,
    EconomicsInput,
    LimitsInput,
    ResourceAssessmentInput,
    ScenarioAssessmentInput,
)
from crr.capability_model import Capability
from crr.demand_model import Demand
from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    FixedCost,
    HypotheticalOverrides,
    PerUnitCost,
    assess_demand_first,
    assess_resource_first,
    assess_resource_first_hypothetical,
)
from crr.domain.economics import Money
from crr.domain.quantity import Quantity, _fraction_to_decimal
from crr.knowledge import knowledge_revision
from crr.models import Resource, ResourceState
from crr.reservation_api import _domain as _domain_reservation
from crr.reservation_model import Reservation as ReservationRecord
from crr.routing_api import (
    _domain_capability,
    _domain_demand,
    _domain_state,
    _domain_transformation,
)
from crr.transformation_model import Transformation

router = APIRouter()


def _api():
    from crr import api

    return api


def _fail(request: Request, status: int, code: str, category: str, message: str):
    _api()._fail(request, status, code, category, message)


def _envelope(request: Request, data: Any):
    return _api()._envelope(request, data)


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def _limits(body_limits: LimitsInput | None) -> AssessmentLimits:
    defaults = AssessmentLimits()
    if body_limits is None:
        return defaults
    return AssessmentLimits(
        max_demands=body_limits.max_demands
        if body_limits.max_demands is not None
        else defaults.max_demands,
        max_sources=body_limits.max_sources
        if body_limits.max_sources is not None
        else defaults.max_sources,
        max_capabilities=(
            body_limits.max_capabilities
            if body_limits.max_capabilities is not None
            else defaults.max_capabilities
        ),
        max_transformations=(
            body_limits.max_transformations
            if body_limits.max_transformations is not None
            else defaults.max_transformations
        ),
        max_evaluated_routes=(
            body_limits.max_evaluated_routes
            if body_limits.max_evaluated_routes is not None
            else defaults.max_evaluated_routes
        ),
        max_returned=body_limits.max_returned
        if body_limits.max_returned is not None
        else defaults.max_returned,
    )


def _economics(body: EconomicsInput | None, *, default_perspective: EconomicPerspectiveChoice):
    if body is None:
        return None
    return EconomicAssumptions(
        currency=body.currency,
        perspective=EconomicPerspectiveChoice(body.perspective)
        if body.perspective
        else default_perspective,
        transport_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.transport_cost_per_unit.value),
                currency=body.transport_cost_per_unit.currency,
                unit=body.transport_cost_per_unit.unit,
            )
            if body.transport_cost_per_unit is not None
            else None
        ),
        fixed_costs=tuple(
            FixedCost(label=item.label, amount=Money(Decimal(item.value), item.currency))
            for item in body.fixed_costs
        ),
        transport_applicable=body.transport_applicable,
        fixed_costs_applicable=body.fixed_costs_applicable,
    )


def _quantity_data(quantity) -> dict[str, str]:
    return {
        "value": str(quantity.value),
        "unit": quantity.unit,
        "unit_registry_version": quantity.unit_registry_version,
    }


def _money_data(money: Money) -> dict[str, str]:
    return {"amount": str(money.amount), "currency": money.currency}


def _fraction_data(value: Fraction) -> str:
    denominator = value.denominator
    rest = denominator
    while rest % 2 == 0:
        rest //= 2
    while rest % 5 == 0:
        rest //= 5
    if rest == 1:
        return str(_fraction_to_decimal(value))
    return f"{value.numerator}/{value.denominator}"


def _economics_data(economics) -> dict[str, Any] | None:
    if economics is None:
        return None
    return {
        "status": economics.status.value,
        "perspective": economics.perspective.value,
        "currency": economics.currency,
        "basis": _quantity_data(economics.basis) if economics.basis is not None else None,
        "total": _money_data(economics.total) if economics.total is not None else None,
        "per_output_unit": (
            _fraction_data(economics.per_output_unit)
            if economics.per_output_unit is not None
            else None
        ),
        "components": [
            {"label": label, "amount": _money_data(money)} for label, money in economics.components
        ],
        "missing": list(economics.missing),
        "not_included": list(economics.not_included),
        "reasons": list(economics.reasons),
    }


def _candidate_data(item) -> dict[str, Any]:
    candidate = item.candidate
    return {
        "id": candidate.id,
        "route_kind": item.route_kind,
        "source_resource_state_id": candidate.source_resource_state_id,
        "target_demand_id": candidate.target_demand_id,
        "legs": [
            {
                "kind": leg.kind,
                "object_id": leg.object_id,
                "input_state_type": leg.input_state_type,
                "output_state_type": leg.output_state_type,
            }
            for leg in candidate.legs
        ],
        "status": candidate.status.value,
        "rejections": [
            {"code": r.code, "object_id": r.object_id, "message": r.message}
            for r in candidate.rejections
        ],
        "source_version": candidate.source_version,
        "target_version": candidate.target_version,
        "evaluated_at": candidate.evaluated_at.isoformat(),
        "available_quantity": _quantity_data(item.available_quantity),
        "economics": _economics_data(item.economics),
        "mandatory_unknowns": list(item.mandatory_unknowns),
        "blockers": [
            {
                "category": b.category,
                "code": b.code,
                "object_id": b.object_id,
                "message": b.message,
                "quantified_requirement": b.quantified_requirement,
                "remediation": b.remediation,
            }
            for b in item.blockers
        ],
        "rank": item.rank,
        "provenance": candidate.provenance,
    }


def _result_data(
    result, records_available: int | None = None, records_scanned: int | None = None
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "direction": result.direction.value,
        "subject_id": result.subject_id,
        "evaluated_at": result.evaluated_at.isoformat(),
        "available_quantity": (
            _quantity_data(result.available_quantity)
            if result.available_quantity is not None
            else None
        ),
        "candidates": [_candidate_data(item) for item in result.candidates],
        "blockers": [
            {
                "category": b.category,
                "code": b.code,
                "object_id": b.object_id,
                "message": b.message,
                "quantified_requirement": b.quantified_requirement,
                "remediation": b.remediation,
            }
            for b in result.blockers
        ],
        "hypothetical": result.provenance.get("hypothetical"),
        "ranking": {
            "basis": "delivered_cost_per_output_unit"
            if result.provenance.get("economics_perspective") != "SUPPLIER"
            else "net_recovery_per_output_unit",
            "ordered": [
                {
                    "candidate_id": entry.candidate_id,
                    "rank": entry.rank,
                    "per_output_unit": _fraction_data(entry.per_output_unit),
                    "total": _money_data(entry.total),
                }
                for entry in result.ranking
            ],
            "excluded_candidate_ids": list(result.excluded_candidate_ids),
            "note": "Ranking covers only feasible candidates with comparable economics; "
            "it is not network-wide allocation optimization and grants no authorization.",
        },
        "completeness": {
            "truncated": (
                result.truncated
                or (records_available is not None and records_available != records_scanned)
            ),
            "evaluated_routes": result.evaluated_routes,
            "returned_results": len(result.candidates),
            "limits": {
                "max_demands": result.limits.max_demands,
                "max_sources": result.limits.max_sources,
                "max_capabilities": result.limits.max_capabilities,
                "max_transformations": result.limits.max_transformations,
                "max_evaluated_routes": result.limits.max_evaluated_routes,
                "max_returned": result.limits.max_returned,
            },
        },
        "provenance": result.provenance,
    }
    return data


def _load_transformations(session: Session, organization_id: str, limit: int):
    rows = session.scalars(
        select(Transformation)
        .where(Transformation.organization_id == organization_id)
        .order_by(Transformation.id)
        .limit(limit)
    ).all()
    return [_domain_transformation(item) for item in rows]


def _load_capabilities(session: Session, organization_id: str, limit: int):
    rows = session.scalars(
        select(Capability)
        .where(Capability.organization_id == organization_id)
        .order_by(Capability.id)
        .limit(limit)
    ).all()
    return [_domain_capability(item) for item in rows]


@router.post("/v1/assessments/resource")
def assess_resource(
    body: ResourceAssessmentInput,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
):
    """Resource-first discovery: valuable uses and destinations for a resource."""
    state_row = session.scalar(
        select(ResourceState).where(
            ResourceState.id == body.resource_state_id,
            ResourceState.organization_id == principal.organization_id,
        )
    )
    if state_row is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "ResourceState not found.")
    source = _domain_state(state_row)
    registry = request.app.state.unit_registry
    now = datetime.now(UTC)
    limits = _limits(body.limits)
    economics = _economics(body.economics, default_perspective=EconomicPerspectiveChoice.SUPPLIER)

    reservation_rows = session.scalars(
        select(ReservationRecord).where(
            ReservationRecord.organization_id == principal.organization_id,
            ReservationRecord.resource_state_id == source.id,
        )
    ).all()
    reservations = [_domain_reservation(item) for item in reservation_rows]

    capabilities = _load_capabilities(session, principal.organization_id, limits.max_capabilities)
    transformations = _load_transformations(
        session, principal.organization_id, limits.max_transformations
    )
    # Disclosure over micro-optimization (§9.6): no silent prefiltering. Every
    # ACTIVE demand is a disclosed candidate (FEASIBLE or INFEASIBLE with blockers);
    # truncation is reported via completeness + records_available_for_consideration.
    available_demands = session.scalar(
        select(func.count())
        .select_from(Demand)
        .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
    )
    demand_rows = session.scalars(
        select(Demand)
        .where(
            Demand.organization_id == principal.organization_id,
            Demand.status == "ACTIVE",
        )
        .order_by(Demand.id)
        .limit(limits.max_demands)
    ).all()
    demands = [_domain_demand(item) for item in demand_rows]

    result = assess_resource_first(
        source=source,
        demands=demands,
        capabilities=capabilities,
        transformations=transformations,
        reservations=reservations,
        unit_registry=registry,
        limits=limits,
        economics=economics,
        now=now,
    )
    if economics is not None:
        result = replace(
            result,
            provenance={**result.provenance, "economics_perspective": economics.perspective.value},
        )
    result = replace(
        result,
        provenance={
            **result.provenance,
            "knowledge_revision": knowledge_revision(),
            "records_available_for_consideration": available_demands,
            "records_scanned": len(demands),
        },
    )
    return _envelope(
        request,
        _result_data(result, records_available=available_demands, records_scanned=len(demands)),
    )


@router.post("/v1/assessments/demand")
def assess_demand(
    body: DemandAssessmentInput,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
):
    """Demand-first discovery: alternative resources and pathways for a requirement."""
    demand_row = session.scalar(
        select(Demand).where(
            Demand.id == body.demand_id,
            Demand.organization_id == principal.organization_id,
        )
    )
    if demand_row is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Demand not found.")
    demand = _domain_demand(demand_row)
    registry = request.app.state.unit_registry
    now = datetime.now(UTC)
    limits = _limits(body.limits)
    economics = _economics(body.economics, default_perspective=EconomicPerspectiveChoice.BUYER)

    available_sources = session.scalar(
        select(func.count())
        .select_from(ResourceState)
        .join(
            Resource,
            (Resource.id == ResourceState.resource_id)
            & (Resource.organization_id == ResourceState.organization_id),
        )
        .where(
            Resource.organization_id == principal.organization_id,
            Resource.version == ResourceState.resource_version,
        )
    )
    state_rows = session.scalars(
        select(ResourceState)
        .join(
            Resource,
            (Resource.id == ResourceState.resource_id)
            & (Resource.organization_id == ResourceState.organization_id),
        )
        .where(
            Resource.organization_id == principal.organization_id,
            Resource.version == ResourceState.resource_version,
        )
        .order_by(ResourceState.id)
        .limit(limits.max_sources)
    ).all()
    state_ids = [row.id for row in state_rows]
    reservation_rows = (
        session.scalars(
            select(ReservationRecord).where(
                ReservationRecord.organization_id == principal.organization_id,
                ReservationRecord.resource_state_id.in_(state_ids),
            )
        ).all()
        if state_ids
        else []
    )
    reservations_by_state: dict[str, list] = {state_id: [] for state_id in state_ids}
    for item in reservation_rows:
        reservations_by_state[item.resource_state_id].append(_domain_reservation(item))

    sources = [(_domain_state(row), reservations_by_state[row.id]) for row in state_rows]
    capabilities = _load_capabilities(session, principal.organization_id, limits.max_capabilities)
    transformations = _load_transformations(
        session, principal.organization_id, limits.max_transformations
    )

    result = assess_demand_first(
        demand=demand,
        sources=sources,
        capabilities=capabilities,
        transformations=transformations,
        unit_registry=registry,
        limits=limits,
        economics=economics,
        now=now,
    )
    if economics is not None:
        result = replace(
            result,
            provenance={**result.provenance, "economics_perspective": economics.perspective.value},
        )
    result = replace(
        result,
        provenance={
            **result.provenance,
            "knowledge_revision": knowledge_revision(),
            "records_available_for_consideration": available_sources,
            "records_scanned": len(sources),
        },
    )
    return _envelope(
        request,
        _result_data(result, records_available=available_sources, records_scanned=len(sources)),
    )


@router.post("/v1/assessments/scenario")
def assess_scenario(
    body: ScenarioAssessmentInput,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
):
    """Resource-first scenario (counterfactual) assessment under hypothetical overrides.

    Read-only and non-mutating: overrides apply to in-memory copies only. The
    response is marked ``hypothetical`` and grants no authorization.
    """
    state_row = session.scalar(
        select(ResourceState).where(
            ResourceState.id == body.resource_state_id,
            ResourceState.organization_id == principal.organization_id,
        )
    )
    if state_row is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "ResourceState not found.")
    source = _domain_state(state_row)
    registry = request.app.state.unit_registry
    now = datetime.now(UTC)
    limits = _limits(body.limits)
    economics = _economics(body.economics, default_perspective=EconomicPerspectiveChoice.SUPPLIER)

    additional = None
    if body.hypothetical.additional_quantity is not None:
        additional = Quantity(
            value=Decimal(body.hypothetical.additional_quantity.value),
            unit=body.hypothetical.additional_quantity.unit,
            unit_registry_version=registry.version,
        )
    overrides = HypotheticalOverrides(
        additional_quantity=additional,
        established_quality_keys=tuple(body.hypothetical.established_quality_keys),
        transport_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.hypothetical.transport_cost_per_unit.value),
                currency=body.hypothetical.transport_cost_per_unit.currency,
                unit=body.hypothetical.transport_cost_per_unit.unit,
            )
            if body.hypothetical.transport_cost_per_unit is not None
            else None
        ),
    )
    if overrides.is_empty():
        _fail(
            request,
            422,
            "EMPTY_HYPOTHETICAL",
            "VALIDATION",
            "A scenario assessment requires at least one hypothetical override.",
        )
    if overrides.transport_cost_per_unit is not None and economics is None:
        _fail(
            request,
            422,
            "ECONOMICS_REQUIRED",
            "VALIDATION",
            "A transport-cost override requires economics to be requested.",
        )

    reservation_rows = session.scalars(
        select(ReservationRecord).where(
            ReservationRecord.organization_id == principal.organization_id,
            ReservationRecord.resource_state_id == source.id,
        )
    ).all()
    reservations = [_domain_reservation(item) for item in reservation_rows]
    capabilities = _load_capabilities(session, principal.organization_id, limits.max_capabilities)
    transformations = _load_transformations(
        session, principal.organization_id, limits.max_transformations
    )
    available_demands = session.scalar(
        select(func.count())
        .select_from(Demand)
        .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
    )
    demand_rows = session.scalars(
        select(Demand)
        .where(
            Demand.organization_id == principal.organization_id,
            Demand.status == "ACTIVE",
        )
        .order_by(Demand.id)
        .limit(limits.max_demands)
    ).all()
    demands = [_domain_demand(item) for item in demand_rows]

    result = assess_resource_first_hypothetical(
        source=source,
        overrides=overrides,
        demands=demands,
        capabilities=capabilities,
        transformations=transformations,
        reservations=reservations,
        unit_registry=registry,
        limits=limits,
        economics=economics,
        now=now,
    )
    if economics is not None:
        result = replace(
            result,
            provenance={**result.provenance, "economics_perspective": economics.perspective.value},
        )
    result = replace(
        result,
        provenance={
            **result.provenance,
            "knowledge_revision": knowledge_revision(),
            "records_available_for_consideration": available_demands,
            "records_scanned": len(demands),
        },
    )
    return _envelope(
        request,
        _result_data(result, records_available=available_demands, records_scanned=len(demands)),
    )
