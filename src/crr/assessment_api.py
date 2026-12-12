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
    OptimizationInput,
    ResourceAssessmentInput,
    ScenarioAssessmentInput,
    ScenarioCompareInput,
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
from crr.domain.optimization import fingerprint_candidates
from crr.domain.planning import (
    MAX_OPTIMIZATION_CANDIDATES,
    Objective,
    PlanRouteInput,
    optimize,
)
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
        max_depth=body_limits.max_depth
        if body_limits.max_depth is not None
        else defaults.max_depth,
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
        acquisition_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.acquisition_cost_per_unit.value),
                currency=body.acquisition_cost_per_unit.currency,
                unit=body.acquisition_cost_per_unit.unit,
            )
            if body.acquisition_cost_per_unit is not None
            else None
        ),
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
                "max_depth": result.limits.max_depth,
                "max_demands": result.limits.max_demands,
                "max_sources": result.limits.max_sources,
                "max_capabilities": result.limits.max_capabilities,
                "max_transformations": result.limits.max_transformations,
                "max_evaluated_routes": result.limits.max_evaluated_routes,
                "max_returned": result.limits.max_returned,
            },
        },
        "provenance": result.provenance,
        "candidate_set_fingerprint": fingerprint_candidates(
            tuple(item.candidate for item in result.candidates)
        )
        if result.candidates
        else None,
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
        demand_target_overrides=tuple(
            (
                demand_id,
                Quantity(
                    value=Decimal(q.value),
                    unit=q.unit,
                    unit_registry_version=registry.version,
                ),
            )
            for demand_id, q in body.hypothetical.demand_target_overrides.items()
        ),
        output_price_per_unit=(
            (
                Decimal(body.hypothetical.output_price_per_unit.value),
                body.hypothetical.output_price_per_unit.currency,
            )
            if body.hypothetical.output_price_per_unit is not None
            else None
        ),
        acquisition_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.hypothetical.acquisition_cost_per_unit.value),
                currency=body.hypothetical.acquisition_cost_per_unit.currency,
                unit=body.hypothetical.acquisition_cost_per_unit.unit,
            )
            if body.hypothetical.acquisition_cost_per_unit is not None
            else None
        ),
        processing_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.hypothetical.processing_cost_per_unit.value),
                currency=body.hypothetical.processing_cost_per_unit.currency,
                unit=body.hypothetical.processing_cost_per_unit.unit,
            )
            if body.hypothetical.processing_cost_per_unit is not None
            else None
        ),
        additional_capacity=tuple(
            (
                item.capability_id,
                Quantity(
                    value=Decimal(item.quantity.value),
                    unit=item.quantity.unit,
                    unit_registry_version=registry.version,
                ),
            )
            for item in body.hypothetical.additional_capacity
        ),
        disable_transformation_ids=tuple(body.hypothetical.disable_transformation_ids),
    )
    if overrides.is_empty():
        _fail(
            request,
            422,
            "EMPTY_HYPOTHETICAL",
            "VALIDATION",
            "A scenario assessment requires at least one hypothetical override.",
        )
    if (
        overrides.transport_cost_per_unit is not None
        or overrides.acquisition_cost_per_unit is not None
    ) and economics is None:
        _fail(
            request,
            422,
            "ECONOMICS_REQUIRED",
            "VALIDATION",
            "A transport- or acquisition-cost override requires economics to be requested.",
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


def _load_common(session: Session, principal, source_id: str, limits: AssessmentLimits, registry):
    """Shared read-only loading for resource-first derived endpoints."""
    state_row = session.scalar(
        select(ResourceState).where(
            ResourceState.id == source_id,
            ResourceState.organization_id == principal.organization_id,
        )
    )
    if state_row is None:
        return None
    source = _domain_state(state_row)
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
    return source, reservations, capabilities, transformations, demands, available_demands


@router.post("/v1/assessments/scenario/compare")
def assess_scenario_compare(
    body: ScenarioCompareInput,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
):
    """Baseline vs hypothetical comparison (MD011-E).

    Read-only and non-mutating. Both runs are derived computations; the scenario
    run is marked hypothetical and is never verified evidence. No canonical state
    is read-modified; overrides apply to in-memory copies only.
    """
    registry = request.app.state.unit_registry
    now = datetime.now(UTC)
    limits = _limits(body.limits)
    economics = _economics(body.economics, default_perspective=EconomicPerspectiveChoice.SUPPLIER)
    loaded = _load_common(session, principal, body.resource_state_id, limits, registry)
    if loaded is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "ResourceState not found.")
    source, reservations, capabilities, transformations, demands, available_demands = loaded

    overrides = HypotheticalOverrides(
        additional_quantity=(
            Quantity(
                value=Decimal(body.hypothetical.additional_quantity.value),
                unit=body.hypothetical.additional_quantity.unit,
                unit_registry_version=registry.version,
            )
            if body.hypothetical.additional_quantity is not None
            else None
        ),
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
        demand_target_overrides=tuple(
            (
                demand_id,
                Quantity(
                    value=Decimal(q.value),
                    unit=q.unit,
                    unit_registry_version=registry.version,
                ),
            )
            for demand_id, q in body.hypothetical.demand_target_overrides.items()
        ),
        output_price_per_unit=(
            (
                Decimal(body.hypothetical.output_price_per_unit.value),
                body.hypothetical.output_price_per_unit.currency,
            )
            if body.hypothetical.output_price_per_unit is not None
            else None
        ),
        acquisition_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.hypothetical.acquisition_cost_per_unit.value),
                currency=body.hypothetical.acquisition_cost_per_unit.currency,
                unit=body.hypothetical.acquisition_cost_per_unit.unit,
            )
            if body.hypothetical.acquisition_cost_per_unit is not None
            else None
        ),
        processing_cost_per_unit=(
            PerUnitCost(
                amount=Decimal(body.hypothetical.processing_cost_per_unit.value),
                currency=body.hypothetical.processing_cost_per_unit.currency,
                unit=body.hypothetical.processing_cost_per_unit.unit,
            )
            if body.hypothetical.processing_cost_per_unit is not None
            else None
        ),
        additional_capacity=tuple(
            (
                item.capability_id,
                Quantity(
                    value=Decimal(item.quantity.value),
                    unit=item.quantity.unit,
                    unit_registry_version=registry.version,
                ),
            )
            for item in body.hypothetical.additional_capacity
        ),
        disable_transformation_ids=tuple(body.hypothetical.disable_transformation_ids),
    )
    if overrides.is_empty():
        _fail(
            request,
            422,
            "EMPTY_HYPOTHETICAL",
            "VALIDATION",
            "A scenario comparison requires at least one hypothetical override.",
        )
    if (
        overrides.transport_cost_per_unit is not None
        or overrides.acquisition_cost_per_unit is not None
    ) and economics is None:
        _fail(
            request,
            422,
            "ECONOMICS_REQUIRED",
            "VALIDATION",
            "A transport- or acquisition-cost override requires economics to be requested.",
        )

    baseline = assess_resource_first(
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
    scenario = assess_resource_first_hypothetical(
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
        perspective = economics.perspective.value
        baseline = replace(
            baseline, provenance={**baseline.provenance, "economics_perspective": perspective}
        )
    baseline = replace(
        baseline,
        provenance={
            **baseline.provenance,
            "knowledge_revision": knowledge_revision(),
            "records_available_for_consideration": available_demands,
            "records_scanned": len(demands),
        },
    )
    scenario = replace(
        scenario,
        provenance={
            **scenario.provenance,
            "knowledge_revision": knowledge_revision(),
            "records_available_for_consideration": available_demands,
            "records_scanned": len(demands),
        },
    )

    def top_by_demand(result) -> dict[str, Any]:
        by_id = {c.candidate.id: c for c in result.candidates}
        out: dict[str, Any] = {}
        for entry in result.ranking:
            if entry.rank != 1:
                continue
            candidate = by_id.get(entry.candidate_id)
            if candidate is None:
                continue
            out[candidate.candidate.target_demand_id] = {
                "candidate_id": entry.candidate_id,
                "per_output_unit": _fraction_data(entry.per_output_unit),
                "total": _money_data(entry.total),
                "route_depth": len(candidate.candidate.legs),
            }
        return out

    baseline_top = top_by_demand(baseline)
    scenario_top = top_by_demand(scenario)
    comparison_rows = []
    for demand_id in sorted(set(baseline_top) | set(scenario_top)):
        b = baseline_top.get(demand_id)
        s = scenario_top.get(demand_id)
        delta = None
        if b is not None and s is not None:
            delta = _fraction_data(Fraction(s["per_output_unit"]) - Fraction(b["per_output_unit"]))
        comparison_rows.append(
            {
                "demand_id": demand_id,
                "baseline_top": b,
                "scenario_top": s,
                "per_output_unit_delta": delta,
            }
        )

    return _envelope(
        request,
        {
            "resource_state_id": body.resource_state_id,
            "hypothetical": overrides.describe(),
            "baseline": _result_data(
                baseline, records_available=available_demands, records_scanned=len(demands)
            ),
            "scenario": _result_data(
                scenario, records_available=available_demands, records_scanned=len(demands)
            ),
            "comparison": {
                "top_ranked_per_demand": comparison_rows,
                "note": (
                    "Derived comparison of two read-only computations. The scenario arm is "
                    "hypothetical, non-mutating, and never verified evidence; deltas are "
                    "computational, not physical or commercial outcomes."
                ),
            },
            "provenance": {
                "knowledge_revision": knowledge_revision(),
                "non_mutating": True,
                "hypothetical_only": True,
            },
        },
    )


@router.post("/v1/assessments/optimize")
def assess_optimize(
    body: OptimizationInput,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
):
    """MD011-D bounded read-only planning optimization over assessment candidates.

    Derived recommendations only: the engine never reserves, mutates, commits
    capacity, or authorizes anything. Search completeness (assessment) is
    disclosed separately from optimization completeness (candidate truncation).
    """
    registry = request.app.state.unit_registry
    now = datetime.now(UTC)
    limits = _limits(body.limits)
    objective = Objective(body.objective)
    economics = _economics(
        body.economics,
        default_perspective=(
            EconomicPerspectiveChoice.BUYER
            if objective is Objective.MINIMIZE_DELIVERED_COST
            else EconomicPerspectiveChoice.SUPPLIER
        ),
    )
    loaded = _load_common(session, principal, body.resource_state_id, limits, registry)
    if loaded is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "ResourceState not found.")
    source, reservations, capabilities, transformations, demands, available_demands = loaded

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
    result = replace(
        result,
        provenance={
            **result.provenance,
            "economics_perspective": economics.perspective.value,
            "knowledge_revision": knowledge_revision(),
            "records_available_for_consideration": available_demands,
            "records_scanned": len(demands),
        },
    )

    transformation_by_id = {item.id: item for item in transformations}
    demand_by_id = {item.id: item for item in demands}
    capability_by_id = {item.id: item for item in capabilities}

    shared_capacity: Fraction | None = None
    if body.shared_capability_id is not None:
        shared_cap = capability_by_id.get(body.shared_capability_id)
        if shared_cap is None:
            _fail(
                request,
                404,
                "NOT_FOUND",
                "NOT_FOUND",
                "Shared capability not found in this organization.",
            )
        shared_capacity = Fraction(shared_cap.capacity.value)
        if body.shared_capacity_override is not None:
            budget = registry.convert(
                Quantity(
                    value=Decimal(body.shared_capacity_override.value),
                    unit=body.shared_capacity_override.unit,
                    unit_registry_version=registry.version,
                ),
                shared_cap.capacity.unit,
            )
            if budget.value > shared_cap.capacity.value:
                _fail(
                    request,
                    422,
                    "CAPACITY_OVERRIDE_EXCEEDS_DECLARED",
                    "VALIDATION",
                    "The shared-capacity planning budget must not exceed the "
                    "capability's declared capacity.",
                )
            shared_capacity = Fraction(budget.value)

    source_available = (
        Fraction(result.available_quantity.value) if result.available_quantity is not None else None
    )

    plan_inputs: list[PlanRouteInput] = []
    for assessed in result.candidates:
        candidate = assessed.candidate
        if candidate.status.value != "FEASIBLE":
            continue
        eco = assessed.economics
        if eco.status.value != "COMPARABLE" or eco.per_output_unit is None:
            continue
        legs = candidate.legs
        if not legs:
            continue
        yields = []
        for leg in legs:
            transformation = transformation_by_id.get(leg.object_id)
            if transformation is None or transformation.yield_target <= 0:
                yields = None
                break
            yields.append(Fraction(transformation.yield_target))
        if yields is None:
            continue
        demand = demand_by_id.get(candidate.target_demand_id)
        if demand is None:
            continue
        try:
            max_output = Fraction(registry.convert(demand.quantity_max, source.quantity.unit).value)
        except Exception:
            continue
        chained = Fraction(1)
        for y in yields:
            chained *= y
        input_per_output = Fraction(1) / chained
        capacity_per_output = Fraction(0)
        if shared_capacity is not None:
            # capacity consumed by the shared capability = input of each leg whose
            # transformation is served by that capability (same-unit chain basis)
            remaining_yield = Fraction(1)
            for leg, y in zip(legs, yields, strict=True):
                leg_input_per_output = remaining_yield / y
                transformation = transformation_by_id[leg.object_id]
                if body.shared_capability_id in transformation.eligible_capability_ids:
                    capacity_per_output += leg_input_per_output
                remaining_yield *= y
        # CP03-H: fixed costs or minimum batches are outside the linear model.
        unsupported: list[str] = []
        if economics.fixed_costs:
            unsupported.append("fixed_costs")
        for leg in legs:
            tr = transformation_by_id.get(leg.object_id)
            if tr is None:
                continue
            for cap_id in tr.eligible_capability_ids:
                cap = capability_by_id.get(cap_id)
                if cap is not None and cap.minimum_batch is not None:
                    unsupported.append("minimum_batch")
                    break
        plan_inputs.append(
            PlanRouteInput(
                candidate_id=candidate.id,
                value_per_output=eco.per_output_unit,
                input_per_output=input_per_output,
                capacity_per_output=capacity_per_output,
                max_output=max_output,
                group_id=candidate.target_demand_id,  # CP03-F: per-demand cap
                unsupported_features=tuple(sorted(set(unsupported))),
            )
        )

    candidate_truncated = len(plan_inputs) > MAX_OPTIMIZATION_CANDIDATES
    if candidate_truncated:
        # deterministic bounded selection before optimization, disclosed as truncated
        sign = Fraction(1) if objective is Objective.MAXIMIZE_CONTRIBUTION else Fraction(-1)
        plan_inputs = sorted(
            plan_inputs,
            key=lambda r: (-(sign * r.value_per_output), r.candidate_id),
        )[:MAX_OPTIMIZATION_CANDIDATES]

    group_bounds = {
        candidate.target_demand_id: Fraction(
            registry.convert(
                demand_by_id[candidate.target_demand_id].quantity_max, source.quantity.unit
            ).value
        )
        for candidate in (
            a.candidate for a in result.candidates if a.candidate.status.value == "FEASIBLE"
        )
        if candidate.target_demand_id in demand_by_id
    }
    min_output_required = (
        Fraction(Decimal(body.min_total_output)) if body.min_total_output is not None else None
    )
    optimization = optimize(
        routes=plan_inputs,
        objective=objective,
        shared_capacity=shared_capacity,
        source_available=source_available,
        unit_registry=registry,
        candidate_truncated=candidate_truncated,
        group_bounds=group_bounds,
        min_output_required=min_output_required,
    )

    total_value = optimization.total_value
    if objective is Objective.MINIMIZE_DELIVERED_COST:
        total_value = -total_value  # report delivered cost as a positive figure

    return _envelope(
        request,
        {
            "resource_state_id": body.resource_state_id,
            "objective": objective.value,
            "economics_perspective": economics.perspective.value,
            "status": optimization.status.value,
            "planned": [
                {
                    "candidate_id": p.candidate_id,
                    "planned_output": _fraction_data(p.planned_output),
                    "required_input": _fraction_data(p.required_input),
                    "capacity_used": _fraction_data(p.capacity_used),
                    "value": _fraction_data(p.value),
                }
                for p in optimization.planned
            ],
            "totals": {
                "objective_value": _fraction_data(total_value),
                "source_used": _fraction_data(optimization.source_used),
                "capacity_used": _fraction_data(optimization.capacity_used),
                "unused_source": (
                    _fraction_data(optimization.unused_source)
                    if optimization.unused_source is not None
                    else None
                ),
            },
            "binding": {
                "source_availability": optimization.source_binding,
                "shared_capacity": optimization.capacity_binding,
            },
            "candidate_count": optimization.candidate_count,
            "candidates_truncated": optimization.truncated,
            "assessment_completeness": {
                "truncated": result.truncated or available_demands != len(demands),
                "evaluated_routes": result.evaluated_routes,
                "records_available_for_consideration": available_demands,
                "records_scanned": len(demands),
                "max_depth": limits.max_depth,
                "note": (
                    "Route-search completeness is disclosed here and is separate from "
                    "optimization candidate truncation (candidates_truncated)."
                ),
            },
            "limitations": [
                "Derived planning output only: reserves nothing, commits nothing, "
                "authorizes nothing (MD011-D).",
                "Linear per-unit economics; fixed charges, batches and indivisible lots "
                "are outside this model.",
                optimization.provenance["limitations"],
            ],
            "provenance": {
                **optimization.provenance,
                "knowledge_revision": knowledge_revision(),
                "non_mutating": True,
                "shared_capability_id": body.shared_capability_id,
                "shared_capacity_override": (
                    {
                        "value": body.shared_capacity_override.value,
                        "unit": body.shared_capacity_override.unit,
                    }
                    if body.shared_capacity_override is not None
                    else None
                ),
            },
        },
    )
