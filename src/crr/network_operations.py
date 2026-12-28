"""Scoped synthetic quote exchange and opt-in server-side watch checks."""

import asyncio
import csv
import json
import logging
from contextlib import asynccontextmanager
from hashlib import sha256
from io import StringIO
from types import SimpleNamespace

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from crr import network_api as service
from crr import recipient_api as api
from crr.api import Principal, _fail
from crr.models import Actor, APIKey, OutboxEvent
from crr.network_planning import Network
from crr.recipient_service import _event
from crr.security import key_is_usable

router = APIRouter(prefix="/v1/network")
CHANGE = "network_alert_v1"
HEADER = [
    "quote_reference",
    "revision",
    "observed",
    "quote_through",
    "price_sar_input_t",
    "max_input_t",
    "max_output_t",
]
logger = logging.getLogger(__name__)


class Import(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv_text: str = Field(min_length=1, max_length=32000)


def revised(inputs, text):
    """Apply a complete set by quote identity. Leave the source snapshot untouched."""
    body = Network.model_validate(inputs).model_dump(mode="json")
    bids = {b["quote_reference"]: b for b in body["bids"]}
    reader = csv.reader(StringIO(text.removeprefix("\ufeff")), strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("Unexpected columns")
    for row in reader:
        if len(row) != len(HEADER) or row[0] not in bids:
            raise ValueError("Expected one row per reference")
        bid = bids.pop(row[0])
        if row[1].strip().casefold() in {
            k.casefold() for k in (b["quote_reference"] for b in inputs["bids"])
        }:
            raise ValueError("New reference required")
        bid.update(zip(HEADER[2:], row[2:], strict=True))
        bid["quote_reference"] = row[1]
    if bids:
        raise ValueError("Incomplete set")
    updated = Network.model_validate(body)
    for old, new in zip(inputs["bids"], updated.bids, strict=True):
        if new.observed.isoformat() < old["observed"]:
            raise ValueError("Older issue date")
    return updated


def revision(request, db, principal, ref, text):
    original = service.get_watch(request, db, principal, ref)
    body = revised(original.payload["inputs"], text)
    report = service.compute(request, db, principal, body)
    return {
        "plan": body.model_dump(mode="json"),
        "report": report,
        "source": ref,
        "baseline": original.payload["baseline"],
    }


@router.post("/watches/{ref}/reprice")
def reprice(request: Request, db: api.DB, principal: api.Caller, ref: str, body: Import):
    try:
        return service.response(request, revision(request, db, principal, ref, body.csv_text))
    except (ValueError, LookupError, csv.Error):
        _fail(request, 422, "QUOTE_SET", "VALIDATION", "Check all references, dates and amounts.")


def history(db, principal, ref, limit=20):
    return db.scalars(
        select(OutboxEvent)
        .where(
            OutboxEvent.organization_id == principal.organization_id,
            OutboxEvent.actor_id == principal.actor_id,
            OutboxEvent.aggregate_type == CHANGE,
            OutboxEvent.correlation_id == ref,
        )
        .order_by(OutboxEvent.occurred_at.desc(), OutboxEvent.id.desc())
        .limit(limit)
    ).all()


def events(db, principal, ref):
    return [{"at": x.occurred_at.isoformat(), **x.payload} for x in history(db, principal, ref)]


@router.get("/watches/{ref}/history")
def audit(request: Request, db: api.DB, principal: api.Caller, ref: str):
    service.get_watch(request, db, principal, ref)
    return service.response(request, events(db, principal, ref))


def inspect_watch(app, db, org, ref):
    source = service._find(db, org, service.WATCH, ref)
    actor = db.get(Actor, source.actor_id)
    if not actor or actor.organization_id != org or not actor.active:
        return "paused"
    now = api._now()
    provider = getattr(app.state, "nazmak", None)
    if provider:
        # A scheduled check on an existing watch needs current operator authority.
        # Never fall back to integration keys in account mode.
        from crr import identity
        from crr.models import Membership

        member = db.scalar(
            select(Membership).where(
                Membership.organization_id == org,
                Membership.actor_id == actor.id,
                Membership.issuer == provider.url,
                Membership.role == "operator",
            )
        )
        if not member or not identity.active(db, org, actor.id):
            return "paused"
        principal = Principal(org, actor.id, list(api.WRITE))
    else:
        keys = db.scalars(
            select(APIKey).where(APIKey.organization_id == org, APIKey.actor_id == actor.id)
        )
        key = next(
            (
                k
                for k in keys
                if key_is_usable(k, now) and ("admin:*" in k.scopes or api.WRITE.issubset(k.scopes))
            ),
            None,
        )
        if not key:
            return "paused"
        principal = Principal(org, actor.id, key.scopes)
    if not service.owned(db, principal, ref):
        return "paused"
    data = service.check(SimpleNamespace(app=app), db, principal, ref)
    current = data["current"]
    payload = {"alerts": data["alerts"], "best": current["best"] if current else None}
    last = history(db, principal, ref, 1)
    if last and last[0].payload == payload:
        return "unchanged"
    previous = last[0].aggregate_id if last else ""
    identity = json.dumps([org, ref, previous, payload], sort_keys=True)
    digest = sha256(identity.encode()).hexdigest()
    _event(db, org, actor.id, now, CHANGE, digest, payload, correlation=ref)
    db.commit()
    return "changed"


def sweep(app):
    org = app.state.catalogue_development_tenant
    counts = dict(changed=0, unchanged=0, paused=0, failed=0)
    if not org or app.state.network_plans.get(org) != "team":
        return counts
    factory = app.state.session_factory
    cursor = ""
    stop = select(OutboxEvent.aggregate_id).where(
        OutboxEvent.organization_id == org, OutboxEvent.aggregate_type == service.STOP
    )
    while True:
        with factory() as db:
            refs = db.scalars(
                select(OutboxEvent.aggregate_id)
                .where(
                    OutboxEvent.organization_id == org,
                    OutboxEvent.aggregate_type == service.WATCH,
                    OutboxEvent.aggregate_id > cursor,
                    OutboxEvent.aggregate_id.not_in(stop),
                )
                .order_by(OutboxEvent.aggregate_id)
                .limit(50)
            ).all()
        if not refs:
            return counts
        for ref in refs:
            try:
                with factory() as db:
                    counts[inspect_watch(app, db, org, ref)] += 1
            except Exception:
                logger.error("Network watch check failed. Retrying next sweep.")
                counts["failed"] += 1
        cursor = refs[-1]


def install_monitor(app, seconds=60):
    """One scheduler per explicitly configured demo server. No saved credentials."""
    original = app.router.lifespan_context
    app.state.network_health = {"status": "starting"}

    async def run(stop):
        while not stop.is_set():
            try:
                result = await asyncio.to_thread(sweep, app)
                status = "degraded" if result["failed"] or result["paused"] else "ok"
                app.state.network_health = {"status": status, "checked": api._now().isoformat()}
            except Exception:
                logger.error("Network sweep unavailable.")
                app.state.network_health = {"status": "failed"}
            try:
                await asyncio.wait_for(stop.wait(), seconds)
            except TimeoutError:
                pass

    @asynccontextmanager
    async def lifespan(application):
        async with original(application) as state:
            stop = asyncio.Event()
            task = asyncio.create_task(run(stop))
            try:
                yield state
            finally:
                stop.set()
                await task

    app.router.lifespan_context = lifespan
