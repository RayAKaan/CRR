"""MD018 G08 — Learning Intelligence and Economic Discovery Network."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from crr.discovery_network import (
    DiscoveryNetworkError,
    NegativeKnowledge,
    WatchItem,
    attribute_value,
    check_reuse_permission,
    evaluate_watch,
    learn_from_episodes,
    monitor_intent,
    search_negative_knowledge,
    stage_progression_is_valid,
    suppress_rejected_alternatives,
    visible_discovery_results,
)

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def _ep(perm: str, status: str, action: str = "RETRIEVAL") -> dict:
    return {
        "reuse_permissions": {"learning": perm},
        "actions": [{"action": action}],
        "outcome": {"status": status},
    }


def test_learning_only_from_permitted_episodes():
    out = learn_from_episodes(
        [
            _ep("LEARNING_ALLOWED", "SUPPORTED"),
            _ep("LEARNING_ALLOWED", "REJECTED"),
            _ep("INTERNAL_ONLY", "SUPPORTED"),  # excluded
            _ep("QUOTE_WITH_ATTRIBUTION", "SUPPORTED"),  # not learning-allowed
        ]
    )
    assert out["episodes_considered"] == 2
    assert out["episodes_excluded_no_permission"] == 2
    assert out["action_stats"]["RETRIEVAL"] == {"supported": 1, "total": 2}
    assert "never used to authorize" in out["note"]
    assert check_reuse_permission(_ep("LEARNING_ALLOWED", "SUPPORTED")) is True
    assert check_reuse_permission(_ep("INTERNAL_ONLY", "SUPPORTED")) is False


def test_monitoring_declared_watches_fail_closed():
    w_changed = WatchItem("w1", "i1", "status", "CHANGED")
    r = evaluate_watch(w_changed, {"status": "ACTIVE"}, {"status": "DRAFT"})
    assert r["triggered"] is True
    r2 = evaluate_watch(w_changed, {"status": "ACTIVE"}, {"status": "ACTIVE"})
    assert r2["triggered"] is False
    # unknown field never triggers
    r3 = evaluate_watch(WatchItem("w2", "i1", "secret_field", "CHANGED"), {}, {})
    assert r3["triggered"] is False and "fail-closed" in r3["reason"]
    # numeric condition
    w_gt = WatchItem("w3", "i1", "hypothesis_count", "GREATER_THAN:3")
    assert evaluate_watch(w_gt, {"hypothesis_count": "5"}, {"hypothesis_count": "1"})["triggered"]
    assert evaluate_watch(w_gt, {"hypothesis_count": "5"}, {"hypothesis_count": "1"})["triggered"]
    # non-numeric fails closed
    w_bad = WatchItem("w4", "i1", "status", "GREATER_THAN:3")
    assert not evaluate_watch(w_bad, {"status": "ACTIVE"}, {"status": "DRAFT"})["triggered"]
    out = monitor_intent(
        {"id": "i1", "state": {"status": "ACTIVE"}}, [w_changed], {"status": "DRAFT"}
    )
    assert out["triggered"] and out["watches_evaluated"] == 1


def test_confidential_discovery_no_cross_tenant_leak():
    results = [
        {"organization_id": "org_a", "id": "r1"},
        {"organization_id": "org_b", "id": "r2"},
    ]
    assert visible_discovery_results(results, "org_a") == [results[0]]
    assert visible_discovery_results(results, "org_b") == [results[1]]
    # unknown tenant sees nothing — not even existence
    assert visible_discovery_results(results, "org_c") == []


def test_negative_knowledge_search_and_suppression():
    nk = NegativeKnowledge(
        "nk1",
        "org1",
        "HDPE pipe route rejected: no qualified lab",
        {"route": "hdpe"},
        ("ev1",),
        NOW,
    )
    assert [n.id for n in search_negative_knowledge([nk], ["hdpe", "lab"], "org1")] == ["nk1"]
    # cross-tenant invisible
    assert search_negative_knowledge([nk], ["hdpe"], "org2") == []
    # non-matching term
    assert search_negative_knowledge([nk], ["ldpe"], "org1") == []
    out = suppress_rejected_alternatives([{"route": "hdpe"}, {"route": "ldpe"}], [nk], "org1")
    assert len(out["kept"]) == 1 and out["kept"][0]["route"] == "ldpe"
    assert out["suppressed"][0]["suppressed_by"] == "nk1"
    # suppression is by recorded rejection, not similarity: similar-but-not-equal kept
    out2 = suppress_rejected_alternatives([{"route": "hdpe-2"}], [nk], "org1")
    assert out2["kept"] == [{"route": "hdpe-2"}] and out2["suppressed"] == []


def test_value_attribution_preserves_stage():
    v = attribute_value(
        value_record={"id": "v1", "stage": "INVESTIGATED", "amount": "42.50"},
        episode_id="ep1",
        evidence_ids=["ev1"],
    )
    assert v["stage"] == "INVESTIGATED" and v["amount"] == "42.50"
    assert v["attributed_to_episode"] == "ep1"
    with pytest.raises(DiscoveryNetworkError):
        attribute_value(
            value_record={"id": "v2", "stage": "MERGED"}, episode_id=None, evidence_ids=[]
        )
    from crr.domain.quantity import QuantityValidationError

    with pytest.raises(QuantityValidationError):
        attribute_value(
            value_record={"id": "v3", "stage": "DISCOVERED", "amount": 1.5},
            episode_id=None,
            evidence_ids=[],
        )
    assert stage_progression_is_valid(["DISCOVERED", "QUALIFIED", "REALIZED"])
    assert stage_progression_is_valid(["DISCOVERED", "REALIZED"])  # skipping allowed
    assert not stage_progression_is_valid(["REALIZED", "DISCOVERED"])  # backwards rejected
    assert not stage_progression_is_valid(["QUALIFIED", "QUALIFIED"])  # repeat rejected
