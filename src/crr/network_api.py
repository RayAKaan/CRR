"""Scoped development integration. A watch is checked on read, never dispatched."""

import json
from hashlib import sha256

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from crr import recipient_api as api
from crr.api import _envelope, _fail
from crr.models import OutboxEvent
from crr.network_planning import Network, alerts, solve
from crr.planner_workspace import sample
from crr.recipient_service import _event, _find
from crr.resource_workspace import library

ROOT = "/v1/network"
router = APIRouter(prefix=ROOT)
WATCH = "network_watch_v1"
STOP = "network_stop_v1"


def example():
    terms = sample().routes[-1].model_dump(mode="json")
    lots = [
        dict(
            material_id=f"demo-material-{k}",
            supplier=f"S{i + 1}",
            current_net_sar_t="200",
            handling_sar_t="25",
        )
        for i, k in enumerate(("construction", "mining", "paper"))
    ]

    def bid(name, indices, plant, need, dispatch, avoided):
        return terms | dict(
            name=name,
            quote_reference="Q-" + name,
            processor=plant,
            application_id="demo-application-" + need,
            shared=len(indices) > 1,
            lots=[lots[i]["material_id"] for i in indices],
            dispatch_sar=dispatch,
            adverse_avoided_sar_output_t=avoided,
        )

    return Network.model_validate(
        dict(
            demo=True,
            lots=lots,
            plants=[
                dict(processor="P1", capacity_t="24", extra_t="0"),
                dict(processor="P2", capacity_t="12", extra_t="12"),
            ],
            needs=[
                dict(buyer="B1", application_id="demo-application-mining", demand_t="24"),
                dict(buyer="B2", application_id="demo-application-paper", demand_t="12"),
            ],
            bids=[
                bid("A", [0, 1], "P1", "mining", "2000", "680"),
                bid("B", [0], "P1", "mining", "0", "680"),
                bid("C", [1], "P2", "mining", "0", "680"),
                bid("D", [2], "P2", "paper", "1100", "680"),
            ],
        )
    )


def access(request, principal, watch=False, write=False):
    api.require(request, principal, api.WRITE if write else api.READ)
    tier = getattr(request.app.state, "network_plans", {}).get(principal.organization_id, "preview")
    if tier not in ("preview", "team") or (watch and tier != "team"):
        _fail(request, 403, "NETWORK_PLAN", "AUTHORIZATION", "Feature disabled.")
    return tier


def compute(request, db, principal, body):
    tier = access(request, principal)
    if tier == "preview" and len(body.bids) > 4:
        _fail(request, 403, "NETWORK_LIMIT", "AUTHORIZATION", "Preview supports four quotes.")
    now = api._now()
    records, _, _ = library(db, principal.organization_id, body.demo)
    if body.demo:
        records = [(r, p) for r, p in records if p.observed <= now.date() <= p.valid_through]
    return solve(body, records, now.date())


def owned(db, principal, ref):
    org = principal.organization_id
    event = _find(db, org, WATCH, ref)
    if not event or event.actor_id != principal.actor_id or _find(db, org, STOP, ref):
        return None
    return event


def record(db, principal, kind, ref, payload):
    org = principal.organization_id
    try:
        _event(db, org, principal.actor_id, api._now(), kind, ref, payload)
        db.commit()
    except IntegrityError:
        db.rollback()
        if not _find(db, org, kind, ref):
            raise


def save(request, db, principal, body, *, parent=None):
    access(request, principal, True, True)
    from crr import invited

    if parent:
        get_watch(request, db, principal, parent)
    data = body.model_dump(mode="json")
    identity = json.dumps([principal.organization_id, principal.actor_id, data], sort_keys=True)
    ref = "nw_" + sha256(identity.encode()).hexdigest()
    org = principal.organization_id
    if _find(db, org, STOP, ref):
        _fail(request, 409, "STOPPED", "CONFLICT", "Use a new quote revision.")
    if not owned(db, principal, ref):
        report = compute(request, db, principal, body)
        payload = {"inputs": data, "baseline": report["best"]}
        if invited.enabled(request):
            # Freeze the engine output for the owner. A later recheck never
            # replaces this forecast or grants reviewers access to private terms.
            payload["snapshot"] = report
            if parent:
                payload["previous"] = parent
        record(db, principal, WATCH, ref, payload)
    return ref


def get_watch(request, db, principal, ref):
    access(request, principal, True)
    event = owned(db, principal, ref)
    if not event:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Watch unavailable.")
    return event


def stop(request, db, principal, ref):
    access(request, principal, True, True)
    event = _find(db, principal.organization_id, WATCH, ref)
    if not event or event.actor_id != principal.actor_id:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Watch unavailable.")
    if not _find(db, principal.organization_id, STOP, ref):
        record(db, principal, STOP, ref, {})
    return {"stopped": True}


def check(request, db, principal, ref):
    event = get_watch(request, db, principal, ref)
    try:
        current = compute(request, db, principal, Network.model_validate(event.payload["inputs"]))
    except LookupError:
        current = None
    return dict(
        ref=ref,
        created=event.occurred_at.isoformat(),
        baseline=event.payload["baseline"],
        alerts=alerts(event.payload["baseline"], current),
        current=current,
        authorization="NONE",
    )


def listing(request, db, principal):
    access(request, principal, True)
    org = principal.organization_id
    stopped = select(OutboxEvent.aggregate_id).where(
        OutboxEvent.organization_id == org, OutboxEvent.aggregate_type == STOP
    )
    q = (
        select(OutboxEvent.aggregate_id)
        .where(
            OutboxEvent.organization_id == org,
            OutboxEvent.actor_id == principal.actor_id,
            OutboxEvent.aggregate_type == WATCH,
            OutboxEvent.aggregate_id.not_in(stopped),
        )
        .order_by(OutboxEvent.occurred_at.desc(), OutboxEvent.id)
        .limit(51)
    )
    refs = db.scalars(q).all()
    return {"active": refs[:50], "truncated": len(refs) > 50}


def response(request, data):
    return JSONResponse(_envelope(request, data), headers={"Cache-Control": "no-store"})


@router.get("/example")
def template(request: Request, principal: api.Caller):
    access(request, principal)
    return response(request, example().model_dump(mode="json"))


@router.post("/preview")
def preview(request: Request, db: api.DB, principal: api.Caller, body: Network):
    try:
        return response(request, compute(request, db, principal, body))
    except (ValueError, LookupError):
        _fail(request, 422, "NETWORK_INPUT", "VALIDATION", "Check batches and active profiles.")


@router.post("/watches")
def create(request: Request, db: api.DB, principal: api.Caller, body: Network):
    try:
        return response(request, {"ref": save(request, db, principal, body)})
    except (ValueError, LookupError):
        _fail(request, 422, "NETWORK_INPUT", "VALIDATION", "Check batches and active profiles.")


@router.get("/watches")
def watches(request: Request, db: api.DB, principal: api.Caller):
    return response(request, listing(request, db, principal))


@router.get("/watches/{ref}")
def status(request: Request, db: api.DB, principal: api.Caller, ref: str):
    return response(request, check(request, db, principal, ref))


@router.delete("/watches/{ref}")
def disable(request: Request, db: api.DB, principal: api.Caller, ref: str):
    return response(request, stop(request, db, principal, ref))
