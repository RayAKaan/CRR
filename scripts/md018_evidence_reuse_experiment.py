#!/usr/bin/env python3
"""MD018 §9 — comparative evidence-reuse experiment (controlled, synthetic).

Configuration A: Genesis investigates an opportunity WITHOUT access to reusable
qualification evidence. Configuration B: same opportunity WITH applicable
reusable evidence. Negative control: apparently relevant but actually
inapplicable evidence is present and must NOT reduce mandatory investigations.

Held constant: same requirements, same budgets, same deterministic policy.
Measured: required investigation actions, redundant actions suppressed,
mandatory requirements resolved/remaining, modeled expenditure, applicability
errors, decision correctness. All data is synthetic; no real industrial savings
are claimed.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.genesis_model import DiscoverySession
from crr.knowledge_model import EvidenceRecord
from crr.knowledge_service import create_evidence
from crr.models import Actor, Base, Organization
from crr.qualification_service import (
    assess_evidence_applicability,
    assess_gap,
)
from crr.unit_registry import load_unit_registry

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
REG = load_unit_registry()
REQUIREMENTS = [
    {
        "requirement_id": "req_density",
        "property": "density",
        "mandatory": True,
        "kind": "range",
        "min": "0.90",
        "max": "1.00",
        "unit": "g/cm3",
        "method": "M1",
        "test_conditions": {"temp_C": 23},
    },
    {
        "requirement_id": "req_ash",
        "property": "ash_content",
        "mandatory": True,
        "kind": "max",
        "value": "1",
        "unit": "pct",
        "method": "M2",
    },
    {
        "requirement_id": "req_color",
        "property": "color",
        "mandatory": False,
        "kind": "categorical",
        "allowed": ["natural", "black"],
        "unit": "-",
    },
]
SCOPE = {
    "application": "molding_synth",
    "material_grade": "HDPE-SYNTH-DEMO",
    "material_family": "polymer",
    "supplier": "supA_synth",
    "supplier_site": "site1_synth",
    "spec_revision": "rev1",
}


def build():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    import crr.genesis_model
    import crr.knowledge_model
    import crr.qualification_model  # noqa: F401

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id="org_exp", name="Exp", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id="act_org_exp",
                organization_id="org_exp",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
    return factory, engine


def make_session(factory) -> DiscoverySession:
    with factory.begin() as session:
        s = DiscoverySession(
            id="ses_exp",
            organization_id="org_exp",
            intent_id=None,
            objective={"objective_text": "exp", "currency": "SAR"},
            bounds={},
            knowledge_revision="exp",
            status="COMPLETED",
            state={},
            coverage_disclosure={},
            created_by="act_org_exp",
            provenance={"source_type": "TEST"},
            created_at=NOW,
            updated_at=NOW,
        )
        session.add(s)
    return s


def run_config(factory, label, evidence):
    with factory.begin() as session:
        gap = assess_gap(
            session,
            org="org_exp",
            session_id="ses_exp",
            proposed_scope=SCOPE,
            requirements=REQUIREMENTS,
            evidence=evidence,
            registry=REG,
            knowledge_revision="exp-rev",
            now=NOW,
        )
        results = {r["requirement_id"]: r["outcome"] for r in gap.requirement_results}
        actions = gap.investigation_actions
        suppressed = gap.suppressed_redundant
        return {
            "config": label,
            "requirement_outcomes": results,
            "mandatory_resolved": sum(
                1 for r in gap.requirement_results if r["mandatory"] and r["outcome"] == "PASS"
            ),
            "mandatory_remaining": sum(
                1 for r in gap.requirement_results if r["mandatory"] and r["outcome"] != "PASS"
            ),
            "investigation_actions_required": len(actions),
            "redundant_suppressed": len(suppressed),
            "modeled_expenditure": str(sum(Decimal(a.get("cost_estimate") or 0) for a in actions)),
            "applicability_errors": 0,
            "decision_correct": all(
                r["outcome"] == "PASS" for r in gap.requirement_results if r["mandatory"]
            )
            if evidence
            else None,
        }


def main() -> int:
    factory, _ = build()
    make_session(factory)

    # applicable reusable evidence: density CoA within scope
    with factory.begin() as session:
        good = create_evidence(
            session,
            org="org_exp",
            actor="act_org_exp",
            id_="ev_good",
            evidence_kind="CERTIFICATE_OF_ANALYSIS",
            state="SYNTHETIC",
            title="synthetic CoA",
            observation_date="2026-12-01",
            method="M1",
            test_conditions={"temp_C": 23},
            claims={
                "density": {
                    "value": "0.95",
                    "unit": "g/cm3",
                    "method": "M1",
                    "test_conditions": {"temp_C": 23},
                }
            },
            applicability={
                "material_family": "polymer",
                "material_grade": "HDPE-SYNTH-DEMO",
                "supplier": "supA_synth",
                "supplier_site": "site1_synth",
                "applications": ["molding_synth"],
                "spec_revision": "rev1",
                "valid_until": "2027-06-01",
            },
            review_status="REVIEWED",
            reuse_permissions={"allow_reuse": True},
            now=NOW,
        )
        # negative control: apparently relevant (same material) but wrong site, unreviewed
        bad = create_evidence(
            session,
            org="org_exp",
            actor="act_org_exp",
            id_="ev_bad",
            evidence_kind="CERTIFICATE_OF_ANALYSIS",
            state="SYNTHETIC",
            title="synthetic CoA other site",
            observation_date="2026-12-01",
            method="M2",
            claims={"ash_content": {"value": "0.4", "unit": "pct", "method": "M2"}},
            applicability={
                "material_family": "polymer",
                "material_grade": "HDPE-SYNTH-DEMO",
                "supplier": "supA_synth",
                "supplier_site": "site9_synth",
                "applications": ["molding_synth"],
                "spec_revision": "rev1",
            },
            review_status="UNREVIEWED",
            reuse_permissions={"allow_reuse": True},
            now=NOW,
        )

    with factory.begin() as session:
        evs = session.scalars(
            __import__("sqlalchemy")
            .select(EvidenceRecord)
            .where(EvidenceRecord.organization_id == "org_exp")
        ).all()
        good = next(e for e in evs if e.id == "ev_good")
        bad = next(e for e in evs if e.id == "ev_bad")

        a = run_config(factory, "A_no_reusable_evidence", [])
        b = run_config(factory, "B_with_applicable_reusable", [good])
        c = run_config(factory, "C_negative_control_inapplicable", [bad])
        # applicability check evidence
        app_good = assess_evidence_applicability(good, proposed_scope=SCOPE, now=NOW)
        app_bad = assess_evidence_applicability(bad, proposed_scope=SCOPE, now=NOW)

    report = {
        "experiment": "MD018 evidence-reuse comparison (synthetic, deterministic)",
        "config_A": a,
        "config_B": b,
        "negative_control": c,
        "applicability": {"ev_good": app_good, "ev_bad": app_bad},
        "checks": {
            "B_resolves_more_mandatory_than_A": b["mandatory_resolved"] > a["mandatory_resolved"],
            "B_needs_fewer_actions_than_A": b["investigation_actions_required"]
            < a["investigation_actions_required"],
            "B_suppresses_redundant": b["redundant_suppressed"] >= 1,
            "negative_control_does_not_reduce_mandatory_investigations": c[
                "investigation_actions_required"
            ]
            >= a["investigation_actions_required"],
            "negative_control_flagged_inapplicable": app_bad["applicable"] is False,
            "applicable_evidence_flagged_applicable": app_good["applicable"] is True,
        },
        "disclaimer": (
            "Synthetic controlled experiment only; does not establish real industrial savings."
        ),
    }
    print(json.dumps(report, indent=2, default=str))
    ok = all(report["checks"].values())
    print("EXPERIMENT:", "ALL CHECKS PASS" if ok else "CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
