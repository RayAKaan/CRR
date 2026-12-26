"""Tenant-local source inbox. A use idea alone must never turn into demand."""

from __future__ import annotations

import csv
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from hashlib import sha256
from io import StringIO
from typing import Literal

from pydantic import Field, ValidationError, model_validator
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased

from crr import knowledge_service
from crr.api import _body_hash
from crr.demand_api import _emit, stage_demand
from crr.demand_model import Demand
from crr.demand_schemas import DemandInput
from crr.domain.errors import DomainError
from crr.knowledge_model import KnowledgeEntry
from crr.models import OutboxEvent
from crr.recipient_discovery import Profile
from crr.recipient_screen import Reading, Record, Text, Tonnes
from crr.recipient_service import _event, _find

INTAKE = "industrial_source"
DECISION = "industrial_source_review"
WITHDRAW = "industrial_source_withdrawal"
MAX_ROWS = 25


class Source(Record):
    reference: Text
    revision: str = Field(pattern=r"^[1-9][0-9]{0,5}$")
    issuer: Text
    observed: date
    valid_through: date
    kind: Literal["USE", "REQUEST"]
    family: Text
    subfamily: Text
    grade: Text
    physical_form: Text
    application: Text
    evidence_needed: Text
    recipient: Text | None = None
    site: Text | None = None
    specification: Text | None = None
    minimum_t: Tonnes | None = None
    requested_t: Tonnes | None = None
    property_code: Text | None = None
    method: Text | None = None
    unit: Text | None = None
    bound: Literal["min", "max"] | None = None
    limit: Reading | None = None

    @model_validator(mode="after")
    def complete(self):
        missing = [key for key in REQUEST_FIELDS if getattr(self, key) is None]
        if self.valid_through < self.observed or self.valid_through == date.max:
            raise ValueError("Invalid validity period.")
        if self.kind == "USE":
            if len(missing) != len(REQUEST_FIELDS):
                raise ValueError("Leave recipient and quantity fields empty for a use idea.")
        elif missing:
            raise ValueError("Request missing " + ", ".join(missing))
        elif (
            not Decimal(str(self.minimum_t)) <= Decimal(str(self.requested_t))
            or Decimal(str(self.requested_t)) <= 0
        ):
            raise ValueError("Requested tonnes must be positive and at least the minimum.")
        return self


COLUMNS = list(Source.model_fields)
REQUEST_FIELDS = COLUMNS[COLUMNS.index("recipient") :]


class Action(Record):
    decision: Literal["accept", "reject", "withdraw"]
    reason: str = Field(min_length=1, max_length=500)


def parse(raw: str, today: date) -> list[Source]:
    if len(raw.encode()) > 64000:
        raise DomainError("Use a UTF-8 CSV up to 64000 bytes.")
    reader = csv.reader(StringIO(raw.removeprefix("\ufeff"), newline=""), strict=True)
    seen = set()
    rows: list[Source] = []
    try:
        if next(reader, None) != COLUMNS:
            raise DomainError("Use the template header in its original order.")
        for values in reader:
            if not values:
                continue
            if len(values) != len(COLUMNS) or len(rows) >= MAX_ROWS:
                raise DomainError(f"Line {reader.line_num}: check column count and 25-row limit.")
            try:
                row = Source.model_validate(
                    dict(zip(COLUMNS, [x.strip() or None for x in values], strict=True))
                )
            except ValidationError as exc:
                bad = ", ".join(" ".join(map(str, e["loc"])) or e["msg"] for e in exc.errors())
                raise DomainError(f"Line {reader.line_num}: {bad}") from None
            if row.reference.casefold() in seen:
                raise DomainError("Submit just one revision per reference in each file.")
            if not row.observed <= today <= row.valid_through:
                raise DomainError(
                    f"Line {reader.line_num}: observation is future or already expired."
                )
            seen.add(row.reference.casefold())
            rows.append(row)
    except csv.Error as exc:
        raise DomainError(f"Invalid CSV near line {reader.line_num}.") from exc
    if not rows:
        raise DomainError("Add at least one record.")
    return rows


def _key(org, reference):
    return "src_" + sha256(f"{org}\0{reference.casefold()}".encode()).hexdigest()


def _receipt(org, row):
    return _key(org, row.reference) + "_" + row.revision


def _rows(db, org, ids):
    return {
        r.record_id: r
        for r in db.scalars(
            select(KnowledgeEntry).where(
                KnowledgeEntry.organization_id == org,
                KnowledgeEntry.kind == "RESEARCH_SOURCE",
                KnowledgeEntry.record_id.in_(ids),
            )
        )
    }


def _events(db, org, ids):
    return {
        (e.aggregate_type, e.aggregate_id): e
        for e in db.scalars(
            select(OutboxEvent).where(
                OutboxEvent.organization_id == org,
                OutboxEvent.aggregate_type.in_([DECISION, WITHDRAW]),
                OutboxEvent.aggregate_id.in_(ids),
            )
        )
    }


def _view(entry, events, now):
    rec = entry.record_id
    review = events.get((DECISION, rec))
    withdrawal = events.get((WITHDRAW, rec))
    src = entry.content["industrial_source_v1"]
    if withdrawal:
        status = "WITHDRAWN"
    elif review and review.payload["decision"] == "reject":
        status = "REJECTED"
    elif entry.state != "SYNTHETIC":
        status = "UNAVAILABLE"
    elif now.date().isoformat() > src["valid_through"]:
        status = "EXPIRED"
    elif review:
        status = "ACCEPTED"
    else:
        status = "PENDING"
    return {
        "record_id": rec,
        "status": status,
        "source": src,
        "submitted_by": entry.created_by,
        "reviewed_by": review.actor_id if review else None,
        "review_reason": review.payload["reason"] if review else None,
        "withdrawal_reason": withdrawal.payload["reason"] if withdrawal else None,
        "demand_id": review.payload.get("demand_id") if review else None,
    }


def inbox(db, org, now, *, after=None, lot=None, query="", pending=False):
    if len(query) > 80:
        raise DomainError("Use up to 80 characters to search.")
    src = KnowledgeEntry.content["industrial_source_v1"]
    review = aliased(OutboxEvent)
    withdrawal = aliased(OutboxEvent)
    decision = select(review.id).where(
        review.organization_id == org,
        review.aggregate_type == DECISION,
        review.aggregate_id == KnowledgeEntry.record_id,
    )
    withdrawn = select(withdrawal.id).where(
        withdrawal.organization_id == org,
        withdrawal.aggregate_type == WITHDRAW,
        withdrawal.aggregate_id == KnowledgeEntry.record_id,
    )

    stmt = (
        select(KnowledgeEntry)
        .join(
            OutboxEvent,
            (OutboxEvent.organization_id == KnowledgeEntry.organization_id)
            & (OutboxEvent.correlation_id == KnowledgeEntry.record_id)
            & (OutboxEvent.aggregate_type == INTAKE),
        )
        .where(KnowledgeEntry.organization_id == org, KnowledgeEntry.kind == "RESEARCH_SOURCE")
    )
    if query.strip():
        fields = (
            KnowledgeEntry.title,
            KnowledgeEntry.source_identity,
            KnowledgeEntry.family,
            KnowledgeEntry.subfamily,
            src["issuer"].as_string(),
            src["recipient"].as_string(),
            src["site"].as_string(),
        )
        stmt = stmt.where(
            or_(*(field.icontains(query.strip(), autoescape=True) for field in fields))
        )
    if pending or lot:
        stmt = stmt.where(
            KnowledgeEntry.state == "SYNTHETIC",
            src["valid_through"].as_string() >= now.date().isoformat(),
        )
    if pending:
        stmt = stmt.where(~decision.exists())
    if lot:
        stmt = stmt.where(
            src["kind"].as_string() == "USE",
            decision.where(review.payload["decision"].as_string() == "accept").exists(),
            ~withdrawn.exists(),
            KnowledgeEntry.family == lot.family,
            KnowledgeEntry.subfamily == lot.subfamily,
            KnowledgeEntry.grade == lot.grade,
            KnowledgeEntry.physical_form == lot.physical_form,
        )
    if after:
        cursor = db.scalar(stmt.where(KnowledgeEntry.record_id == after))
        if not cursor:
            raise DomainError("Invalid source page.")
        stmt = stmt.where(
            (KnowledgeEntry.created_at < cursor.created_at)
            | (
                (KnowledgeEntry.created_at == cursor.created_at)
                & (KnowledgeEntry.record_id < after)
            )
        )
    entries = db.scalars(
        stmt.order_by(KnowledgeEntry.created_at.desc(), KnowledgeEntry.record_id.desc()).limit(
            MAX_ROWS + 1
        )
    ).all()
    events = _events(db, org, [e.record_id for e in entries])
    return {
        "items": [_view(e, events, now) for e in entries[:MAX_ROWS]],
        "next_cursor": entries[MAX_ROWS - 1].record_id if len(entries) > MAX_ROWS else None,
    }


def submit(db, principal, rows, now):
    org, actor = principal.organization_id, principal.actor_id
    ids = {}
    for row in sorted(rows, key=lambda r: r.reference.casefold()):
        receipt = _receipt(org, row)
        payload = row.model_dump(mode="json")
        prior = _find(db, org, INTAKE, receipt)
        if prior:
            if prior.actor_id != actor or prior.payload["digest"] != _body_hash(payload):
                raise DomainError("Reference and revision already used with different input.")
            ids[row.reference] = prior.correlation_id
            continue
        key = _key(org, row.reference)
        previous = db.scalar(
            select(KnowledgeEntry)
            .where(
                KnowledgeEntry.organization_id == org,
                KnowledgeEntry.kind == "RESEARCH_SOURCE",
                KnowledgeEntry.entry_id == key,
            )
            .order_by(KnowledgeEntry.revision.desc())
            .limit(1)
            .with_for_update()
        )
        if int(row.revision) != (previous.revision + 1 if previous else 1):
            raise DomainError("Start at revision 1 and increment each revision by one.")
        if previous:
            if not db.scalar(
                select(OutboxEvent.id).where(
                    OutboxEvent.organization_id == org,
                    OutboxEvent.aggregate_type == INTAKE,
                    OutboxEvent.correlation_id == previous.record_id,
                )
            ):
                raise DomainError("Reference unavailable.")
            events = _events(db, org, [previous.record_id])
            if _view(previous, events, now)["status"] not in {"REJECTED", "WITHDRAWN", "EXPIRED"}:
                raise DomainError("Reject or withdraw the prior revision before replacing it.")
        entry = knowledge_service.create_entry(
            db,
            org=org,
            actor=actor,
            entry_id=key,
            kind="RESEARCH_SOURCE",
            state="SYNTHETIC",
            title=row.application,
            family=row.family,
            subfamily=row.subfamily,
            grade=row.grade,
            physical_form=row.physical_form,
            source_identity=row.reference,
            source_revision=row.revision,
            access_date=now.date().isoformat(),
            content={"industrial_source_v1": payload},
            now=now,
        )
        _event(
            db,
            org,
            actor,
            now,
            INTAKE,
            receipt,
            {"digest": _body_hash(payload)},
            correlation=entry.record_id,
        )
        ids[row.reference] = entry.record_id
    return [ids[r.reference] for r in rows]


def _stage_request(request, db, principal, record, row):
    profile = Profile.model_validate(row.model_dump(include=set(Profile.model_fields)))
    did = "isrc_" + record
    body = DemandInput(
        id=did,
        required_state=row.subfamily,
        quantity_min=row.minimum_t,
        quantity_target=row.requested_t,
        quantity_max=row.requested_t,
        unit="t",
        unit_registry_version=request.app.state.unit_registry.version,
        status="ACTIVE",
        timing_start=datetime.combine(row.observed, time.min, UTC),
        timing_end=datetime.combine(row.valid_through + timedelta(days=1), time.min, UTC),
        quality_requirements={"required_keys": [row.property_code]},
        provenance={
            "source_type": "SYNTHETIC",
            "share_for_recipient_comparison": True,
            "recipient_discovery_v1": profile.model_dump(),
            "industrial_source_record": record,
        },
    )
    stage_demand(body, request, db, principal, did, _body_hash(body.model_dump(mode="json")))
    return did


def decide(request, db, principal, record, body, now):
    org, actor = principal.organization_id, principal.actor_id
    if actor not in request.app.state.synthetic_reviewers:
        raise DomainError("Configured reviewer required.")
    entry = db.scalar(
        select(KnowledgeEntry)
        .where(
            KnowledgeEntry.organization_id == org,
            KnowledgeEntry.kind == "RESEARCH_SOURCE",
            KnowledgeEntry.record_id == record,
        )
        .with_for_update()
    )
    if not entry or "industrial_source_v1" not in entry.content or entry.created_by == actor:
        raise DomainError("Source unavailable for this reviewer.")
    try:
        row = Source.model_validate(entry.content["industrial_source_v1"])
    except ValidationError:
        raise DomainError("Invalid source record.") from None
    receipt = _find(db, org, INTAKE, _receipt(org, row))
    if (
        not receipt
        or receipt.correlation_id != record
        or receipt.payload["digest"] != _body_hash(row.model_dump(mode="json"))
    ):
        raise DomainError("Missing source receipt.")
    events = _events(db, org, [record])
    view = _view(entry, events, now)
    kind = WITHDRAW if body.decision == "withdraw" else DECISION
    previous = events.get((kind, record))
    if previous:
        if previous.actor_id == actor and all(
            previous.payload[k] == v for k, v in body.model_dump().items()
        ):
            return view
        raise DomainError("Decision already recorded.")
    payload = body.model_dump()
    if kind == WITHDRAW:
        if view["status"] != "ACCEPTED":
            raise DomainError("Only an accepted source can be withdrawn.")
        if did := view["demand_id"]:
            changed = db.execute(
                update(Demand)
                .where(
                    Demand.organization_id == org,
                    Demand.id == did,
                    Demand.status == "ACTIVE",
                    Demand.version == 1,
                )
                .values(status="CANCELLED", version=2, updated_at=now)
            )
            if changed.rowcount != 1:
                raise DomainError("Demand revision changed. Reconcile before withdrawing.")
            _emit(
                db,
                request,
                org,
                actor,
                "demand.cancelled",
                did,
                2,
                {"demand_id": did, "status": "CANCELLED"},
                "withdraw_" + record,
            )
    elif view["status"] != "PENDING":
        raise DomainError("Only a current pending revision can be reviewed.")
    elif body.decision == "accept" and row.kind == "REQUEST":
        payload["demand_id"] = _stage_request(request, db, principal, record, row)
    _event(db, org, actor, now, kind, record, payload)
    return _view(entry, _events(db, org, [record]), now)


def commit(db, operation):
    for attempt in range(2):
        try:
            result = operation()
            db.commit()
            return result
        except IntegrityError:
            db.rollback()
            if attempt:
                raise DomainError("Concurrent source change. Refresh and retry.") from None
        except (DomainError, ValidationError):
            db.rollback()
            raise


def supported_demands(db, org, demands):
    """A linked request needs a current source and the original independent decision."""
    managed = {
        d.id: d
        for d in demands
        if d.id.startswith("isrc_kn_") or "industrial_source_record" in d.provenance
    }
    ordinary = {d.id for d in demands} - managed.keys()
    if not managed:
        return ordinary
    ids = [did[5:] for did in managed]
    records = _rows(db, org, ids)
    events = _events(db, org, ids)
    return ordinary | {
        did
        for did, d in managed.items()
        if d.version == 1
        and did.startswith("isrc_kn_")
        and d.provenance.get("industrial_source_record") == did[5:]
        and (entry := records.get(did[5:]))
        and entry.state == "SYNTHETIC"
        and (review := events.get((DECISION, entry.record_id)))
        and review.actor_id != entry.created_by
        and review.payload.get("demand_id") == did
        and (WITHDRAW, entry.record_id) not in events
    }


def ideas(db, org, lot, now):
    page = inbox(db, org, now, lot=lot)
    return {
        "truncated": bool(page["next_cursor"]),
        "items": [
            {
                k: r["source"][k]
                for k in (
                    "reference",
                    "revision",
                    "application",
                    "evidence_needed",
                    "valid_through",
                )
            }
            for r in page["items"]
            if r["status"] == "ACCEPTED" and r["source"]["kind"] == "USE"
        ],
    }
