"""MD012 read-only workflow integration: assessment-backed freshness revalidation
and the opportunity workflow reference graph.

Both endpoints are advisory and read-only: they re-run the deterministic
assessment against current canonical state but never mutate it, never create
commercial objects, and never authorize anything. Client-supplied route
feasibility is never trusted as authoritative — the server recomputes.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.agreement_model import Agreement
from crr.assessment_api import _load_capabilities, _load_transformations
from crr.demand_model import Demand
from crr.domain.assessment import AssessmentLimits, assess_resource_first
from crr.execution_model import Execution
from crr.execution_operation_model import ExecutionOperation
from crr.knowledge import knowledge_revision
from crr.models import ResourceState
from crr.offer_model import Offer
from crr.opportunity_model import Opportunity
from crr.reservation_api import _domain as _domain_reservation
from crr.reservation_model import Reservation
from crr.reservation_model import Reservation as ReservationRecord
from crr.routing_api import _domain_demand, _domain_state
from crr.transaction_model import Transaction
from crr.verification_model import VerificationRecord

router = APIRouter()


def _api():
    from crr import api

    return api


def _envelope(request: Request, data: Any):
    return _api()._envelope(request, data)


def _fail(request: Request, status: int, code: str, category: str, message: str):
    _api()._fail(request, status, code, category, message)


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def compute_freshness(session, organization_id: str, unit_registry, item) -> dict:
    """CP14-CP16 + MD013 CP02: reusable read-only freshness recomputation.

    Re-runs the deterministic resource-first assessment against current canonical
    state and compares it with the opportunity's stored basis. Advisory and
    read-only: no mutation, no authorization, no stale-calculation reuse. Shared by
    the JSON revalidate endpoint and the workspace coordination page.
    """
    registry = unit_registry
    now = datetime.now(UTC)

    source_row = session.scalar(
        select(ResourceState).where(
            ResourceState.id == item.source_resource_state_id,
            ResourceState.organization_id == organization_id,
        )
    )
    demand_row = session.scalar(
        select(Demand).where(
            Demand.id == item.target_demand_id,
            Demand.organization_id == organization_id,
        )
    )
    reasons: list[str] = []
    if source_row is None:
        reasons.append("SOURCE_MISSING: source ResourceState no longer exists in this tenant.")
    if demand_row is None:
        reasons.append("DEMAND_MISSING: target Demand no longer exists in this tenant.")

    depth_raw = (
        item.route_provenance.get("route_depth", 1)
        if isinstance(item.route_provenance, dict)
        else 1
    )
    try:
        max_depth = max(1, min(2, int(depth_raw)))
    except (TypeError, ValueError):
        max_depth = 1

    recomputed = None
    if source_row is not None and demand_row is not None:
        source = _domain_state(source_row)
        limits = AssessmentLimits(max_depth=max_depth)
        capabilities = _load_capabilities(session, organization_id, limits.max_capabilities)
        transformations = _load_transformations(
            session, organization_id, limits.max_transformations
        )
        reservation_rows = session.scalars(
            select(ReservationRecord).where(
                ReservationRecord.organization_id == organization_id,
                ReservationRecord.resource_state_id == source.id,
            )
        ).all()
        reservations = [_domain_reservation(r) for r in reservation_rows]
        demand_rows = session.scalars(
            select(Demand)
            .where(
                Demand.organization_id == organization_id,
                Demand.status == "ACTIVE",
            )
            .order_by(Demand.id)
            .limit(limits.max_demands)
        ).all()
        demands = [_domain_demand(r) for r in demand_rows]
        result = assess_resource_first(
            source=source,
            demands=demands,
            capabilities=capabilities,
            transformations=transformations,
            reservations=reservations,
            unit_registry=registry,
            limits=limits,
            economics=None,
            now=now,
        )
        candidate = next(
            (c for c in result.candidates if c.candidate.id == item.route_candidate_id), None
        )
        recomputed = {
            "route_candidate_id": item.route_candidate_id,
            "candidate_present": candidate is not None,
            "candidate_status": candidate.candidate.status.value if candidate else None,
            "rejection_codes": [r.code for r in candidate.candidate.rejections]
            if candidate
            else [],
            "available_quantity": (
                {
                    "value": str(result.available_quantity.value),
                    "unit": result.available_quantity.unit,
                }
                if result.available_quantity is not None
                else None
            ),
            "evaluated_routes": result.evaluated_routes,
            "max_depth": max_depth,
            "knowledge_revision": knowledge_revision(),
        }
        if candidate is None:
            reasons.append(
                "ROUTE_NO_LONGER_GENERATED: the stored route candidate is not produced by "
                "the current bounded search (state, capacity, transformation or demand changes)."
            )
        elif candidate.candidate.status.value != "FEASIBLE":
            reasons.append(
                "ROUTE_NOW_INFEASIBLE: recomputed route is infeasible ("
                + ", ".join(recomputed["rejection_codes"])
                + ")."
            )
        if source_row.resource_version != item.source_resource_state_version:
            reasons.append(
                "SOURCE_VERSION_CHANGED: opportunity recorded version "
                f"{item.source_resource_state_version}, canonical head is "
                f"{source_row.resource_version}."
            )
        if demand_row.version != item.target_demand_version:
            reasons.append(
                f"DEMAND_VERSION_CHANGED: opportunity recorded version "
                f"{item.target_demand_version}, canonical head is {demand_row.version}."
            )
        if demand_row.status != "ACTIVE":
            reasons.append(f"DEMAND_NOT_ACTIVE: canonical status is {demand_row.status}.")
    if now >= item.valid_until:
        reasons.append("OPPORTUNITY_WINDOW_EXPIRED: validity window has passed.")

    verdict = "FRESH" if not reasons else "STALE"
    return {
        "opportunity_id": item.id,
        "opportunity_status": item.status,
        "verdict": verdict,
        "reasons": reasons,
        "stored_basis": {
            "route_candidate_id": item.route_candidate_id,
            "source_resource_state_id": item.source_resource_state_id,
            "source_resource_state_version": item.source_resource_state_version,
            "target_demand_id": item.target_demand_id,
            "target_demand_version": item.target_demand_version,
            "valid_from": item.valid_from.isoformat(),
            "valid_until": item.valid_until.isoformat(),
        },
        "recomputed": recomputed,
        "advisory": (
            "Advisory revalidation only: recomputed from current canonical state; "
            "mutates nothing, supersedes nothing, authorizes nothing. A FRESH verdict "
            "is not a current commercial commitment."
        ),
        "revalidated_at": now.isoformat(),
    }


@router.post("/v1/opportunities/{opportunity_id}/revalidate")
def revalidate_opportunity(
    opportunity_id: str,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("opportunities:read"))],
):
    """CP14-CP16: server-side freshness revalidation of an opportunity's assessment basis.

    Re-runs the deterministic resource-first assessment against current canonical
    state and compares it with the opportunity's stored basis. Advisory and
    read-only: no mutation, no authorization, no stale-calculation reuse.
    """
    item = session.scalar(
        select(Opportunity).where(
            Opportunity.id == opportunity_id,
            Opportunity.organization_id == principal.organization_id,
        )
    )
    if item is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Opportunity not found.")
    payload = compute_freshness(
        session, principal.organization_id, request.app.state.unit_registry, item
    )
    return _envelope(request, payload)


@router.get("/v1/opportunities/{opportunity_id}/workflow")
def opportunity_workflow(
    opportunity_id: str,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("opportunities:read"))],
):
    """CP67: stable tenant-scoped workflow references around an opportunity.

    Read-only graph: opportunity -> offers -> agreements -> reservations /
    transactions / executions -> operations -> verification records. Internal
    identifiers are exposed only within the caller's own tenant.
    """
    item = session.scalar(
        select(Opportunity).where(
            Opportunity.id == opportunity_id,
            Opportunity.organization_id == principal.organization_id,
        )
    )
    if item is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Opportunity not found.")
    org = principal.organization_id

    offers = session.scalars(
        select(Offer).where(Offer.organization_id == org, Offer.opportunity_id == item.id)
    ).all()
    offer_ids = [o.id for o in offers]
    agreements = (
        session.scalars(
            select(Agreement).where(
                Agreement.organization_id == org, Agreement.offer_id.in_(offer_ids)
            )
        ).all()
        if offer_ids
        else []
    )
    agreement_ids = [a.id for a in agreements]
    reservations = (
        session.scalars(
            select(Reservation).where(
                Reservation.organization_id == org, Reservation.agreement_id.in_(agreement_ids)
            )
        ).all()
        if agreement_ids
        else []
    )
    transactions = session.scalars(
        select(Transaction).where(
            Transaction.organization_id == org, Transaction.opportunity_id == item.id
        )
    ).all()
    transaction_ids = [t.id for t in transactions]
    executions = (
        session.scalars(
            select(Execution).where(
                Execution.organization_id == org, Execution.agreement_id.in_(agreement_ids)
            )
        ).all()
        if agreement_ids
        else []
    )
    execution_ids = [e.id for e in executions]
    operations = (
        session.scalars(
            select(ExecutionOperation).where(
                ExecutionOperation.organization_id == org,
                ExecutionOperation.execution_id.in_(execution_ids),
            )
        ).all()
        if execution_ids
        else []
    )
    operation_ids = [o.id for o in operations]
    subjects = set(execution_ids) | set(operation_ids) | set(transaction_ids)
    verification = (
        session.scalars(
            select(VerificationRecord).where(
                VerificationRecord.organization_id == org,
                VerificationRecord.event_subject_id.in_(subjects),
            )
        ).all()
        if subjects
        else []
    )

    return _envelope(
        request,
        {
            "opportunity": {
                "id": item.id,
                "status": item.status,
                "route_candidate_id": item.route_candidate_id,
                "source_resource_state_id": item.source_resource_state_id,
                "target_demand_id": item.target_demand_id,
                "valid_until": item.valid_until.isoformat(),
            },
            "offers": [
                {"id": o.id, "status": o.status, "opportunity_id": o.opportunity_id} for o in offers
            ],
            "agreements": [
                {"id": a.id, "status": a.status, "offer_id": a.offer_id} for a in agreements
            ],
            "reservations": [
                {
                    "id": r.id,
                    "status": r.status,
                    "agreement_id": r.agreement_id,
                    "resource_state_id": r.resource_state_id,
                }
                for r in reservations
            ],
            "transactions": [
                {
                    "id": t.id,
                    "status": t.status,
                    "agreement_id": t.agreement_id,
                    "opportunity_id": t.opportunity_id,
                }
                for t in transactions
            ],
            "executions": [
                {
                    "id": e.id,
                    "status": e.status,
                    "transaction_id": e.transaction_id,
                    "agreement_id": e.agreement_id,
                }
                for e in executions
            ],
            "operations": [
                {"id": o.id, "execution_id": o.execution_id, "mode": o.mode} for o in operations
            ],
            "verification_records": [
                {
                    "kind": v.kind,
                    "record_id": v.record_id,
                    "revision": v.revision,
                    "event_subject_id": v.event_subject_id,
                }
                for v in verification
            ],
            "lifecycle_distinction": {
                "computed": "assessment candidates (this service recomputes)",
                "proposed": "offers",
                "agreed": "agreements",
                "reserved": "reservations",
                "planned": "executions + PLANNED operations",
                "reported": "REPORTED operations",
                "verified": "verification determinations",
            },
            "note": (
                "Read-only tenant-scoped reference graph. These stages are never "
                "equivalent: computed != proposed != agreed != reserved != planned "
                "!= reported != verified."
            ),
        },
    )
