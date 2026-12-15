"""MD018 G13 — Final System Integration and Release Assurance (service-level)."""

from __future__ import annotations

import json
from pathlib import Path

from crr.release_assurance import (
    AssuranceCheck,
    run_checks,
    run_default_assurance,
)

REPO = Path(__file__).resolve().parent.parent


def test_default_assurance_all_passed():
    report = run_default_assurance()
    d = report.as_dict()
    assert d["all_passed"] is True, json.dumps(d, indent=1)
    areas = {c["area"] for c in d["checks"]}
    assert {"integration", "reliability"} <= areas
    assert d["label"].startswith("assurance evidence only")


def test_check_failure_is_fail_closed():
    def bad():
        raise RuntimeError("boom")

    def ok():
        return True, "fine"

    report = run_checks(
        [
            AssuranceCheck("t.ok", "security", "ok check", ok),
            AssuranceCheck("t.bad", "security", "raising check", bad),
        ]
    )
    d = report.as_dict()
    assert d["checks"][0]["passed"] is True
    assert d["checks"][1]["passed"] is False  # exception -> NOT PASSED
    assert "check raised" in d["checks"][1]["detail"]
    assert d["all_passed"] is False


def test_g13_evidence_file_records_8_of_8():
    text = (REPO / "scripts" / "demo_md018_release_assurance_g13_evidence.txt").read_text()
    assert "8/8 PASS" in text


def test_assurance_report_covers_g04_g13_modules():
    report = run_default_assurance()
    imports = next(c for c in report.checks if c["id"] == "integration.imports")
    for mod in (
        "genesis_voi",
        "industrial_economics",
        "discovery_network",
        "workspace_i18n",
        "cloud_jobs",
        "simulation_lab",
        "genesis_generative",
    ):
        assert mod in imports["detail"]


def test_release_assurance_script_is_stdlib_only():
    src = (REPO / "scripts" / "demo_md018_release_assurance_g13.py").read_text()
    assert "import requests" not in src and "import httpx" not in src
    assert "urllib.request" in src
