"""MD018-FINAL Section 11 — benchmark arms A–G acceptance tests."""

from __future__ import annotations

import json

from crr.benchmarks import run_benchmark_suite


def test_suite_schema_and_arms():
    r = run_benchmark_suite()
    assert r["benchmark_version"] == "1.0"
    arms = {x["arm"]: x for x in r["results"]}
    assert set(arms) == {"A", "B", "C", "D", "E", "F", "G"}
    # executable arms really executed
    assert arms["A"]["status"] == "EXECUTED"
    assert arms["B"]["status"] == "EXECUTED"
    assert arms["E"]["status"] == "EXECUTED"
    assert arms["F"]["status"] == "EXECUTED"
    assert arms["G"]["status"] == "EXECUTED"
    # model-dependent arms honestly blocked/partial, never fabricated
    assert arms["C"]["status"] == "BLOCKED"
    assert "BLOCKED_HARDWARE" in arms["C"]["blocked_stage"]
    assert arms["D"]["status"] == "PARTIAL"
    assert "BLOCKED" in arms["D"]["blocked_stage"]
    # every result carries a digest and the suite is digest-stable
    assert all(len(x["digest"]) == 64 for x in r["results"])
    assert r["suite_digest"] == run_benchmark_suite()["suite_digest"]


def test_arm_metrics_content():
    r = run_benchmark_suite()
    arms = {x["arm"]: x for x in r["results"]}
    a = arms["A"]["metrics"]
    assert a["matched"] == a["demands"] and a["investigation_cost"] == "0"
    b = arms["B"]["metrics"]
    assert 0 <= float(b["decision_quality"]) <= 1
    e = arms["E"]["metrics"]
    assert e["evpi"] == "20" and e["first_action"] == "RETRIEVAL"
    f = arms["F"]["metrics"]
    assert f["cross_tenant_leak"] == 0 and f["reuse_suppressed"] == 1
    g = arms["G"]["metrics"]
    assert g["episodes_excluded"] == 1  # permission gating enforced


def test_frozen_seed_and_population_recorded():
    r = run_benchmark_suite()
    assert r["frozen_seed"] and len(r["population_digest"]) == 64
    assert "SYNTHETIC" in r["label"]
    # output schema declared
    assert set(r["output_schema"]) == {"arm", "status", "metrics", "blocked_stage", "digest"}
    # JSON-serializable (frozen record)
    json.dumps(r)
