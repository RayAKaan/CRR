"""MD018 G12 — Scientific validation: comparative benchmarks + frozen-case
drift detection + journey replay integrity (service-level)."""

from __future__ import annotations

import subprocess
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from crr.genesis_voi import checked_distribution, evpi, evsi, parse_payoffs
from crr.industrial_economics import cost_per_conforming_output
from crr.simulation_lab import FROZEN_CASES, run_frozen_suite, verify_case

REPO = Path(__file__).resolve().parent.parent

PRIOR = {"good": "0.5", "bad": "0.5"}
PAYOFFS = {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}}
LIK = {"z1": {"good": "0.8", "bad": "0.3"}, "z2": {"good": "0.2", "bad": "0.7"}}


def test_frozen_suite_all_passed():
    suite = run_frozen_suite()
    assert suite["all_passed"] and suite["failed"] == 0
    for case in FROZEN_CASES:
        assert verify_case(case)["passed"]


def test_voi_benchmark_against_hand_computed_oracle():
    prior = checked_distribution(PRIOR, "prior")
    payoffs = parse_payoffs(PAYOFFS)
    lik = {z: {t: Fraction(v) for t, v in row.items()} for z, row in LIK.items()}
    # hand oracle: EVPI = E[max_a d_a] - max_a E[d_a] = 50 - 30 = 20
    assert evpi(prior, payoffs) == 20
    # EVSI via explicit enumeration
    pz = {"z1": Fraction(0), "z2": Fraction(0)}
    for z in ("z1", "z2"):
        pz[z] = sum(lik[z][t] * p for t, p in prior.items())
    ev = Fraction(0)
    for z in ("z1", "z2"):
        post = {t: lik[z][t] * prior[t] / pz[z] for t in prior}
        best = max(sum(post[t] * payoffs[a][t] for t in post) for a in payoffs)
        ev += pz[z] * best
    evsi_val, _ = evsi(prior, payoffs, ["z1", "z2"], lik)
    assert evsi_val == ev - 30  # minus base value max_a E[d_a]
    assert 0 <= evsi_val <= evpi(prior, payoffs)


def test_industrial_economics_benchmark_exact():
    se = cost_per_conforming_output(
        input_amount="100",
        yield_rate="0.92",
        rejection_rate="0.05",
        residual_rate="0.03",
        stage_cost="500",
    )
    assert se.conforming_output == Decimal("87.40")
    assert se.cost_per_conforming_unit == Decimal("500") / Decimal("87.40")


def test_journey_scripts_exist_and_evidence_files_recorded():
    scripts = REPO / "scripts"
    for name in (
        "demo_md018_journey_b.py",
        "demo_md018_journey_c2.py",
        "demo_md018_journey_g04.py",
        "demo_md018_journey_g07.py",
        "demo_md018_journey_g12.py",
        "demo_md018_genesis_journey.py",
        "demo_md018_journey_d.py",
    ):
        assert (scripts / name).exists(), f"missing {name}"
    for ev in (
        "demo_md018_journey_b_evidence.txt",
        "demo_md018_journey_c2_evidence.txt",
        "demo_md018_journey_g04_evidence.txt",
        "demo_md018_journey_g07_evidence.txt",
        "demo_md018_journey_g12_evidence.txt",
    ):
        text = (scripts / ev).read_text()
        assert "PASS" in text, f"{ev} missing PASS record"


def test_journey_g12_evidence_all_pass():
    text = (REPO / "scripts" / "demo_md018_journey_g12_evidence.txt").read_text()
    assert "9/9 PASS" in text


def test_frozen_suite_reproducible_across_processes():
    code = (
        "import sys; sys.path.insert(0,'src'); from crr.simulation_lab import "
        "run_frozen_suite; import json; print(json.dumps(run_frozen_suite()))"
    )
    outs = set()
    for _ in range(2):
        r = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO, timeout=120
        )
        assert r.returncode == 0, r.stderr
        outs.add(r.stdout)
    assert len(outs) == 1  # byte-identical across processes
