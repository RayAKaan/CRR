"""MD018 G05 — Genesis Generative Discovery Engine.

Integrates G04 intelligence into the G01 deterministic discovery loop. The
generative layer PROPOSES; the deterministic core DISPOSES. Advisory
suggestions never reclassify a hypothesis, never mark a speculative pathway
feasible, never authorize anything, and are always synthetic-labeled and
durably recorded (G04 inference runs).

Capabilities:
- AI-generated discovery hypotheses (discovery-focus, inverse-discovery,
  blocker-diagnosis tasks over the objective + top hypotheses);
- forward and inverse industrial discovery (inverse = which feedstock families /
  transformations could produce the demanded output);
- alternative material / application / transformation discovery from G02
  knowledge, filtered by G03 qualification applicability;
- evaluator-guided candidate refinement (G03 gap actions for UNRESOLVED
  hypotheses);
- intervention synthesis + bounded alternative-future exploration (scenario
  bounds only — never invented economics);
- hypothesis deduplication (subject fingerprint) + diversity caps;
- persistent discovery state in session_row.state["generative"];
- Opportunity Programme / Decision Receipt integration (advisory run ids in
  programme provenance and receipts).

Activation is explicit: env CRR_GENESIS_GENERATIVE=1 or per-session bounds
{"generative": true}. Default OFF. Without an active inference budget the
generative layer fails closed and the deterministic result is unchanged.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.genesis_model import DiscoverySession, OpportunityProgramme
from crr.intelligence.execution import BudgetExhaustedError
from crr.knowledge import knowledge_revision
from crr.knowledge_model import KnowledgeEntry
from crr.qualification_service import assess_gap

GENERATIVE_TASKS: tuple[str, ...] = (
    "discovery-focus",
    "inverse-discovery",
    "blocker-diagnosis",
)
DIVERSITY_CAP_PER_TASK = 4


def generative_enabled(session_row: DiscoverySession) -> bool:
    """Explicit activation only: env flag or per-session bounds. Default off."""
    if os.getenv("CRR_GENESIS_GENERATIVE", "").lower() in ("1", "true", "yes"):
        return True
    bounds = session_row.bounds or {}
    return bool(bounds.get("generative", False))


def _fingerprint(subject: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(subject, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:24]


def _alternatives_from_knowledge(
    db: Session, org: str, *, kinds: tuple[str, ...]
) -> dict[str, list[dict[str, Any]]]:
    """Alternative materials/applications/transformations from G02 knowledge.

    Only APPROVED/REVIEWED non-speculative entries are listed; unreviewed or
    speculative knowledge is never presented as authoritative. Semantic
    similarity never establishes equivalence — entries are listed by their
    recorded identity, never merged.
    """
    rows = db.scalars(
        select(KnowledgeEntry).where(
            KnowledgeEntry.organization_id == org,
            KnowledgeEntry.kind.in_(kinds),
        )
    ).all()
    out: dict[str, list[dict[str, Any]]] = {k: [] for k in kinds}
    for r in rows:
        if r.state in ("RESEARCHED_UNQUALIFIED", "SUPERSEDED", "REJECTED", "UNDER_REVIEW"):
            continue
        if r.review_status != "REVIEWED":
            continue
        out[r.kind].append(
            {
                "record_id": r.record_id,
                "revision": r.revision,
                "entry_id": r.entry_id,
                "state": r.state,
                "synthetic": bool((r.provenance or {}).get("synthetic", False)),
            }
        )
    for k in out:
        out[k] = out[k][:20]  # bounded
    return out


def _refinement_suggestions(
    db: Session,
    org: str,
    session_row: DiscoverySession,
    programme: OpportunityProgramme,
    registry,
    now: datetime,
    *,
    max_unresolved: int = 3,
) -> list[dict[str, Any]]:
    """Evaluator-guided refinement: map UNRESOLVED hypotheses to G03 gap actions."""
    suggestions: list[dict[str, Any]] = []
    unresolved = (programme.unresolved or [])[:max_unresolved]
    for entry in unresolved:
        blocker_text = (
            "; ".join(
                f"{b.get('code', '')}: {b.get('message', '')}" for b in entry.get("blockers", [])
            )
            or "unresolved mandatory information"
        )
        try:
            gap = assess_gap(
                db,
                org=org,
                session_id=session_row.id,
                proposed_scope={"source": "genesis", "hypothesis_id": entry.get("hypothesis_id")},
                requirements=[
                    {
                        "requirement_id": "mandatory_unknowns",
                        "property": "unknowns",
                        "mandatory": True,
                        "kind": "categorical",
                        "allowed": ["resolved"],
                        "unit": "-",
                    }
                ],
                evidence=[],
                registry=registry,
                knowledge_revision=knowledge_revision(),
                hypothesis_id=entry.get("hypothesis_id"),
                now=now,
            )
            suggestions.append(
                {
                    "hypothesis_id": entry.get("hypothesis_id"),
                    "blocker_text": blocker_text[:500],
                    "actions": [
                        {
                            "requirement_id": a.get("requirement_id"),
                            "action": a.get("action"),
                            "prerequisites": a.get("prerequisites", []),
                        }
                        for a in gap.investigation_actions
                    ],
                    "suppressed_redundant": len(gap.suppressed_redundant),
                    "advisory": True,
                }
            )
        except Exception:
            # refinement is advisory; any failure leaves the deterministic
            # UNRESOLVED status untouched (fail closed, no silent repair)
            suggestions.append(
                {
                    "hypothesis_id": entry.get("hypothesis_id"),
                    "blocker_text": blocker_text[:500],
                    "actions": [],
                    "note": "refinement unavailable; deterministic status unchanged",
                    "advisory": True,
                }
            )
    return suggestions


def _interventions_and_futures(
    programme: OpportunityProgramme,
    session_row: DiscoverySession,
    *,
    max_ranked: int = 3,
) -> dict[str, Any]:
    """Intervention synthesis + bounded alternative futures.

    Interventions reference ONLY the deterministic plan's candidate actions by
    name; alternative futures are the declared scenario bounds (lower/upper) —
    no economics are invented, and lower-bound scenarios are never EVSI.
    """
    ranked = (programme.ranked_opportunities or [])[:max_ranked]
    bounds = session_row.bounds or {}
    return {
        "interventions": [
            {
                "hypothesis_id": e.get("hypothesis_id"),
                "kind": "investigate_blockers",
                "advisory": True,
                "note": "candidate actions come from the deterministic plan endpoint only",
            }
            for e in ranked
        ],
        "alternative_futures": {
            "bounds_declared": bounds.get("scenario_bounds", "none declared"),
            "lower_bound_only": True,
            "not_evsi": True,
            "disclaimer": "scenario bounds are not expected value of sample information",
        },
    }


def attach_generative_intelligence(
    db: Session,
    *,
    org: str,
    session_row: DiscoverySession,
    programme: OpportunityProgramme,
    registry,
    service,  # IntelligenceService (G04)
    now: datetime,
) -> dict[str, Any]:
    """Run the generative discovery layer for one completed deterministic run.

    Returns a summary with advisory suggestions + durable run ids. All output
    is advisory and synthetic-labeled; deterministic statuses are untouched.
    """
    objective = session_row.objective or {}
    objective_text = str(objective.get("objective_text", ""))[:4000]
    state_text = (
        f"Objective: {objective_text} | supported={len(programme.ranked_opportunities or [])} "
        f"unresolved={len(programme.unresolved or [])} rejected={len(programme.rejected or [])}"
    )

    suggestions: list[dict[str, Any]] = []
    run_ids: list[str] = []
    skipped: list[str] = []
    seen_fingerprints: set[str] = set()
    per_task_counts: dict[str, int] = {}

    for task_id in GENERATIVE_TASKS:
        if per_task_counts.get(task_id, 0) >= DIVERSITY_CAP_PER_TASK:
            continue
        payload: dict[str, Any] = {"state_text": state_text}
        if task_id == "inverse-discovery":
            target = objective.get("target_output", "unspecified target output")
            payload["state_text"] = (
                f"Desired output: {target}. Which feedstock families could produce it?"
            )
        if task_id == "blocker-diagnosis":
            blocks = [b for e in (programme.unresolved or []) for b in e.get("blockers", [])]
            payload["state_text"] = (
                "Blockers: "
                + "; ".join(f"{b.get('code')}: {b.get('message')}" for b in blocks[:5])[:3000]
                or "no blockers declared"
            )
        try:
            envelope = service.advise_durable(
                tenant_id=org,
                task_id=task_id,
                payload=payload,
                request_id=f"gen-{session_row.id}-{task_id}",
                source_label="SYNTHETIC",
                db=db,
            )
        except BudgetExhaustedError:
            skipped.append(f"{task_id}:inference-budget-exhausted")
            continue
        except Exception as exc:  # fail closed; deterministic result unaffected
            skipped.append(f"{task_id}:{type(exc).__name__}")
            continue
        answers = {
            name: {
                "choice": a.choice,
                "noul": a.noul,
                "score": a.score,
                "abstained": a.abstained,
            }
            for name, a in envelope.answers.items()
        }
        fp = _fingerprint({"task": task_id, "answers": answers})
        if fp in seen_fingerprints:  # deduplication
            skipped.append(f"{task_id}:duplicate")
            continue
        seen_fingerprints.add(fp)
        per_task_counts[task_id] = per_task_counts.get(task_id, 0) + 1
        suggestions.append(
            {
                "task_id": task_id,
                "status": envelope.status.value,
                "provider_id": envelope.provider_id,
                "model_id": envelope.model_id,
                "model_revision": envelope.model_revision,
                "answers": answers,
                "run_id": envelope.diagnostics.get("run_id"),
                "advisory": True,
                "synthetic_labeled": True,
            }
        )
        if envelope.diagnostics.get("run_id"):
            run_ids.append(envelope.diagnostics["run_id"])

    alternatives = _alternatives_from_knowledge(
        db, org, kinds=("MATERIAL", "APPLICATION", "TRANSFORMATION_SPEC")
    )
    refinement = _refinement_suggestions(db, org, session_row, programme, registry, now)
    interventions = _interventions_and_futures(programme, session_row)

    summary = {
        "enabled": True,
        "suggestions": suggestions,
        "alternatives": alternatives,
        "refinement": refinement,
        "interventions": interventions,
        "dedup_fingerprints": len(seen_fingerprints),
        "skipped": skipped,
        "run_ids": run_ids,
        "knowledge_revision": knowledge_revision(),
        "advisory_notice": (
            "Generative suggestions are synthetic-labeled advisories from the "
            "allowlisted synthetic adapter; deterministic evaluation, statuses, "
            "coverage disclosure and authorization boundaries are unchanged."
        ),
    }
    # persistent discovery state
    session_row.state = {
        **(session_row.state or {}),
        "generative": {
            **summary,
            "generated_at": now.isoformat(),
            "session_id": session_row.id,
        },
    }
    # programme + receipt integration: advisory run ids in provenance (immutable
    # once written; receipts pin the knowledge revision as before)
    programme.provenance = {
        **(programme.provenance or {}),
        "generative_advisory_run_ids": run_ids,
        "generative_synthetic_only": True,
    }
    db.flush()
    return summary
