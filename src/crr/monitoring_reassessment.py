"""R05 - Change-driven reassessment of standing industrial intentions.

Connects consequential changes to affected intentions, deduplicates equivalent
reassessment jobs (a newer dependency revision supersedes an older pending one),
and executes the reassessment attributably while preserving history.

The reassessment job runs through the durable Cloud layer
(kind MONITORING_REASSESSMENT in crr.cloud_durable.DISPATCH).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from crr.discovery_network import WatchItem, evaluate_watch

CHANGE_TYPES = (
    "RESOURCE_AVAILABILITY",
    "DEMAND_REVISION",
    "PRICE_REVISION",
    "CAPABILITY_AVAILABILITY",
    "EVIDENCE_CORRECTION",
    "QUALIFICATION_EXPIRY",
    "SPECIFICATION_REVISION",
    "KNOWLEDGE_UPDATE",
)


@dataclass(frozen=True, slots=True)
class ChangeEvent:
    """A consequential change affecting zero or more standing intentions."""

    id: str
    organization_id: str
    change_type: str
    dependency_id: str
    dependency_revision: int
    affected_intents: tuple[str, ...]
    at: datetime

    def __post_init__(self) -> None:
        if self.change_type not in CHANGE_TYPES:
            raise ValueError(f"unknown change type {self.change_type!r}")
        if self.dependency_revision < 1:
            raise ValueError("dependency_revision must be positive")


def reassessment_key(
    change: ChangeEvent, intent_id: str, intent_revision: int, operation: str = "REASSESS"
) -> str:
    raw = (
        f"{change.organization_id}|{intent_id}|{intent_revision}|"
        f"{change.dependency_id}|{change.dependency_revision}|{operation}"
    )
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def plan_reassessments(
    changes: list[ChangeEvent],
    intents: dict[str, dict[str, Any]],
    existing_keys: frozenset[str] = frozenset(),
) -> list[dict[str, Any]]:
    """Build deduplicated reassessment job specs for affected intentions.

    - `intents[intent_id]` = {organization_id, revision, state, previous_state, watches}
    - cross-tenant intents are never affected;
    - identical (intent, revision, dependency, dependency_revision) jobs are deduped;
    - for the same (intent, dependency) only the newest dependency revision is kept.
    """
    latest: dict[tuple[str, str], int] = {}
    for ch in changes:
        for intent_id in ch.affected_intents:
            k = (intent_id, ch.dependency_id)
            if k not in latest or ch.dependency_revision > latest[k]:
                latest[k] = ch.dependency_revision

    jobs: list[dict[str, Any]] = []
    seen = set(existing_keys)
    for ch in sorted(changes, key=lambda c: c.at):
        for intent_id in ch.affected_intents:
            intent = intents.get(intent_id)
            if intent is None or intent.get("organization_id") != ch.organization_id:
                continue  # tenant isolation
            if latest[(intent_id, ch.dependency_id)] != ch.dependency_revision:
                continue  # superseded by a newer revision
            intent_revision = intent.get("revision", 1)
            key = reassessment_key(ch, intent_id, intent_revision)
            if key in seen:
                continue  # deduplicated
            seen.add(key)
            jobs.append(
                {
                    "kind": "MONITORING_REASSESSMENT",
                    "organization_id": ch.organization_id,
                    "intent_id": intent_id,
                    "intent_revision": intent_revision,
                    "dedupe_key": key,
                    "payload": {
                        "intent_id": intent_id,
                        "intent_revision": intent_revision,
                        "intent_state": intent.get("state", {}),
                        "previous_state": intent.get("previous_state", {}),
                        "watches": intent.get("watches", []),
                        "previous_assessment": intent.get("assessment"),
                        "change": {
                            "id": ch.id,
                            "type": ch.change_type,
                            "dependency_id": ch.dependency_id,
                            "dependency_revision": ch.dependency_revision,
                        },
                    },
                }
            )
    return jobs


def reassess(payload: dict[str, Any]) -> dict[str, Any]:
    """Execute one reassessment: evaluate declared watches, preserve history.

    Only declared watches/fields are compared; UNKNOWN fields never trigger
    (fail closed). The previous assessment is preserved alongside the new one.
    """
    watches = [
        WatchItem(
            id=w["id"], intent_id=w.get("intent_id", ""), field=w["field"], condition=w["condition"]
        )
        for w in payload.get("watches", [])
    ]
    intent_state = payload.get("intent_state", {}) or {}
    previous_state = payload.get("previous_state", {}) or {}
    evaluations = [evaluate_watch(w, intent_state, previous_state) for w in watches]
    triggered = [e for e in evaluations if e["triggered"]]
    change = payload.get("change", {})
    return {
        "intent_id": payload.get("intent_id"),
        "intent_revision": payload.get("intent_revision"),
        "change": change,
        "watches_evaluated": len(watches),
        "triggered": triggered,
        "previous_assessment": payload.get("previous_assessment"),
        "new_assessment": {
            "at": datetime.now(UTC).isoformat(),
            "attributed_to_change": change.get("id"),
            "dependency_revision": change.get("dependency_revision"),
            "triggered_count": len(triggered),
            "reassessed": True,
        },
        "history_preserved": True,
        "note": "attributable reassessment; UNKNOWN fields never trigger",
    }


def schedule_reassessment_for_resource_change(
    session,
    *,
    organization_id: str,
    resource_id: str,
    new_revision: int,
    previous_state: dict[str, Any],
    current_state: dict[str, Any],
    change_type: str = "RESOURCE_AVAILABILITY",
    now: datetime,
) -> list[str]:
    """Ordinary-change trigger: submit deduplicated durable reassessment jobs.

    Called from application state-change paths (e.g. a resource-state
    transition). Only ACTIVE intentions in the same tenant whose declared
    watches (stored in intent.scope["watches"]) reference the changed
    dependency are affected. Job identity is the dedupe key, so identical
    changes never duplicate work.
    """
    from sqlalchemy import select

    from crr.genesis_model import IndustrialIntent

    intents = session.scalars(
        select(IndustrialIntent).where(
            IndustrialIntent.organization_id == organization_id,
            IndustrialIntent.status == "ACTIVE",
        )
    ).all()
    affected: list[str] = []
    intent_map: dict[str, dict[str, Any]] = {}
    for it in intents:
        watches = (it.scope or {}).get("watches") or []
        if not any(
            (w.get("dependency_id") == resource_id or w.get("resource_id") == resource_id)
            for w in watches
        ):
            continue
        affected.append(it.id)
        intent_map[it.id] = {
            "organization_id": it.organization_id,
            "revision": it.version,
            "state": current_state,
            "previous_state": previous_state,
            "watches": watches,
            "assessment": (it.provenance or {}).get("assessment"),
        }
    if not affected:
        return []
    change = ChangeEvent(
        id=f"chg_{resource_id}_{new_revision}",
        organization_id=organization_id,
        change_type=change_type,
        dependency_id=resource_id,
        dependency_revision=new_revision,
        affected_intents=tuple(affected),
        at=now,
    )
    from crr.cloud_durable import CloudJobRow, submit_job_durable

    existing = frozenset(session.scalars(select(CloudJobRow.idempotency_key)).all())
    planned = plan_reassessments([change], intent_map, existing_keys=existing)
    submitted: list[str] = []
    for job in planned:
        row = submit_job_durable(
            session,
            id=f"mon_{job['dedupe_key']}",
            organization_id=organization_id,
            kind=job["kind"],
            payload=job["payload"],
            idempotency_key=job["dedupe_key"],
            now=now,
        )
        submitted.append(row.id)
    return submitted
