"""Find direct-use leads from explicitly shared synthetic demand. Never invent a quote."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.demand_model import Demand
from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity, UnitRegistry
from crr.recipient_screen import (
    MAX_RECIPIENTS,
    Amount,
    Lot,
    Reading,
    Recipient,
    Record,
    Report,
    Text,
    Tonnes,
)

PAGE = 25
UNAVAILABLE = "Demand changed or unavailable. Search again before submitting quotes."


class Search(Record):
    family: Text
    subfamily: Text
    grade: Text
    physical_form: Text
    tonnes: Tonnes

    @field_validator("tonnes")
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("Quantity must be positive.")
        return value


class Profile(Record):
    """Only these public-to-tenant fields may flow into comparison records."""

    recipient: Text
    site: Text
    application: Text
    specification: Text
    family: Text
    grade: Text
    physical_form: Text
    property_code: Text
    unit: Text
    method: Text
    bound: Literal["min", "max"]
    limit: Reading
    reference: Text


class Quote(Record):
    demand_id: Text
    version: int = Field(strict=True, ge=1)
    capacity_t: Tonnes
    price_sar_t: Amount
    handling_sar_t: Amount
    freight_sar: Amount
    qa_sar: Amount
    quote_through: date


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lot: Lot
    report: Report
    quotes: list[Quote] = Field(min_length=1, max_length=MAX_RECIPIENTS)


def _profile(demand: Demand) -> Profile | None:
    provenance = demand.provenance
    if (
        provenance.get("source_type") != "SYNTHETIC"
        or provenance.get("share_for_recipient_comparison") is not True
    ):
        return None
    try:
        return Profile.model_validate(provenance.get("recipient_discovery_v1"))
    except ValidationError:
        return None


def _screen(
    d: Demand, p: Profile, lot: Search | Lot, registry: UnitRegistry, now: datetime
) -> dict:
    issues = []
    if d.status != "ACTIVE":
        issues.append("DEMAND_INACTIVE")
    if now < d.timing_start:
        issues.append("WINDOW_NOT_OPEN")
    if now >= d.timing_end:
        issues.append("WINDOW_CLOSED")
    if d.required_state != lot.subfamily:
        issues.append("STATE_MISMATCH")
    for field in ("family", "grade", "physical_form"):
        if getattr(lot, field) != getattr(p, field):
            issues.append(f"{field.upper()}_MISMATCH")
    # No attempt to interpret arbitrary extension fields as permission or compatibility.
    if (
        d.location_constraints
        or d.pricing_constraints
        or d.certifications
        or d.regulatory_constraints
        or d.substitutions
        or d.recurrence
        or d.quality_requirements not in ({}, {"required_keys": [p.property_code]})
    ):
        issues.append("ADDITIONAL_REQUIREMENTS")
    minimum = remaining = None
    try:

        def tonnes(amount):
            return registry.convert(Quantity(amount, d.unit, d.unit_registry_version), "t").value

        low, available, high = map(
            tonnes, (d.quantity_min_value, d.remaining_quantity_value, d.quantity_max_value)
        )
        if not low <= available <= high:
            issues.append("INVALID_QUANTITY_BOUNDS")
        if Decimal(lot.tonnes) < low:
            issues.append("BELOW_MINIMUM")
        if Decimal(lot.tonnes) > available:
            issues.append("INSUFFICIENT_DEMAND")
        minimum, remaining = format(low, "f"), format(available, "f")
    except DomainError:
        issues.append("UNIT_UNRESOLVED")
    return {
        "demand_id": d.id,
        "version": d.version,
        "profile": p.model_dump(),
        "minimum_t": minimum,
        "remaining_t": remaining,
        "opens": d.timing_start.isoformat(),
        "closes": d.timing_end.isoformat(),
        "blockers": issues,
        "status": "BLOCKED" if issues else "REQUEST_QUOTE",
    }


def search(
    db: Session,
    org: str,
    lot: Search,
    registry: UnitRegistry,
    now: datetime,
    after: str | None = None,
):
    stmt = select(Demand).where(
        Demand.organization_id == org, Demand.required_state == lot.subfamily
    )
    if after is not None:
        stmt = stmt.where(Demand.id > after)
    demands = db.scalars(stmt.order_by(Demand.id).limit(PAGE + 1)).all()
    from crr.industrial_sources import ideas, supported_demands

    supported = supported_demands(db, org, demands)
    results = []
    for d in demands[:PAGE]:
        if d.id not in supported:
            continue
        profile = _profile(d)
        if profile:
            results.append(_screen(d, profile, lot, registry, now))
    results.sort(key=lambda row: bool(row["blockers"]))
    return {
        "synthetic": True,
        "authorization": "NONE",
        "as_of": now.isoformat(),
        "coverage": {
            "scanned": min(len(demands), PAGE),
            "skipped": min(len(demands), PAGE) - len(results),
            "next_cursor": demands[PAGE - 1].id if len(demands) > PAGE else None,
        },
        "results": results,
        "use_ideas": ideas(db, org, lot, now),
    }


def _load(db, org, ids, *, lock=False):
    stmt = select(Demand).where(Demand.organization_id == org, Demand.id.in_(ids))
    if lock:
        # PostgreSQL keeps revisions stable until comparison or review commit.
        stmt = stmt.order_by(Demand.id).with_for_update(read=True)
    from crr.industrial_sources import supported_demands

    demands = db.scalars(stmt.execution_options(populate_existing=True)).all()
    supported = supported_demands(db, org, demands)
    return {d.id: d for d in demands if d.id in supported}


def resolve(db, org, body: Submission, registry, now):
    """Resolve canonical profiles server-side. Caller supplies commercial terms only."""
    demands = _load(db, org, [q.demand_id for q in body.quotes], lock=True)
    if len(demands) != len(body.quotes):
        raise DomainError(UNAVAILABLE)
    rows, sources, seen = [], [], set()
    for q in body.quotes:
        d = demands[q.demand_id]
        p = _profile(d)
        if not p or d.version != q.version or _screen(d, p, body.lot, registry, now)["blockers"]:
            raise DomainError(UNAVAILABLE)
        key = (p.recipient.casefold(), p.site.casefold(), p.application.casefold())
        if key in seen:
            raise DomainError("Select only one demand for each recipient, site and application.")
        seen.add(key)
        rows.append(
            Recipient(
                subfamily=d.required_state,
                **p.model_dump(exclude={"reference"}),
                **q.model_dump(exclude={"demand_id", "version"}),
            )
        )
        sources.append({"demand_id": d.id, "version": d.version, "reference": p.reference})
    return rows, sources


def refresh(db, org, sources, lot, registry, now, *, lock=False):
    """Only a current, unchanged, eligible demand can support a linked quote."""
    demands = _load(db, org, [s["demand_id"] for s in sources], lock=lock)
    issues = {}
    for s in sources:
        d = demands.get(s["demand_id"])
        p = _profile(d) if d else None
        if not d or not p or d.version != s["version"]:
            issues[s["demand_id"]] = ["DEMAND_CHANGED_OR_UNAVAILABLE"]
        else:
            issues[d.id] = _screen(d, p, lot, registry, now)["blockers"]
    return issues


def named_materials(db, org):
    """Material descriptions only, from canonical, explicitly shared demand."""
    from crr.industrial_sources import supported_demands

    demands = db.scalars(
        select(Demand)
        .where(Demand.organization_id == org, Demand.status == "ACTIVE")
        .order_by(Demand.id)
        .limit(100)
    ).all()
    permitted = supported_demands(db, org, demands)
    options = {}
    for demand in demands:
        if demand.id not in permitted or not (profile := _profile(demand)):
            continue
        fields = dict(
            family=profile.family,
            subfamily=demand.required_state,
            grade=profile.grade,
            physical_form=profile.physical_form,
        )
        label = " · ".join(fields.values()).replace("_", " ")
        options.setdefault(tuple(fields.values()), (label, fields))
    return sorted(options.values(), key=lambda pair: pair[0])
