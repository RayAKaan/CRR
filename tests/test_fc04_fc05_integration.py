"""MD018-FINAL-CLOSURE FC04 + FC05 integration proof.

FC04: Core + knowledge + Qualification Capital wired together — a discovery
run attaches qualification-gap assessments computed from knowledge and
evidence; processor/gap economics are exact-decimal; unqualified knowledge
never authorizes a mandatory requirement.

FC05: the learning pipeline is wired — a run persists a permission-gated
learning episode with justified stopping, attributable rejection causes
(negative knowledge) and value attribution with distinct stages.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from test_genesis_md018 import GENESIS_SCOPES, auth, make_client, seed_tenant  # noqa: F401
from test_knowledge_qualification_md018 import NOW  # noqa: F401

from crr.genesis_model import LearningEpisode, OpportunityHypothesis, ValueRecord
from crr.industrial_economics import (
    capability_gap_economics,
    cost_per_conforming_output,
    participant_economics,
)
from crr.qualification_service import assess_gap


def _run_org(org="org_fc0405"):
    client, token, engine = make_client(org, GENESIS_SCOPES + ["admin:*"])
    seed_tenant(engine, org)
    client.post("/v1/knowledge/fixtures/load", headers=auth(token))
    app = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "app_molding",
            "kind": "APPLICATION",
            "state": "QUALIFIED_WITHIN_SCOPE",
            "content": {
                "requirements": [
                    {
                        "requirement_id": "r1",
                        "property": "density",
                        "mandatory": True,
                        "kind": "min",
                        "value": "0.9",
                        "unit": "g/cm3",
                    }
                ]
            },
        },
    )
    assert app.status_code == 200, app.text
    # unqualified research evidence must not become authoritative
    bad = client.post(
        "/v1/knowledge/entries",
        headers=auth(token),
        json={
            "entry_id": "app_x",
            "kind": "APPLICATION",
            "state": "RESEARCHED_UNQUALIFIED",
            "content": {
                "requirements": [
                    {
                        "requirement_id": "r2",
                        "property": "density",
                        "mandatory": True,
                        "kind": "min",
                        "value": "0.9",
                        "unit": "g/cm3",
                    }
                ]
            },
        },
    )
    assert bad.status_code == 200 and bad.json()["data"]["authoritative_usable"] is False
    client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "s1", "objective_text": "x", "mode": "EXPLORE", "bounds": {"max_depth": 2}},
    )
    run = client.post("/v1/genesis/sessions/s1/run", headers=auth(token))
    assert run.status_code == 200, run.text
    return client, token, engine, run.json()["data"]


def test_fc04_qualification_attached_to_discovery_run():
    client, token, engine, summary = _run_org()
    qual = summary["qualification"]
    assert qual["requirements_evaluated"] == 1, qual
    assert len(qual["assessments"]) >= 1
    ses = client.get("/v1/genesis/sessions/s1", headers=auth(token)).json()["data"]
    assert ses["state"]["qualification_assessments"]
    # gap assessment itself is persisted and attributable (Qualification Capital)
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as db:
        gap = assess_gap(
            db,
            org="org_fc0405",
            session_id="s1",
            proposed_scope={"application": "app_molding"},
            requirements=[
                {
                    "requirement_id": "r1",
                    "property": "density",
                    "mandatory": True,
                    "kind": "min",
                    "value": "0.9",
                    "unit": "g/cm3",
                }
            ],
            evidence=[],
            registry=None,
            knowledge_revision="rev-test",
            hypothesis_id=None,
        )
        assert gap.investigation_actions or gap.suppressed_redundant is not None


def test_fc04_processor_and_gap_economics_exact_decimal():
    pe = participant_economics(
        perspective="SUPPLIER",
        conforming_output="20",
        price_per_unit="50",
        unit_cost="10",
        fixed_cost="100",
    )
    assert Decimal(pe.margin) == pe.margin
    # processor economics: cost per conforming output, exact, conservation kept
    ce = cost_per_conforming_output(
        input_amount="100",
        yield_rate="0.92",
        rejection_rate="0.05",
        stage_cost="1100",
        residual_rate="0.03",
    )
    assert ce.conforming_output == Decimal("100") * Decimal("0.92") * Decimal("0.95")
    assert ce.cost_per_conforming_unit == Decimal("1100") / ce.conforming_output
    # conservation: conforming + rejected + residual never exceeds input
    assert ce.conforming_output + ce.rejected_output + ce.residual_output <= ce.input_amount
    gap = capability_gap_economics(
        required_capability="200",
        current_capability="150",
        upgrade_cost="500",
        benefit_per_unit_gap_closed="2",
        horizon_units="100",
    )
    assert gap["gap"] == "50" and gap["expected_benefit"] == "10000"
    assert gap["net"] == "9500" and gap["worth_upgrading"] is True
    assert "boundary" in gap


def test_fc05_learning_episode_negative_knowledge_value_attribution():
    client, token, engine, summary = _run_org("org_fc0405b")
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as db:
        eps = db.scalars(
            select(LearningEpisode).where(LearningEpisode.organization_id == "org_fc0405b")
        ).all()
        assert eps, "no learning episode persisted"
        ep = eps[0]
        assert ep.stopping_reason
        assert ep.reuse_permissions["share_cross_tenant"] is False
        vals = db.scalars(
            select(ValueRecord).where(ValueRecord.organization_id == "org_fc0405b")
        ).all()
        assert vals and vals[0].stage in ("IDENTIFIED", "CONDITIONAL")
        hyps = db.scalars(
            select(OpportunityHypothesis).where(
                OpportunityHypothesis.organization_id == "org_fc0405b"
            )
        ).all()
        assert any(h.status in ("SUPPORTED", "REJECTED") for h in hyps)
        for h in [h for h in hyps if h.status == "REJECTED"]:
            assert h.blockers  # negative knowledge: attributable causes
    vals = client.get("/v1/genesis/value", headers=auth(token)).json()["data"]
    assert vals and vals[0]["stage"] in ("IDENTIFIED", "CONDITIONAL")
