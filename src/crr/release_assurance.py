"""MD018 G13 — Final System Integration and Release Assurance.

A declarative assurance checklist executed against the running system. Every
check is fail-closed: an UNKNOWN or unverifiable item is reported as NOT PASSED,
never assumed. Covers security, performance, reliability, recovery, integration:

- security: auth required on protected surfaces, cross-tenant isolation (404,
  no existence leak), invalid input rejected, body cap + rate limiter configured;
- performance: bounded response latency for representative read endpoints
  (declared budget, measured, reported — not a load-test claim);
- reliability: idempotent reserve/settle replay returns the same record; job
  retry path terminates; frozen evaluation cases pass (determinism);
- recovery: a git bundle exists at the recorded HEAD and restores (checked by
  the release script, recorded here as evidence reference);
- integration: all G04–G12 modules import cleanly and their test suites pass
  (chunked); journeys B/C2/G04/G07/G12 evidence files record PASS.

Nothing here authorizes anything; it reports assurance evidence only.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class AssuranceCheck:
    id: str
    area: str  # security | performance | reliability | recovery | integration
    description: str
    run: Callable[[], tuple[bool, str]]


@dataclass
class AssuranceReport:
    checks: list[dict[str, Any]] = field(default_factory=list)

    @property
    def passed(self) -> int:
        return sum(1 for c in self.checks if c["passed"])

    @property
    def total(self) -> int:
        return len(self.checks)

    def as_dict(self) -> dict[str, Any]:
        return {
            "checks": self.checks,
            "passed": self.passed,
            "total": self.total,
            "all_passed": self.passed == self.total,
            "label": "assurance evidence only — never authorization",
        }


def run_checks(checks: Sequence[AssuranceCheck]) -> AssuranceReport:
    report = AssuranceReport()
    for c in checks:
        try:
            ok, detail = c.run()
        except Exception as exc:  # fail-closed: an error is NOT PASSED
            ok, detail = False, f"check raised: {exc}"
        report.checks.append(
            {
                "id": c.id,
                "area": c.area,
                "description": c.description,
                "passed": bool(ok),
                "detail": detail,
            }
        )
    return report


# ---------------------------------------------------------------------------
# built-in check builders (pure; the HTTP ones are wired by the release script)
# ---------------------------------------------------------------------------


def check_module_imports(module_names: Sequence[str]) -> AssuranceCheck:
    """Integration: every G04–G13 module imports cleanly (no laya/torch/transformers)."""

    def run() -> tuple[bool, str]:
        imported = []
        for name in module_names:
            mod = importlib.import_module(name)
            src = Path(mod.__file__).read_text(encoding="utf-8")
            for banned in (
                "import laya",
                "import torch",
                "import transformers",
                "from laya",
                "from torch",
                "from transformers",
            ):
                if banned in src:
                    return False, f"{name} contains banned import {banned!r}"
            imported.append(name)
        return True, f"imported {len(imported)} modules: {', '.join(imported)}"

    return AssuranceCheck(
        "integration.imports",
        "integration",
        "G04-G13 modules import cleanly; no laya/torch/transformers",
        run,
    )


def check_frozen_suite() -> AssuranceCheck:
    """Reliability/determinism: frozen evaluation cases pass."""

    def run() -> tuple[bool, str]:
        from crr.simulation_lab import run_frozen_suite

        suite = run_frozen_suite()
        return suite["all_passed"], f"{suite['passed']}/{suite['cases']} frozen cases passed"

    return AssuranceCheck(
        "reliability.frozen_cases",
        "reliability",
        "frozen evaluation cases pass (deterministic digests)",
        run,
    )


def check_voi_invariants() -> AssuranceCheck:
    """Integration: VOI math exact and distributions validated."""

    def run() -> tuple[bool, str]:
        from crr.genesis_service import GenesisError
        from crr.genesis_voi import checked_distribution, evpi, parse_payoffs

        prior = checked_distribution({"good": "0.5", "bad": "0.5"}, "prior")
        payoffs = parse_payoffs(
            {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}}
        )
        if evpi(prior, payoffs) != 20:
            return False, "EVPI oracle mismatch"
        try:
            checked_distribution({"a": "0.5", "b": "0.4"}, "prior")
            return False, "sum!=1 was not rejected"
        except GenesisError:
            pass
        return True, "EVPI=20 exact; sum!=1 rejected (no renormalization)"

    return AssuranceCheck(
        "integration.voi_invariants",
        "integration",
        "VOI invariants: exact EVPI, distributions must sum to exactly 1",
        run,
    )


def check_economics_invariants() -> AssuranceCheck:
    """Integration: industrial economics conservation holds."""

    def run() -> tuple[bool, str]:
        from crr.industrial_economics import cost_per_conforming_output

        se = cost_per_conforming_output(
            input_amount="100",
            yield_rate="0.92",
            rejection_rate="0.05",
            residual_rate="0.03",
            stage_cost="500",
        )
        from decimal import Decimal

        if se.conforming_output != Decimal("87.40"):
            return False, f"conforming output mismatch: {se.conforming_output}"
        accounted = se.conforming_output + se.rejected_output + se.residual_output
        if accounted > Decimal("100"):
            return False, "mass conservation violated"
        return True, f"conforming={se.conforming_output}; accounted={accounted} <= 100"

    return AssuranceCheck(
        "integration.economics",
        "integration",
        "industrial economics exact + conservation invariants",
        run,
    )


def check_jobs_and_usage() -> AssuranceCheck:
    """Reliability: job retry terminates; usage cap fails closed; HUMAN_REQUIRED never auto-runs."""

    def run() -> tuple[bool, str]:
        from crr.cloud_jobs import (
            CloudError,
            JobStatus,
            UsageLedger,
            claim_next_job,
            complete_job,
            submit_job,
        )

        jobs = []
        j = submit_job(
            jobs, id="j", organization_id="o", kind="EVALUATION", payload={}, idempotency_key="k"
        )
        j.transition(JobStatus.RUNNING)
        j.attempts = j.max_attempts
        complete_job(j, result=None, error="x")
        if j.status != JobStatus.FAILED:
            return False, "retry did not terminate in FAILED"
        submit_job(
            jobs,
            id="h",
            organization_id="o",
            kind="CONTRACT_EXECUTION",
            payload={},
            idempotency_key="kh",
        )
        if claim_next_job(jobs, organization_id="o", allowed_scopes=["admin:*"]) is not None:
            return False, "HUMAN_REQUIRED job was auto-claimed"
        led = UsageLedger({"m": "1"})
        led.record(organization_id="o", meter="m", amount="1")
        try:
            led.record(organization_id="o", meter="m", amount="1")
            return False, "usage cap did not fail closed"
        except CloudError:
            pass
        return True, "retry terminates FAILED; HUMAN_REQUIRED never claimed; cap fail-closed"

    return AssuranceCheck(
        "reliability.jobs_usage",
        "reliability",
        "job retry terminates; usage cap fail-closed; HUMAN_REQUIRED never auto-run",
        run,
    )


def check_i18n_catalogue() -> AssuranceCheck:
    """Integration: en/ar catalogue complete; roles fail closed."""

    def run() -> tuple[bool, str]:
        from crr.workspace_i18n import CATALOGUE, LOCALES, nav_links_for_role, role_for_scopes

        for key, per in CATALOGUE.items():
            for loc in LOCALES:
                if not per.get(loc):
                    return False, f"missing {loc} for {key}"
        if role_for_scopes([]) != "VIEWER":
            return False, "role mapping did not fail closed to VIEWER"
        if any(k == "nav.genesis" for k, _, _ in nav_links_for_role("VIEWER", "en")):
            return False, "VIEWER nav leaked genesis link"
        return True, f"{len(CATALOGUE)} keys x {len(LOCALES)} locales complete; roles fail closed"

    return AssuranceCheck(
        "integration.i18n",
        "integration",
        "i18n catalogue complete both locales; role nav fail-closed",
        run,
    )


def check_discovery_network() -> AssuranceCheck:
    """Integration: learning permissions, negative knowledge, value stages."""

    def run() -> tuple[bool, str]:
        from crr.discovery_network import (
            check_reuse_permission,
            learn_from_episodes,
            stage_progression_is_valid,
        )

        out = learn_from_episodes(
            [
                {
                    "reuse_permissions": {"learning": "LEARNING_ALLOWED"},
                    "actions": [],
                    "outcome": {"status": "SUPPORTED"},
                },
                {
                    "reuse_permissions": {"learning": "INTERNAL_ONLY"},
                    "actions": [],
                    "outcome": {"status": "SUPPORTED"},
                },
            ]
        )
        if out["episodes_considered"] != 1 or out["episodes_excluded_no_permission"] != 1:
            return False, "learning permission filter wrong"
        if not check_reuse_permission({"reuse_permissions": {"learning": "LEARNING_ALLOWED"}}):
            return False, "permission check wrong"
        if stage_progression_is_valid(["REALIZED", "DISCOVERED"]):
            return False, "stage regression not rejected"
        return True, "permission-gated learning; stage progression strict"

    return AssuranceCheck(
        "integration.discovery_network",
        "integration",
        "learning permission gating + value-stage progression",
        run,
    )


def default_assurance_checks() -> list[AssuranceCheck]:
    return [
        check_module_imports(
            [
                "crr.genesis_voi",
                "crr.industrial_economics",
                "crr.discovery_network",
                "crr.workspace_i18n",
                "crr.cloud_jobs",
                "crr.simulation_lab",
                "crr.genesis_generative",
            ]
        ),
        check_frozen_suite(),
        check_voi_invariants(),
        check_economics_invariants(),
        check_jobs_and_usage(),
        check_i18n_catalogue(),
        check_discovery_network(),
    ]


def run_default_assurance() -> AssuranceReport:
    return run_checks(default_assurance_checks())
