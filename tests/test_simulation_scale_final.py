"""MD018-FINAL Section 10 — scaled simulation lab acceptance tests."""

from __future__ import annotations

from crr.simulation_scale import (
    MATERIAL_FAMILIES,
    MIN_CAPABILITIES,
    MIN_FROZEN_CASES,
    MIN_ORGS,
    MIN_RECORDS,
    ScaleError,
    build_frozen_cases,
    generate_population,
    leak_scan,
    population_stats,
    scaling_workload,
    verify_frozen_cases,
)


def test_population_meets_scale_requirements():
    pop = generate_population()
    st = population_stats(pop)
    assert st["organizations"] >= MIN_ORGS
    assert st["material_families"] >= 10 and len(MATERIAL_FAMILIES) >= 10
    assert st["combined_records"] >= MIN_RECORDS
    assert st["capabilities"] >= MIN_CAPABILITIES
    # scenario variety present
    assert st["successful_opportunities"] > 0
    assert st["unsuccessful_opportunities"] > 0
    outcomes = {o["outcome"] for o in pop.opportunities}
    assert any("REJECTED" in o for o in outcomes)
    # supply disruptions / unqualified capabilities present
    assert any(not r["available"] for r in pop.resource_states)
    assert any(not c["qualified"] for c in pop.capabilities)


def test_population_reproducible_from_seed():
    a = generate_population()
    b = generate_population()
    assert a.digest == b.digest
    c = generate_population("other-seed")
    assert c.digest != a.digest


def test_frozen_cases_at_least_200_and_all_pass():
    pop = generate_population()
    cases = build_frozen_cases(pop)
    assert len(cases) >= MIN_FROZEN_CASES
    v = verify_frozen_cases(cases)
    assert v["all_passed"] and v["failed"] == 0
    # drift detection still works at scale
    import dataclasses

    tampered = dataclasses.replace(cases[0], expected_digest="0" * 64)
    assert verify_frozen_cases([tampered])["all_passed"] is False


def test_leak_scan_clean():
    pop = generate_population()
    cases = build_frozen_cases(pop)
    scan = leak_scan(cases)
    assert scan["leak_free"] and scan["leaks"] == []
    assert scan["cases_scanned"] >= MIN_FROZEN_CASES


def test_scaling_workload_oracle_beats_greedy_on_same_set():
    pop = generate_population()
    w = scaling_workload(pop)
    assert w["comparison_items"] == 16
    assert w["oracle_beats_greedy_same_set"] is True
    assert w["scaling_items"] >= 150
    assert w["oracle_elapsed_seconds"] < 60


def test_case_count_floor_enforced():
    import pytest

    pop = generate_population()
    with pytest.raises(ScaleError):
        build_frozen_cases(pop, count=10)
