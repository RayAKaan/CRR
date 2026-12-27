"""Versioned synthetic intake and two-person review. Transactions belong to the caller."""

from __future__ import annotations

import json
from datetime import datetime
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from crr import knowledge_service as knowledge
from crr import qualification_service as qualification
from crr import recipient_discovery as discovery
from crr.application_discovery import _current
from crr.domain.errors import DomainError
from crr.knowledge_model import EvidenceRecord, KnowledgeEntry
from crr.models import OutboxEvent
from crr.qualification_model import Qualification, QualificationReview
from crr.recipient_screen import Lot, Recipient, Report, blockers, decision, economics

CASE = "recipient_comparison"
REVIEW = "recipient_review"


def _event(db, org, actor, now, kind, ref, payload, *, correlation=None):
    db.add(
        OutboxEvent(
            id=uuid4().hex,
            organization_id=org,
            actor_id=actor,
            occurred_at=now,
            aggregate_type=kind,
            aggregate_id=ref,
            aggregate_version=1,
            event_type=f"{kind}.recorded",
            event_version=1,
            correlation_id=correlation or ref,
            payload=payload,
            provenance={"source_type": "SYNTHETIC_SCREEN"},
        )
    )
    db.flush()


def _find(db, org, kind, ref):
    return db.scalar(
        select(OutboxEvent).where(
            OutboxEvent.organization_id == org,
            OutboxEvent.aggregate_type == kind,
            OutboxEvent.aggregate_id == ref,
            OutboxEvent.aggregate_version == 1,
        )
    )


def submit(
    db: Session,
    org: str,
    actor: str,
    now: datetime,
    lot: Lot,
    report: Report | None,
    quotes: list[Recipient],
    sources: list[dict] | None = None,
) -> str:
    material = lot.model_dump()
    observed = report.model_dump(mode="json") if report else None
    rows = [q.model_dump(mode="json") for q in quotes]
    # Content-based replay identity includes the tenant and submitting actor.
    parts = [org, actor, material, observed, rows]
    if sources:
        parts.append(sources)
    identity = json.dumps(parts, sort_keys=True)
    ref = "cmp_" + sha256(identity.encode()).hexdigest()
    if _find(db, org, CASE, ref):
        return ref
    source = knowledge.create_entry(
        db,
        org=org,
        actor=actor,
        kind="MATERIAL",
        entry_id=ref,
        state="SYNTHETIC",
        title=lot.batch,
        family=lot.family,
        subfamily=lot.subfamily,
        grade=lot.grade,
        physical_form=lot.physical_form,
        content={"lot_v1": material},
        now=now,
    )
    evidence_id = None
    if report:
        evidence_id = "lab_" + uuid4().hex
        knowledge.create_evidence(
            db,
            org=org,
            actor=actor,
            id_=evidence_id,
            evidence_kind="LAB_REPORT",
            state="SYNTHETIC",
            now=now,
            material_record_id=source.record_id,
            batch_scope={"batch": report.batch},
            issuing_organization=report.issuer,
            observation_date=report.observed.isoformat(),
            method=report.method,
            source_document={"reference": report.reference},
            claims={
                report.property_code: {
                    "value": report.value,
                    "unit": report.unit,
                    "uncertainty": {"value": report.uncertainty},
                }
            },
            applicability={"valid_until": report.valid_through.isoformat()},
        )
    pairs = []
    for quote, data in zip(quotes, rows, strict=True):
        app = knowledge.create_entry(
            db,
            org=org,
            actor=actor,
            kind="APPLICATION",
            entry_id="use_" + uuid4().hex,
            state="SYNTHETIC",
            title=quote.application,
            family=quote.family,
            content={"discovery_v1": quote.profile().model_dump(), "recipient_v1": data},
            now=now,
        )
        q = qualification.create_qualification(
            db,
            org=org,
            actor=actor,
            id_="rcp_" + uuid4().hex,
            now=now,
            scope={
                "comparison": ref,
                "material_record_id": source.record_id,
                "application_record_id": app.record_id,
                "batch_scope": {"batch": lot.batch},
                "receiving_organization": quote.recipient,
                "receiving_facility": quote.site,
                "spec_revision": quote.specification,
                "synthetic": True,
            },
        )
        if evidence_id:
            q.evidence_ids = [evidence_id]
            q.status = "PENDING_EVIDENCE"
        pairs.append([app.record_id, q.id])
    _event(
        db,
        org,
        actor,
        now,
        CASE,
        ref,
        {
            "material": source.record_id,
            "evidence": evidence_id,
            "pairs": pairs,
            **({"demands": sources} if sources else {}),
        },
    )
    return ref


def _report(db, org, source, eid):
    if not eid:
        return None
    ev = db.scalar(
        select(EvidenceRecord).where(
            EvidenceRecord.organization_id == org,
            EvidenceRecord.id == eid,
            EvidenceRecord.material_record_id == source.record_id,
            EvidenceRecord.evidence_kind == "LAB_REPORT",
            EvidenceRecord.state == "SYNTHETIC",
        )
    )
    if not ev:
        return None
    (prop,) = ev.claims
    reading = ev.claims[prop]
    return Report.model_validate(
        {
            "issuer": ev.issuing_organization,
            "reference": ev.source_document["reference"],
            "batch": ev.batch_scope["batch"],
            "method": ev.method,
            "property_code": prop,
            "unit": reading["unit"],
            "value": reading["value"],
            "uncertainty": reading["uncertainty"]["value"],
            "observed": ev.observation_date,
            "valid_through": ev.applicability["valid_until"],
        }
    )


def comparison(
    db: Session,
    org: str,
    ref: str,
    now: datetime,
    reviewers: frozenset[str],
    registry=None,
    *,
    lock=False,
) -> dict | None:
    event = _find(db, org, CASE, ref)
    if not event:
        return None
    links = event.payload
    sources = links.get("demands")
    if sources and registry is None:
        return None
    source = db.scalar(
        _current(org, "MATERIAL", now).where(KnowledgeEntry.record_id == links["material"])
    )
    if not source:
        return None
    lot = Lot.model_validate(source.content["lot_v1"])
    eid = links["evidence"]
    report = _report(db, org, source, eid)
    app_ids, qids = zip(*links["pairs"], strict=True)
    apps = {
        a.record_id: a
        for a in db.scalars(
            _current(org, "APPLICATION", now).where(KnowledgeEntry.record_id.in_(app_ids))
        )
    }
    qualifications = {
        q.id: q
        for q in db.scalars(
            select(Qualification).where(
                Qualification.organization_id == org, Qualification.id.in_(qids)
            )
        )
    }
    # Require our separate reviewer receipt too. A generic qualification approval
    # or a caller-supplied "reviewed" label cannot unlock a commercial comparison.
    receipts = {
        r.aggregate_id: r
        for r in db.scalars(
            select(OutboxEvent).where(
                OutboxEvent.organization_id == org,
                OutboxEvent.aggregate_type == REVIEW,
                OutboxEvent.aggregate_id.in_(qids),
            )
        )
    }
    reviews = {
        r.id: r
        for r in db.scalars(
            select(QualificationReview).where(
                QualificationReview.organization_id == org,
                QualificationReview.qualification_id.in_(qids),
            )
        )
    }
    demand_issues = (
        discovery.refresh(db, org, sources, lot, registry, now, lock=lock) if sources else {}
    )
    results = []
    for i, (app_id, qid) in enumerate(links["pairs"]):
        if app_id not in apps or qid not in qualifications:
            return None
        q = qualifications[qid]
        app = apps[app_id]
        quote = Recipient.model_validate(app.content["recipient_v1"])
        issues = blockers(lot, quote, report, now.date())
        if sources:
            issues.extend(demand_issues[sources[i]["demand_id"]])
        if q.evidence_ids != ([eid] if eid else []):
            issues.append("EVIDENCE_SET_CHANGED")
        receipt = receipts.get(qid)
        review = reviews.get(receipt.payload["review_id"]) if receipt else None
        if q.status == "PENDING_EVIDENCE" and not receipt:
            issues.append("INDEPENDENT_REVIEW_REQUIRED")
        elif q.status != "APPROVED_WITHIN_SCOPE":
            issues.append(q.status)
        elif not (
            receipt
            and review
            and receipt.payload["version"] == q.version
            and review.decision == q.status
            and review.qualification_id == qid
            and review.reviewer_actor_id in reviewers
            and review.reviewer_actor_id != event.actor_id
            and review.evidence_refs == [eid]
            and review.applicable_spec_revision == quote.specification
        ):
            issues.append("REVIEW_NOT_APPLICABLE")
        results.append(
            {
                "qualification_id": qid,
                "qualification_version": q.version,
                **({"demand": sources[i]} if sources else {}),
                "application_record_id": app_id,
                "profile": quote.model_dump(mode="json"),
                "review_status": q.status,
                "review_id": review.id if review else None,
                "reason": review.reason if review else None,
                "blockers": issues,
                "economics": None if issues else economics(lot, quote),
            }
        )
    return {
        "id": ref,
        "synthetic": True,
        "authorization": "NONE",
        "as_of": now.date().isoformat(),
        "submitted_by": event.actor_id,
        "material_record_id": source.record_id,
        "lot": lot.model_dump(),
        "evidence_id": eid,
        "report": report.model_dump(mode="json") if report else None,
        "recipients": results,
        **decision(results),
    }


def review_recipient(db, org, actor, now, reviewers, ref, qid, accept, reason, registry=None):
    event = _find(db, org, CASE, ref)
    if not event or qid not in {pair[1] for pair in event.payload["pairs"]}:
        raise DomainError("Comparison or recipient unavailable.")
    if event.payload.get("demands") and registry is None:
        raise DomainError("Comparison or recipient unavailable.")
    if actor not in reviewers or event.actor_id == actor:
        raise DomainError("An independent configured reviewer is required.")
    receipt = _find(db, org, REVIEW, qid)
    if receipt:
        if (
            receipt.actor_id == actor
            and receipt.payload["accept"] == accept
            and receipt.payload["reason"] == reason
        ):
            return
        raise DomainError("A decision already exists. Submit a new comparison for revised inputs.")
    data = comparison(db, org, ref, now, reviewers, registry, lock=True)
    if data is None:
        raise DomainError("Comparison unavailable.")
    row = next(r for r in data["recipients"] if r["qualification_id"] == qid)
    if row["review_status"] != "PENDING_EVIDENCE" or (
        accept and row["blockers"] != ["INDEPENDENT_REVIEW_REQUIRED"]
    ):
        raise DomainError("Resolve the input or evidence blockers before accepting.")
    review = qualification.review_qualification(
        db,
        org=org,
        qualification_id=qid,
        reviewer_actor=actor,
        decision="APPROVED_WITHIN_SCOPE" if accept else "REJECTED",
        reason=reason,
        evidence_refs=[data["evidence_id"]],
        spec_revision=row["profile"]["specification"],
        now=now,
    )
    _event(
        db,
        org,
        actor,
        now,
        REVIEW,
        qid,
        {
            "review_id": review.id,
            "accept": accept,
            "reason": reason,
            "version": row["qualification_version"] + 1,
        },
    )
