"""MD018 G11 — Industrial Simulation and Research Lab: reproducible synthetic
environments and frozen evaluation cases."""

from __future__ import annotations

import hashlib
import json

import pytest

from crr.simulation_lab import (
    FROZEN_CASES,
    FrozenCase,
    SimulationError,
    SyntheticEnvironment,
    reproducibility_check,
    run_environment,
    run_frozen_suite,
    verify_case,
)


def _env() -> SyntheticEnvironment:
    return SyntheticEnvironment(
        name="t-env",
        seed="seed-1",
        materials={"alu": "10"},
        stages=({"name": "sort", "yield_rate": "0.9", "stage_cost": "50"},),
        demands=({"material": "alu", "quantity": "100"},),
        capacity="1000",
    )


def test_environment_validation_fail_closed():
    with pytest.raises(SimulationError):
        SyntheticEnvironment(name="", seed="s", materials={}, stages=(), demands=(), capacity="1")
    with pytest.raises(SimulationError):
        SyntheticEnvironment(name="n", seed="s", materials={"m": "-1"}, stages=(),
                             demands=(), capacity="1")
    with pytest.raises(SimulationError):
        SyntheticEnvironment(name="n", seed="s", materials={}, stages=({"name": "x"},),
                             demands=(), capacity="1")  # missing yield_rate
    with pytest.raises(SimulationError):
        SyntheticEnvironment(name="n", seed="s", materials={}, stages=(),
                             demands=({"material": "m"},), capacity="1")  # missing quantity


def test_run_is_deterministic_and_digest_stable():
    env = _env()
    r1, r2 = run_environment(env), run_environment(env)
    assert r1 == r2 and r1["digest"] == r2["digest"]
    # digest covers the full canonical payload
    payload = {k: v for k, v in r1.items() if k != "digest"}
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    assert r1["digest"] == hashlib.sha256(canon.encode()).hexdigest()
    assert r1["label"].startswith("SYNTHETIC")
    # conforming = 100*0.9 = 90 ; revenue 10*90=900 ; cost 50 ; margin 850
    assert r1["results"][0]["conforming_output"] == "90"
    assert r1["results"][0]["margin"] == "850"


def test_reproducibility_check():
    assert reproducibility_check(_env(), 5)["reproducible"] is True
    with pytest.raises(SimulationError):
        reproducibility_check(_env(), 0)
    with pytest.raises(SimulationError):
        reproducibility_check(_env(), 21)


def test_frozen_suite_passes_and_cases_are_frozen():
    suite = run_frozen_suite()
    assert suite["all_passed"] and suite["cases"] == len(FROZEN_CASES) >= 2
    # each case pins a digest
    for case in FROZEN_CASES:
        assert case.expected_digest == run_environment(case.environment)["digest"]
        assert verify_case(case)["passed"] is True


def test_frozen_case_detects_drift():
    case = FROZEN_CASES[0]
    tampered = FrozenCase(
        case_id=case.case_id + "-tampered",
        environment=case.environment,
        expected_digest="0" * 64,
        description="tampered",
    )
    assert verify_case(tampered)["passed"] is False
    # changing the environment also breaks the pinned digest
    import dataclasses

    changed = dataclasses.replace(case.environment, seed="different-seed")
    drifted = FrozenCase(case_id="drift", environment=changed,
                         expected_digest=case.expected_digest)
    assert verify_case(drifted)["passed"] is False


def test_lab_never_touches_contracts_or_providers():
    import inspect

    import crr.simulation_lab as lab

    src = inspect.getsource(lab)
    for mod in ("execution", "reservation", "agreement", "transaction", "budget"):
        assert f"import crr.{mod}" not in src and f"from crr.{mod}" not in src
    # no provider activation
    assert "CRR_INTELLIGENCE_PROVIDERS" not in src
    public = [n for n in dir(lab) if not n.startswith("_")]
    assert not any(k in n.lower() for n in public
                   for k in ("contract", "reservation", "execute", "settle"))
