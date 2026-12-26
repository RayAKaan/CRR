"""Synthetic shadow study. Submissions disclose a summary to the designated reviewer."""

from decimal import Decimal as D
from hashlib import sha256
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased

from crr import network_api as network
from crr import recipient_api as api
from crr.api import _fail
from crr.models import OutboxEvent
from crr.opportunity_planner import Signed
from crr.recipient_screen import Amount, Record, Text
from crr.recipient_service import _event, _find

router = APIRouter(prefix="/v1/pilot-outcomes")
CASE = "shadow_outcome_v1"
EVIDENCE = "shadow_evidence_v1"
REVIEW = "shadow_review_v1"


class Observation(Record):
    disposition: Literal["switch", "keep", "abstain"]
    supplier_before: Signed
    supplier_after: Signed
    buyer_before: Amount
    buyer_after: Amount
    review_cost: Amount
    fee: Amount
    evidence: Text
    share_with_reviewer: Literal["synthetic-summary"]

    @model_validator(mode="after")
    def unchanged(self):
        if self.disposition != "switch" and (
            D(self.supplier_before) != D(self.supplier_after)
            or D(self.buyer_before) != D(self.buyer_after)
        ):
            raise ValueError("Unchanged routes cannot claim operating changes.")
        return self


class Decision(Record):
    decision: Literal["accept", "reject"]
    reason: Text


def reconcile(body, forecast):
    supplier = D(body.supplier_after) - D(body.supplier_before)
    buyer = D(body.buyer_before) - D(body.buyer_after)
    gross = supplier + buyer
    program = D(body.review_cost) + D(body.fee)
    net = gross - program
    return dict(
        supplier_sar=str(supplier),
        buyer_sar=str(buyer),
        gross_sar=str(gross),
        program_sar=str(program),
        net_sar=str(net),
        forecast_sar=forecast,
        variance_before_program_sar=str(gross - D(forecast)),
        break_even_fee_sar=str(gross - D(body.review_cost)),
        return_multiple=str(round(net / program, 4)) if program else None,
        either_party_loses=min(supplier, buyer) < 0,
    )


def conflict(request):
    _fail(request, 409, "PILOT_CONFLICT", "CONFLICT", "Existing submission, evidence or decision.")


def persist(request, db, p, kind, ref, payload, claim=None):
    org = p.organization_id
    try:
        if claim:
            _event(db, org, p.actor_id, api._now(), EVIDENCE, claim, {"case": ref})
        _event(db, org, p.actor_id, api._now(), kind, ref, payload)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _find(db, org, kind, ref)
        if not existing or existing.actor_id != p.actor_id or existing.payload != payload:
            conflict(request)
    return payload


def submit(request, db, p, ref, body):
    network.access(request, p, True, True)
    watch = network.get_watch(request, db, p, ref)
    baseline = watch.payload["baseline"]
    if body.disposition == "switch" and not baseline["selected"]:
        _fail(request, 422, "NO_SELECTION", "VALIDATION", "No proposed switch.")
    data = {
        "inputs": body.model_dump(),
        "summary": reconcile(body, baseline["downside_sar"]),
        "synthetic": True,
        "authorization": "NONE",
    }
    claim = sha256((p.organization_id + "|" + body.evidence.casefold()).encode()).hexdigest()
    return persist(request, db, p, CASE, ref, data, claim)


def reviewer(request, p):
    return p.actor_id in request.app.state.synthetic_reviewers and (
        "admin:*" in p.scopes or api.REVIEW <= p.scopes
    )


def decide(request, db, p, ref, body):
    network.access(request, p, True)
    if not reviewer(request, p):
        _fail(request, 403, "REVIEWER", "AUTHORIZATION", "Configured reviewer required.")
    case = _find(db, p.organization_id, CASE, ref)
    if not case or case.actor_id == p.actor_id:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Review unavailable.")
    return persist(request, db, p, REVIEW, ref, body.model_dump())


def ledger(request, db, p):
    network.access(request, p, True)
    org = p.organization_id
    review = aliased(OutboxEvent)
    q = (
        select(OutboxEvent, review)
        .outerjoin(
            review,
            (review.organization_id == org)
            & (review.aggregate_type == REVIEW)
            & (review.aggregate_id == OutboxEvent.aggregate_id),
        )
        .where(OutboxEvent.organization_id == org, OutboxEvent.aggregate_type == CASE)
    )
    if not reviewer(request, p):
        q = q.where(OutboxEvent.actor_id == p.actor_id)
    items = []
    for case, d in db.execute(
        q.order_by(OutboxEvent.occurred_at.desc(), OutboxEvent.id).limit(101)
    ):
        items.append(
            {
                "ref": case.aggregate_id,
                "own": case.actor_id == p.actor_id,
                **case.payload,
                "review": d.payload if d else None,
            }
        )
    done = [
        x["summary"] for x in items[:100] if x["review"] and x["review"]["decision"] == "accept"
    ]
    return dict(
        items=items[:100],
        truncated=len(items) > 100,
        accepted=len(done),
        losses=sum(D(x["net_sar"]) < 0 for x in done),
        accepted_net_sar=str(sum(D(x["net_sar"]) for x in done)) if done else None,
        synthetic=True,
        authorization="NONE",
    )


@router.get("")
def index(request: Request, db: api.DB, principal: api.Caller):
    return network.response(request, ledger(request, db, principal))


@router.post("/{ref}")
def create(request: Request, db: api.DB, principal: api.Caller, ref: str, body: Observation):
    return network.response(request, submit(request, db, principal, ref, body))


@router.post("/{ref}/review")
def review(request: Request, db: api.DB, principal: api.Caller, ref: str, body: Decision):
    return network.response(request, decide(request, db, principal, ref, body))
