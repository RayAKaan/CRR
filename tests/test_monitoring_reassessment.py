"""R05 - change-driven monitoring reassessment tests."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crr.monitoring_reassessment import (
    ChangeEvent,
    plan_reassessments,
    reassess,
    reassessment_key,
)

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)

INTENTS = {
    "int_1": {
        "organization_id": "org_a",
        "revision": 3,
        "state": {"status": "ACTIVE", "price": "120"},
        "previous_state": {"status": "ACTIVE", "price": "100"},
        "watches": [
            {"id": "w1", "intent_id": "int_1", "field": "price", "condition": "CHANGED"},
            {"id": "w2", "intent_id": "int_1", "field": "missing_field", "condition": "CHANGED"},
        ],
        "assessment": {"at": "2026-12-14T00:00:00Z", "score": "unattractive"},
    }
}


def _change(**kw):
    base = dict(
        id="ch1",
        organization_id="org_a",
        change_type="PRICE_REVISION",
        dependency_id="dep_price",
        dependency_revision=2,
        affected_intents=("int_1",),
        at=NOW,
    )
    base.update(kw)
    return ChangeEvent(**base)


def test_plan_creates_job_for_affected_intent():
    jobs = plan_reassessments([_change()], INTENTS)
    assert len(jobs) == 1
    job = jobs[0]
    assert job["kind"] == "MONITORING_REASSESSMENT"
    assert job["intent_id"] == "int_1"
    assert job["payload"]["previous_assessment"]["score"] == "unattractive"


def test_dedup_identical_jobs():
    ch = _change()
    key = reassessment_key(ch, "int_1", 3)
    jobs = plan_reassessments([ch, ch], INTENTS, existing_keys=frozenset({key}))
    assert jobs == []


def test_tenant_isolation():
    ch = _change(organization_id="org_b")  # different tenant
    jobs = plan_reassessments([ch], INTENTS)
    assert jobs == []


def test_newer_revision_supersedes():
    older = _change(id="old", dependency_revision=2, at=NOW)
    newer = _change(id="new", dependency_revision=3, at=NOW + timedelta(seconds=1))
    jobs = plan_reassessments([older, newer], INTENTS)
    assert len(jobs) == 1
    assert jobs[0]["payload"]["change"]["id"] == "new"


def test_reassess_triggers_and_preserves_history():
    job = plan_reassessments([_change()], INTENTS)[0]
    out = reassess(job["payload"])
    # price changed 100 -> 120 -> triggered
    assert any(t["watch_id"] == "w1" for t in out["triggered"])
    # missing_field is UNKNOWN -> never triggers (fail closed)
    assert not any(t["watch_id"] == "w2" for t in out["triggered"])
    assert out["previous_assessment"]["score"] == "unattractive"
    assert out["new_assessment"]["attributed_to_change"] == "ch1"
    assert out["history_preserved"] is True


def test_durable_dispatch_integration():
    """The reassessment executes through the durable Cloud dispatch registry."""
    from crr.cloud_durable import dispatch

    job = plan_reassessments([_change()], INTENTS)[0]
    result = dispatch("MONITORING_REASSESSMENT", job["payload"])
    assert result["new_assessment"]["reassessed"] is True
    assert result["history_preserved"] is True
