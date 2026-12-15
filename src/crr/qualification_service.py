"""MD018 G03 — deterministic qualification engines.

- evaluate_requirement: requirement vs applicable evidence -> PASS / FAIL /
  UNKNOWN / NOT_APPLICABLE with explicit reason codes. Missing mandatory
  evidence is UNKNOWN, never PASS. Method/condition incompatibility is never
  silently accepted. Preferred failures stay distinct from mandatory ones.
- assess_evidence_applicability: deterministic applicability of an evidence
  record to a proposed scope (material identity, batch, supplier/site, method,
  conditions, spec revision, validity, reuse permissions, review status).
- assess_transfer_gap: existing qualification scope vs proposed scope; identifies
  reusable vs inapplicable evidence and new mandatory requirements; NEVER
  transfers authorization automatically.
- assess_gap: produces an attributable gap assessment with candidate
  investigation actions (with prerequisites) and suppresses demonstrably
  redundant investigations, preserving the reason.

All money/cost inputs come from explicit caller-supplied estimates — nothing
is invented here.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity
from crr.knowledge_model import EvidenceRecord
from crr.qualification_model import (
    Qualification,
    QualificationGapAssessment,
    QualificationReview,
)


class QualificationError(DomainError):
    pass


OUTCOMES = ("PASS", "FAIL", "UNKNOWN", "NOT_APPLICABLE")

# Allowed qualification lifecycle transitions (human review decisions only).
QUAL_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "DRAFT": ("PENDING_EVIDENCE", "UNDER_REVIEW", "WITHDRAWN"),
    "PENDING_EVIDENCE": ("UNDER_REVIEW", "WITHDRAWN", "REJECTED"),
    "UNDER_REVIEW": ("APPROVED_WITHIN_SCOPE", "REJECTED", "SUSPENDED", "DISPUTED"),
    "APPROVED_WITHIN_SCOPE": ("SUSPENDED", "EXPIRED", "SUPERSEDED", "DISPUTED"),
    "REJECTED": (),
    "SUSPENDED": ("UNDER_REVIEW", "WITHDRAWN"),
    "EXPIRED": ("UNDER_REVIEW",),
    "SUPERSEDED": (),
    "WITHDRAWN": (),
    "DISPUTED": ("UNDER_REVIEW", "WITHDRAWN"),
}


def _dec(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise QualificationError("non-decimal numeric value.") from None


def _evidence_claim_value(ev: EvidenceRecord, prop: str) -> dict[str, Any] | None:
    claims = ev.claims or {}
    entry = claims.get(prop) or claims.get("properties", {}).get(prop)
    return entry if isinstance(entry, dict) else None


def _methods_compatible(req_method: str | None, ev_method: str | None) -> bool:
    if not req_method:
        return True
    return req_method == ev_method


def _conditions_compatible(req_cond: dict, ev_cond: dict) -> bool:
    for key, value in (req_cond or {}).items():
        if key in (ev_cond or {}) and ev_cond[key] != value:
            return False
    return True


def _fresh(ev: EvidenceRecord, freshness_days: int | None, now: datetime) -> bool:
    if not freshness_days:
        return True
    date = ev.observation_date
    if not date:
        return False
    try:
        observed = datetime.fromisoformat(date)
    except ValueError:
        return False
    if observed.tzinfo is None:
        observed = observed.replace(tzinfo=UTC)
    return observed >= now - timedelta(days=freshness_days)


def evaluate_requirement(
    req: dict[str, Any],
    evidence: Sequence[EvidenceRecord],
    registry,
    now: datetime,
) -> dict[str, Any]:
    """Requirement-level outcome with explicit reason code and evidence refs."""
    prop = req.get("property", "")
    mandatory = bool(req.get("mandatory", True))
    kind = req.get("kind", "range")
    refs: list[str] = []
    applicable: list[EvidenceRecord] = []
    for ev in evidence:
        claim = _evidence_claim_value(ev, prop)
        if claim is None:
            continue
        applicable.append(ev)
    if not applicable:
        return {
            "requirement_id": req.get("requirement_id", prop),
            "property": prop,
            "mandatory": mandatory,
            "outcome": "UNKNOWN" if mandatory else "NOT_APPLICABLE",
            "reason_code": "MISSING_MANDATORY_EVIDENCE" if mandatory else "NO_EVIDENCE_PREFERRED",
            "evidence_refs": [],
        }
    # method / condition / freshness gates — never silently accepted
    for ev in applicable:
        if not _methods_compatible(req.get("method"), ev.method):
            return {
                "requirement_id": req.get("requirement_id", prop),
                "property": prop,
                "mandatory": mandatory,
                "outcome": "UNKNOWN",
                "reason_code": "METHOD_INCOMPATIBLE",
                "evidence_refs": [ev.id],
            }
        if not _conditions_compatible(req.get("test_conditions") or {}, ev.test_conditions or {}):
            return {
                "requirement_id": req.get("requirement_id", prop),
                "property": prop,
                "mandatory": mandatory,
                "outcome": "UNKNOWN",
                "reason_code": "CONDITION_INCOMPATIBLE",
                "evidence_refs": [ev.id],
            }
        if not _fresh(ev, req.get("freshness_days"), now):
            return {
                "requirement_id": req.get("requirement_id", prop),
                "property": prop,
                "mandatory": mandatory,
                "outcome": "UNKNOWN",
                "reason_code": "EVIDENCE_EXPIRED",
                "evidence_refs": [ev.id],
            }
    # conflicting evidence stays visible and unresolved
    values: list[Decimal] = []
    for ev in applicable:
        claim = _evidence_claim_value(ev, prop)
        unit = claim.get("unit")
        try:
            q = Quantity(
                value=_dec(claim.get("value")), unit=unit, unit_registry_version=registry.version
            )
            conv = (
                registry.convert(q, req["unit"])
                if req.get("unit") and unit != req.get("unit")
                else q
            )
            values.append(_dec(conv.value))
        except Exception:
            return {
                "requirement_id": req.get("requirement_id", prop),
                "property": prop,
                "mandatory": mandatory,
                "outcome": "UNKNOWN",
                "reason_code": "UNIT_DIMENSION_INCOMPATIBLE",
                "evidence_refs": [ev.id],
            }
        refs.append(ev.id)
    if len(set(values)) > 1:
        return {
            "requirement_id": req.get("requirement_id", prop),
            "property": prop,
            "mandatory": mandatory,
            "outcome": "UNKNOWN",
            "reason_code": "CONFLICTING_EVIDENCE",
            "evidence_refs": refs,
        }
    value = values[0]
    # explicit uncertainty acceptance rule
    uncertainty = None
    for ev in applicable:
        claim = _evidence_claim_value(ev, prop)
        u = (claim or {}).get("uncertainty") or ev.uncertainty or {}
        if u.get("value") is not None:
            uncertainty = _dec(u["value"])
            break
    rule = req.get("uncertainty_rule", "strict")
    if kind == "range":
        lo = _dec(req["min"]) if req.get("min") is not None else None
        hi = _dec(req["max"]) if req.get("max") is not None else None
        if rule == "guard_band" and uncertainty is not None:
            if lo is not None:
                lo = lo - uncertainty
            if hi is not None:
                hi = hi + uncertainty
        ok = (lo is None or value >= lo) and (hi is None or value <= hi)
        outcome = "PASS" if ok else "FAIL"
        reason = "WITHIN_RANGE" if ok else "OUT_OF_RANGE"
    elif kind in ("min", "max"):
        bound = _dec(req.get("value", 0))
        if rule == "guard_band" and uncertainty is not None:
            bound = bound - uncertainty if kind == "min" else bound + uncertainty
        ok = value >= bound if kind == "min" else value <= bound
        outcome = "PASS" if ok else "FAIL"
        reason = "THRESHOLD_MET" if ok else "THRESHOLD_FAILED"
    elif kind == "categorical":
        allowed = req.get("allowed") or []
        for ev in applicable:
            claim = _evidence_claim_value(ev, prop)
            cat = (claim or {}).get("value")
            if cat not in allowed:
                return {
                    "requirement_id": req.get("requirement_id", prop),
                    "property": prop,
                    "mandatory": mandatory,
                    "outcome": "FAIL",
                    "reason_code": "CATEGORICAL_NOT_ALLOWED",
                    "evidence_refs": refs,
                }
        outcome, reason = "PASS", "CATEGORICAL_ALLOWED"
    elif kind == "prohibited_characteristic":
        for ev in applicable:
            claim = _evidence_claim_value(ev, prop)
            if claim is not None and claim.get("present", False):
                return {
                    "requirement_id": req.get("requirement_id", prop),
                    "property": prop,
                    "mandatory": mandatory,
                    "outcome": "FAIL",
                    "reason_code": "PROHIBITED_PRESENT",
                    "evidence_refs": refs,
                }
        outcome, reason = "PASS", "PROHIBITED_ABSENT"
    else:
        outcome, reason = "UNKNOWN", "UNSUPPORTED_REQUIREMENT_KIND"
    return {
        "requirement_id": req.get("requirement_id", prop),
        "property": prop,
        "mandatory": mandatory,
        "outcome": outcome,
        "reason_code": reason,
        "evidence_refs": refs,
        "uncertainty_rule": rule,
    }


def assess_evidence_applicability(
    ev: EvidenceRecord,
    *,
    proposed_scope: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    """Deterministic applicability of existing evidence to a proposed scope."""
    reasons: list[str] = []
    applicable = True
    scope = proposed_scope or {}
    # material identity / grade
    if scope.get("material_grade") and ev.applicability.get("material_grade"):
        if ev.applicability["material_grade"] != scope["material_grade"]:
            applicable = False
            reasons.append("GRADE_MISMATCH")
    if scope.get("material_family") and ev.applicability.get("material_family"):
        if ev.applicability["material_family"] != scope["material_family"]:
            applicable = False
            reasons.append("FAMILY_MISMATCH")
    # supplier / site
    if scope.get("supplier") and ev.applicability.get("supplier"):
        if ev.applicability["supplier"] != scope["supplier"]:
            applicable = False
            reasons.append("SUPPLIER_MISMATCH")
    if scope.get("supplier_site") and ev.applicability.get("supplier_site"):
        if ev.applicability["supplier_site"] != scope["supplier_site"]:
            applicable = False
            reasons.append("SITE_MISMATCH")
    # batch applicability: batch-specific evidence does not cover other batches
    if scope.get("batch_scope") and ev.batch_scope:
        if ev.batch_scope != scope.get("batch_scope"):
            applicable = False
            reasons.append("BATCH_SCOPE_MISMATCH")
    # intended use
    if scope.get("application") and ev.applicability.get("applications"):
        if scope["application"] not in ev.applicability["applications"]:
            applicable = False
            reasons.append("APPLICATION_OUT_OF_SCOPE")
    # spec revision
    if scope.get("spec_revision") and ev.applicability.get("spec_revision"):
        if ev.applicability["spec_revision"] != scope["spec_revision"]:
            applicable = False
            reasons.append("SPEC_REVISION_MISMATCH")
    # validity
    validity_until = ev.applicability.get("valid_until")
    if validity_until:
        try:
            until = datetime.fromisoformat(validity_until)
            if until.tzinfo is None:
                until = until.replace(tzinfo=UTC)
            if now > until:
                applicable = False
                reasons.append("EVIDENCE_EXPIRED")
        except ValueError:
            applicable = False
            reasons.append("VALIDITY_UNPARSEABLE")
    # reuse permissions + review status
    if not (ev.reuse_permissions or {}).get("allow_reuse", False):
        applicable = False
        reasons.append("REUSE_NOT_PERMITTED")
    if ev.review_status not in ("REVIEWED", "QUALIFIED"):
        applicable = False
        reasons.append("NOT_REVIEWED")
    # synthetic evidence may support synthetic-demo assessments only, with an
    # explicit limitation; it never supports real-world authorization claims
    if ev.state == "SYNTHETIC":
        reasons.append("SYNTHETIC_DEMO_EVIDENCE_LIMITATION")
    return {
        "evidence_id": ev.id,
        "applicable": applicable,
        "reasons": reasons,
        "limitations": (
            ["relevant but not sufficient — review required"] if applicable and reasons else []
        ),
    }


_SCOPE_KEYS = (
    "material_family",
    "material_grade",
    "supplier",
    "supplier_site",
    "receiving_organization",
    "receiving_facility",
    "application",
    "process",
    "equipment",
    "spec_revision",
    "batch_scope",
    "test_methods",
)


def assess_transfer_gap(
    existing: Qualification,
    proposed_scope: dict[str, Any],
    evidence: Sequence[EvidenceRecord],
    now: datetime,
) -> dict[str, Any]:
    """Compare an existing qualification scope with a proposed new scope.

    Never transfers authorization: reapproval is always required for a new
    scope, while legitimately reusable evidence reduces duplicated work.
    """
    old = existing.scope or {}
    unchanged, new_reqs, more_restrictive, different = [], [], [], []
    for key in _SCOPE_KEYS:
        old_v, new_v = old.get(key), proposed_scope.get(key)
        if new_v is None:
            continue
        if old_v is None:
            new_reqs.append(key)
        elif old_v != new_v:
            different.append({"key": key, "old": old_v, "new": new_v})
    reusable, inapplicable = [], []
    for ev in evidence:
        result = assess_evidence_applicability(ev, proposed_scope=proposed_scope, now=now)
        (reusable if result["applicable"] else inapplicable).append(result)
    return {
        "existing_qualification_id": existing.id,
        "existing_scope": old,
        "proposed_scope": proposed_scope,
        "unchanged_requirements": unchanged,
        "newly_introduced_requirements": new_reqs,
        "changed_dimensions": different,
        "more_restrictive_requirements": more_restrictive,
        "reusable_evidence": reusable,
        "inapplicable_evidence": inapplicable,
        "reapproval_required": True,
        "authorization_transferred": False,
        "note": "Existing approval never transfers automatically to a new scope.",
    }


def assess_gap(
    db: Session,
    *,
    org: str,
    session_id: str,
    proposed_scope: dict[str, Any],
    requirements: Sequence[dict[str, Any]],
    evidence: Sequence[EvidenceRecord],
    registry,
    knowledge_revision: str,
    hypothesis_id: str | None = None,
    qualification_id: str | None = None,
    now: datetime | None = None,
) -> QualificationGapAssessment:
    """Requirement-level gap assessment with candidate investigation actions.

    Every unresolved mandatory requirement generates a candidate action with
    prerequisites; demonstrably redundant investigations are suppressed with a
    recorded reason (training information for the future discovery policy).
    """
    now = now or datetime.now(UTC)
    # applicability is decided FIRST: only applicable evidence may be evaluated;
    # inapplicable evidence must never resolve or remove a mandatory requirement
    reusable = [
        assess_evidence_applicability(ev, proposed_scope=proposed_scope, now=now) for ev in evidence
    ]
    reusable_ok = [r for r in reusable if r["applicable"]]
    inapplicable = [r for r in reusable if not r["applicable"]]
    applicable_ids = {r["evidence_id"] for r in reusable_ok}
    applicable_evidence = [ev for ev in evidence if ev.id in applicable_ids]
    results = [
        evaluate_requirement(req, applicable_evidence, registry, now) for req in requirements
    ]
    actions: list[dict[str, Any]] = []
    suppressed: list[dict[str, Any]] = []
    for res in results:
        rid = res["requirement_id"]
        if res["outcome"] == "PASS":
            suppressed.append(
                {
                    "requirement_id": rid,
                    "reason": "RESOLVED_BY_EXISTING_EVIDENCE",
                    "evidence_refs": res["evidence_refs"],
                }
            )
            continue
        if res["outcome"] == "NOT_APPLICABLE":
            continue
        # unresolved or failed mandatory -> candidate investigation
        action_type = (
            "RETRIEVAL"
            if res["reason_code"] in ("MISSING_MANDATORY_EVIDENCE", "EVIDENCE_EXPIRED")
            else "EXPERT_REVIEW"
            if res["reason_code"]
            in ("CONFLICTING_EVIDENCE", "METHOD_INCOMPATIBLE", "CONDITION_INCOMPATIBLE")
            else "LAB_QUALIFICATION_PROPOSAL"
        )
        prereq = []
        if action_type in ("LAB_QUALIFICATION_PROPOSAL", "PROCESSING_TRIAL_PROPOSAL"):
            prereq.append("material identity established by document review")
        actions.append(
            {
                "requirement_id": rid,
                "action_type": action_type,
                "mandatory": res["mandatory"],
                "prerequisites": prereq,
                "reason_code": res["reason_code"],
                "authority": "HUMAN_REQUIRED"
                if action_type
                in ("LAB_QUALIFICATION_PROPOSAL", "EXPERT_REVIEW", "PROCESSING_TRIAL_PROPOSAL")
                else "PLATFORM",
                # cost comes from the caller's explicit estimate; never invented
                "cost_estimate": None,
            }
        )
    gap = QualificationGapAssessment(
        id=f"gap_{uuid4().hex[:20]}",
        organization_id=org,
        session_id=session_id,
        hypothesis_id=hypothesis_id,
        qualification_id=qualification_id,
        proposed_scope=proposed_scope,
        requirement_results=results,
        reusable_evidence=reusable_ok,
        inapplicable_evidence=inapplicable,
        investigation_actions=actions,
        suppressed_redundant=suppressed,
        knowledge_revision=knowledge_revision,
        provenance={"source_type": "CRR_QUALIFICATION_ENGINE", "config": "A_DETERMINISTIC"},
        created_at=now,
    )
    db.add(gap)
    db.flush()
    return gap


def create_qualification(
    db: Session,
    *,
    org: str,
    actor: str,
    id_: str,
    scope: dict[str, Any],
    now: datetime,
) -> Qualification:
    if db.scalar(
        select(Qualification).where(Qualification.organization_id == org, Qualification.id == id_)
    ):
        raise QualificationError("qualification id already exists.")
    q = Qualification(
        id=id_,
        organization_id=org,
        version=1,
        status="DRAFT",
        scope=scope,
        evidence_ids=[],
        provenance={"source_type": "CRR_QUALIFICATION", "actor_id": actor},
        created_by=actor,
        created_at=now,
        updated_at=now,
    )
    db.add(q)
    db.flush()
    return q


def review_qualification(
    db: Session,
    *,
    org: str,
    qualification_id: str,
    reviewer_actor: str,
    decision: str,
    reason: str,
    evidence_refs: list[str],
    spec_revision: str | None,
    now: datetime,
) -> QualificationReview:
    """Human-only review. Genesis/Jev/agents can never call this with authority."""
    q = db.scalar(
        select(Qualification).where(
            Qualification.organization_id == org, Qualification.id == qualification_id
        )
    )
    if q is None:
        raise QualificationError("qualification not found.")
    target = decision if decision in QUAL_TRANSITIONS.get(q.status, ()) else None
    if target is None:
        # map review decision onto lifecycle
        mapping = {
            "APPROVED_WITHIN_SCOPE": "APPROVED_WITHIN_SCOPE",
            "REJECTED": "REJECTED",
            "SUSPENDED": "SUSPENDED",
            "WITHDRAWN": "WITHDRAWN",
            "DISPUTED": "DISPUTED",
            "REQUALIFICATION_REQUIRED": q.status,
        }
        target = mapping[decision]
        if decision == "APPROVED_WITHIN_SCOPE" and q.status not in (
            "UNDER_REVIEW",
            "PENDING_EVIDENCE",
            "DRAFT",
        ):
            raise QualificationError(f"cannot approve from status {q.status}.")
    review = QualificationReview(
        id=f"qrev_{qualification_id}_{q.version}",
        organization_id=org,
        qualification_id=qualification_id,
        decision=decision,
        reviewer_actor_id=reviewer_actor,
        reason=reason,
        evidence_refs=evidence_refs,
        applicable_spec_revision=spec_revision,
        decided_at=now,
    )
    q.status = target
    q.version += 1
    q.approval_authority = reviewer_actor
    q.updated_at = now
    db.add(review)
    db.flush()
    return review
