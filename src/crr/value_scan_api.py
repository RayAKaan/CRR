"""CRR Value Scan v1 API: compute, persist and read one-lot economic comparisons.

Tenant-scoped and durable. A saved scan is an immutable snapshot; a newer scan
for the same lot supersedes the older one. No AI is on this path.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from crr.domain.errors import DomainError
from crr.models import IdempotencyRecord, OutboxEvent
from crr.value_scan import ValueScanError, ValueScanInput, evaluate
from crr.value_scan_model import ValueScan

router = APIRouter()


def _api():
    from crr import api

    return api


def _fail(request: Request, status: int, code: str, category: str, message: str):
    _api()._fail(request, status, code, category, message)


def _envelope(request: Request, data: Any):
    return _api()._envelope(request, data)


def _collection(request: Request, data, cursor, has_more, limit):
    return _api()._collection(request, data, cursor, has_more, limit)


def _body_hash(payload: dict[str, Any]) -> str:
    return _api()._body_hash(payload)


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


class ValueScanCreate(BaseModel):
    """Exact-decimal inputs as strings (binary floats are never canonical)."""

    monthly_tonnes: str
    baseline_net_per_tonne: str
    sorted_price_per_accepted_tonne: str
    yield_percent: str
    sorting_per_input_tonne: str = "0"
    residue_per_rejected_tonne: str = "0"
    direct_net_per_tonne: str | None = None
    freight_per_lot: str | None = None
    capacity_accepted_tonnes: str | None = None
    grade_accepted: bool = True
    sorted_quote_valid: bool = True
    sorted_quote_valid_until: str | None = None
    currency: str = "SAR"
    lot_id: str = ""
    grade: str = ""
    form: str = ""
    contamination: str = ""
    location: str = ""


def _dec(value: str, name: str) -> Decimal:
    from crr.domain.quantity import exact_decimal

    try:
        return exact_decimal(value)
    except DomainError as exc:
        raise ValueScanError(f"{name}: {exc}") from exc


def _opt(value: str | None, name: str) -> Decimal | None:
    if value is None or not str(value).strip():
        return None
    return _dec(value, name)


def _build_inputs(body: ValueScanCreate) -> ValueScanInput:
    valid_until: date | None = None
    if body.sorted_quote_valid_until:
        try:
            valid_until = date.fromisoformat(body.sorted_quote_valid_until)
        except ValueError as exc:
            raise ValueScanError("sorted_quote_valid_until must be an ISO date.") from exc
    return ValueScanInput(
        monthly_tonnes=_dec(body.monthly_tonnes, "monthly_tonnes"),
        baseline_net_per_tonne=_dec(body.baseline_net_per_tonne, "baseline_net_per_tonne"),
        direct_net_per_tonne=_opt(body.direct_net_per_tonne, "direct_net_per_tonne"),
        sorted_price_per_accepted_tonne=_dec(
            body.sorted_price_per_accepted_tonne, "sorted_price_per_accepted_tonne"
        ),
        yield_percent=_dec(body.yield_percent, "yield_percent"),
        sorting_per_input_tonne=_dec(body.sorting_per_input_tonne, "sorting_per_input_tonne"),
        freight_per_lot=_opt(body.freight_per_lot, "freight_per_lot"),
        residue_per_rejected_tonne=_dec(
            body.residue_per_rejected_tonne, "residue_per_rejected_tonne"
        ),
        capacity_accepted_tonnes=_opt(body.capacity_accepted_tonnes, "capacity_accepted_tonnes"),
        grade_accepted=body.grade_accepted,
        sorted_quote_valid=body.sorted_quote_valid,
        sorted_quote_valid_until=valid_until,
        currency=body.currency,
        lot_id=body.lot_id,
        grade=body.grade,
        form=body.form,
        contamination=body.contamination,
        location=body.location,
    )


def _scan_data(row: ValueScan) -> dict[str, Any]:
    return {
        "id": row.id,
        "lot_id": row.lot_id,
        "scenario_id": row.scenario_id,
        "scenario_digest": row.scenario_digest,
        "calculation_version": row.calculation_version,
        "currency": row.currency,
        "winner": row.winner,
        "uplift": row.uplift,
        "status": row.status,
        "stale": row.stale,
        "supersedes_id": row.supersedes_id,
        "version": row.version,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat(),
        "inputs": row.inputs,
        "result": row.result,
        "provenance": {
            "source_type": "CRR_VALUE_SCAN",
            "synthetic": True,
            "advisory_intelligence": False,
            "not_a_confirmed_buyer": True,
            "not_legal_approval": True,
            "not_an_executable_trade": True,
        },
    }


@router.post("/v1/value-scans", status_code=201)
def create_value_scan(
    body: ValueScanCreate,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    payload = body.model_dump(mode="json")
    digest = _body_hash(payload)
    org = principal.organization_id
    if idempotency_key:
        prior = session.scalar(
            select(IdempotencyRecord).where(
                IdempotencyRecord.organization_id == org,
                IdempotencyRecord.idempotency_key == idempotency_key,
            )
        )
        if prior and prior.request_hash == digest and prior.object_type == "ValueScan":
            row = session.scalar(
                select(ValueScan).where(
                    ValueScan.organization_id == org, ValueScan.id == prior.object_id
                )
            )
            if row is not None:
                response.status_code = 200
                return _envelope(request, _scan_data(row))
    try:
        inputs = _build_inputs(body)
        result = evaluate(inputs, today=datetime.now(UTC).date())
    except (ValueScanError, DomainError) as exc:
        _fail(
            request, 422, getattr(exc, "code", "VALUE_SCAN_INVALID"), "VALIDATION_FAILURE", str(exc)
        )
    now = datetime.now(UTC)
    # Supersede the current active scan for the same lot (history is preserved).
    prior_active = (
        session.scalar(
            select(ValueScan)
            .where(
                ValueScan.organization_id == org,
                ValueScan.lot_id == inputs.lot_id,
                ValueScan.status == "ACTIVE",
            )
            .order_by(ValueScan.created_at.desc())
        )
        if inputs.lot_id
        else None
    )
    row = ValueScan(
        id=f"vscan_{uuid4().hex}",
        organization_id=org,
        lot_id=inputs.lot_id,
        scenario_digest=inputs.scenario_digest(),
        scenario_id=result.scenario_id,
        calculation_version=result.calculation_version,
        currency=inputs.currency,
        inputs=inputs.canonical(),
        result=result.to_dict(),
        winner="/".join(result.winners),
        uplift=str(result.uplift),
        status="ACTIVE",
        stale=False,
        supersedes_id=prior_active.id if prior_active else None,
        version=1,
        created_by=principal.actor_id,
        created_at=now,
        updated_at=now,
    )
    if prior_active is not None:
        prior_active.status = "SUPERSEDED"
        prior_active.stale = True
        prior_active.updated_at = now
    session.add(row)
    if idempotency_key:
        session.add(
            IdempotencyRecord(
                organization_id=org,
                idempotency_key=idempotency_key,
                request_hash=digest,
                object_type="ValueScan",
                object_id=row.id,
                created_at=now,
            )
        )
    session.add(
        OutboxEvent(
            id=f"evt_{uuid4().hex}",
            event_type="value_scan.created",
            event_version=1,
            aggregate_type="ValueScan",
            aggregate_id=row.id,
            aggregate_version=1,
            organization_id=org,
            actor_id=principal.actor_id,
            occurred_at=now,
            published_at=None,
            correlation_id=request.state.request_id,
            causation_id=None,
            idempotency_key=idempotency_key,
            payload={"value_scan_id": row.id, "winner": row.winner, "scenario_id": row.scenario_id},
            provenance={"source_type": "CRR_VALUE_SCAN", "request_id": request.state.request_id},
            schema_version="0.1",
        )
    )
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        _fail(request, 409, "CONFLICT", "DOMAIN_CONFLICT", "Value Scan creation conflicted.")
    except SQLAlchemyError:
        session.rollback()
        _fail(
            request, 503, "DATABASE_UNAVAILABLE", "DATABASE_FAILURE", "Database operation failed."
        )
    return _envelope(request, _scan_data(row))


@router.get("/v1/value-scans")
def list_value_scans(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
    limit: int = Query(default=50, ge=1, le=100),
    cursor: str | None = None,
):
    statement = select(ValueScan).where(ValueScan.organization_id == principal.organization_id)
    if cursor:
        statement = statement.where(ValueScan.id > cursor)
    rows = session.scalars(statement.order_by(ValueScan.id).limit(limit + 1)).all()
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = rows[-1].id if has_more and rows else None
    return _collection(request, [_scan_data(r) for r in rows], next_cursor, has_more, limit)


@router.get("/v1/value-scans/{scan_id}")
def get_value_scan(
    scan_id: str,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
):
    row = session.scalar(
        select(ValueScan).where(
            ValueScan.organization_id == principal.organization_id, ValueScan.id == scan_id
        )
    )
    if row is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Value Scan not found.")
    return _envelope(request, _scan_data(row))


@router.get("/v1/value-scans/{scan_id}/sensitivity")
def value_scan_sensitivity(
    scan_id: str,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("assessments:compute"))],
    freight_per_lot: str | None = Query(default=None),
    yield_percent: str | None = Query(default=None),
):
    """Recompute the same saved scenario with an overridden freight or yield.

    Read-only: nothing is persisted, and the saved scan is unchanged. Results are
    labelled as sensitivity so they can never be mistaken for the saved decision.
    """
    row = session.scalar(
        select(ValueScan).where(
            ValueScan.organization_id == principal.organization_id, ValueScan.id == scan_id
        )
    )
    if row is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Value Scan not found.")
    raw = dict(row.inputs)
    if freight_per_lot is not None:
        raw["freight_per_lot"] = freight_per_lot
    if yield_percent is not None:
        raw["yield_percent"] = yield_percent
    try:
        inputs = ValueScanInput(
            monthly_tonnes=_dec(raw["monthly_tonnes"], "monthly_tonnes"),
            baseline_net_per_tonne=_dec(raw["baseline_net_per_tonne"], "baseline_net_per_tonne"),
            direct_net_per_tonne=_opt(raw.get("direct_net_per_tonne"), "direct_net_per_tonne"),
            sorted_price_per_accepted_tonne=_dec(
                raw["sorted_price_per_accepted_tonne"], "sorted_price_per_accepted_tonne"
            ),
            yield_percent=_dec(raw["yield_percent"], "yield_percent"),
            sorting_per_input_tonne=_dec(raw["sorting_per_input_tonne"], "sorting_per_input_tonne"),
            freight_per_lot=_opt(raw.get("freight_per_lot"), "freight_per_lot"),
            residue_per_rejected_tonne=_dec(
                raw["residue_per_rejected_tonne"], "residue_per_rejected_tonne"
            ),
            capacity_accepted_tonnes=_opt(
                raw.get("capacity_accepted_tonnes"), "capacity_accepted_tonnes"
            ),
            grade_accepted=bool(raw.get("grade_accepted", True)),
            sorted_quote_valid=bool(raw.get("sorted_quote_valid", True)),
            currency=raw.get("currency", "SAR"),
            lot_id=raw.get("lot_id", ""),
        )
        result = evaluate(inputs, today=datetime.now(UTC).date())
    except (ValueScanError, DomainError) as exc:
        _fail(request, 422, "VALUE_SCAN_INVALID", "VALIDATION_FAILURE", str(exc))
    return _envelope(
        request,
        {
            "sensitivity": True,
            "source_scan_id": row.id,
            "overrides": {"freight_per_lot": freight_per_lot, "yield_percent": yield_percent},
            "result": result.to_dict(),
            "note": "Recomputation only; the saved scan is unchanged.",
        },
    )
