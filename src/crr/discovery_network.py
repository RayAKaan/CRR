"""MD018 G08 — Learning Intelligence and Economic Discovery Network.

Builds on the persisted Genesis learning episodes and knowledge entries:

- learning intelligence: episodes are recorded with reuse permissions; learning
  is derived ONLY from episodes whose reuse permission explicitly allows it;
- persistent industrial intentions: intents persist and drive monitoring;
- monitoring: declared watch items over persisted state (no invented signals);
- confidential discovery: discovery results stay tenant-scoped; cross-tenant
  probing returns nothing (never an existence leak);
- negative knowledge: recorded "this does not work" entries are first-class,
  searchable, and suppress re-proposal of rejected alternatives;
- value attribution: value ledger stages stay distinct; attribution links a
  value record to the episode/evidence that produced it without merging stages.

Exact arithmetic where amounts appear; no probabilities invented; UNKNOWN
blocks authorization; fail-closed everywhere.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from crr.domain.errors import DomainError
from crr.domain.quantity import exact_decimal


class DiscoveryNetworkError(DomainError):
    """Invalid learning-network input or invariant violation."""


# ---------------------------------------------------------------------------
# reuse permissions + learning from episodes
# ---------------------------------------------------------------------------

ALLOWED_REUSE = ("LEARNING_ALLOWED", "QUOTE_WITH_ATTRIBUTION", "INTERNAL_ONLY")


def check_reuse_permission(episode: dict[str, Any]) -> bool:
    """An episode may feed learning only with an explicit allowing permission."""
    perm = (episode.get("reuse_permissions") or {}).get("learning", "INTERNAL_ONLY")
    return perm == "LEARNING_ALLOWED"


def learn_from_episodes(episodes: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate learning signals from permitted episodes only.

    Returns per-action observed success rates as exact counts (never invented
    probabilities; rates are descriptive counts over permitted episodes).
    Episodes without LEARNING_ALLOWED are excluded and reported as excluded.
    """
    permitted, excluded = [], 0
    for ep in episodes:
        if check_reuse_permission(ep):
            permitted.append(ep)
        else:
            excluded += 1
    action_stats: dict[str, dict[str, int]] = {}
    for ep in permitted:
        for action in ep.get("actions") or []:
            name = action.get("action") if isinstance(action, dict) else str(action)
            outcome = ep.get("outcome") or {}
            success = 1 if outcome.get("status") == "SUPPORTED" else 0
            stats = action_stats.setdefault(name, {"supported": 0, "total": 0})
            stats["total"] += 1
            stats["supported"] += success
    return {
        "episodes_considered": len(permitted),
        "episodes_excluded_no_permission": excluded,
        "action_stats": action_stats,
        "note": (
            "descriptive counts over explicitly permitted episodes only; "
            "not a probability model and never used to authorize"
        ),
    }


# ---------------------------------------------------------------------------
# persistent industrial intentions + monitoring
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class WatchItem:
    """A declared monitoring watch over persisted intent/state fields."""

    id: str
    intent_id: str
    field: str  # e.g. 'status', 'hypothesis_count'
    condition: str  # 'CHANGED', 'EQUALS:<value>', 'GREATER_THAN:<number>'


def evaluate_watch(
    watch: WatchItem, intent_state: dict[str, Any], previous_state: dict[str, Any]
) -> dict[str, Any]:
    """Evaluate one declared watch; returns triggered bool + observed values.

    Only declared fields are compared; unknown fields never trigger (fail-closed).
    """
    field = watch.field
    if field not in intent_state or field not in previous_state:
        return {"watch_id": watch.id, "triggered": False, "reason": "UNKNOWN field — fail-closed"}
    cur, prev = intent_state[field], previous_state[field]
    cond = watch.condition
    if cond == "CHANGED":
        triggered = cur != prev
    elif cond.startswith("EQUALS:"):
        triggered = str(cur) == cond[len("EQUALS:") :]
    elif cond.startswith("GREATER_THAN:"):
        try:
            triggered = exact_decimal(str(cur)) > exact_decimal(cond[len("GREATER_THAN:") :])
        except Exception:
            return {"watch_id": watch.id, "triggered": False, "reason": "non-numeric — fail-closed"}
    else:
        return {"watch_id": watch.id, "triggered": False, "reason": f"unknown condition {cond}"}
    return {
        "watch_id": watch.id,
        "triggered": triggered,
        "previous": prev,
        "current": cur,
    }


def monitor_intent(
    intent: dict[str, Any],
    watches: Sequence[WatchItem],
    previous_state: dict[str, Any],
) -> dict[str, Any]:
    """Monitor a persistent intent against declared watches.

    Returns triggered watches only; nothing is inferred beyond declarations.
    """
    state = intent.get("state") or {}
    results = [evaluate_watch(w, state, previous_state) for w in watches]
    triggered = [r for r in results if r["triggered"]]
    return {
        "intent_id": intent.get("id"),
        "checked_at": datetime.now(UTC).isoformat(),
        "watches_evaluated": len(results),
        "triggered": triggered,
        "note": "only declared watches/fields; UNKNOWN never triggers",
    }


# ---------------------------------------------------------------------------
# confidential discovery (tenant isolation, no existence leaks)
# ---------------------------------------------------------------------------


def visible_discovery_results(
    results: Sequence[dict[str, Any]], requester_org: str
) -> list[dict[str, Any]]:
    """Filter discovery results to the requester's own tenant.

    A result for another tenant is invisible — not even its existence is
    revealed (uniform empty list). Cross-tenant probes learn nothing.
    """
    return [r for r in results if r.get("organization_id") == requester_org]


# ---------------------------------------------------------------------------
# negative knowledge
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NegativeKnowledge:
    """First-class 'this does not work' record."""

    id: str
    organization_id: str
    statement: str
    rejected_alternative: dict[str, Any]
    evidence_ids: tuple[str, ...]
    recorded_at: datetime


def search_negative_knowledge(
    entries: Sequence[NegativeKnowledge], query_terms: Sequence[str], requester_org: str
) -> list[NegativeKnowledge]:
    """Search negative knowledge within the requester's tenant only.

    Matching is by declared term presence in the statement; cross-tenant
    entries are invisible.
    """
    terms = [t.lower() for t in query_terms if t]
    out = []
    for nk in entries:
        if nk.organization_id != requester_org:
            continue
        text = nk.statement.lower()
        if terms and all(t in text for t in terms):
            out.append(nk)
    return out


def suppress_rejected_alternatives(
    candidates: Sequence[dict[str, Any]],
    negative: Sequence[NegativeKnowledge],
    requester_org: str,
) -> dict[str, Any]:
    """Remove candidates already recorded as rejected (same tenant only).

    Returns kept + suppressed (with the negative-knowledge id that suppressed
    each). Suppression is by recorded rejection, not by similarity.
    """
    rejected_keys = {
        nk.id: json_key(nk.rejected_alternative)
        for nk in negative
        if nk.organization_id == requester_org
    }
    kept, suppressed = [], []
    for cand in candidates:
        key = json_key(cand)
        hit = next((nid for nid, rk in rejected_keys.items() if rk == key), None)
        if hit:
            suppressed.append({"candidate": cand, "suppressed_by": hit})
        else:
            kept.append(cand)
    return {"kept": kept, "suppressed": suppressed}


def json_key(obj: Any) -> str:
    import json

    return json.dumps(obj, sort_keys=True, default=str)


# ---------------------------------------------------------------------------
# value attribution (stages distinct, never merged)
# ---------------------------------------------------------------------------

VALUE_STAGES = ("DISCOVERED", "INVESTIGATED", "QUALIFIED", "CONTRACTED", "REALIZED")


def attribute_value(
    *,
    value_record: dict[str, Any],
    episode_id: str | None,
    evidence_ids: Sequence[str],
) -> dict[str, Any]:
    """Link a value record to the episode/evidence that produced it.

    The stage of the value record is preserved exactly; attribution never
    merges or promotes stages. Amounts stay exact decimals.
    """
    stage = value_record.get("stage")
    if stage not in VALUE_STAGES:
        raise DiscoveryNetworkError(f"unknown value stage {stage!r}; stages are never merged.")
    amount = value_record.get("amount")
    if amount is not None:
        exact_decimal(amount)  # raises on floats/non-decimals
    return {
        "value_record_id": value_record.get("id"),
        "stage": stage,
        "amount": str(amount) if amount is not None else None,
        "attributed_to_episode": episode_id,
        "evidence_ids": list(evidence_ids),
        "attributed_at": datetime.now(UTC).isoformat(),
        "invariant": "stage preserved exactly; attribution links, never merges or promotes",
    }


def stage_progression_is_valid(stages: Sequence[str]) -> bool:
    """Stages must strictly advance through the declared order; skipping ahead
    is allowed, going backwards or repeating a stage is not."""
    idx = [VALUE_STAGES.index(s) for s in stages if s in VALUE_STAGES]
    # strictly increasing: skipping ahead is allowed, repeating is not
    return all(b > a for a, b in zip(idx, idx[1:], strict=False))
