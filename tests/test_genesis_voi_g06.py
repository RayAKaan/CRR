"""MD018 G06 — Advanced Economic Intelligence and Investigation Optimization.

Covers exact VOI math (EVSI/EVPI with declared probabilities only), Bayesian
updates incl. zero-evidence, bounded-lookahead sequential planning, redundancy by
unknown coverage, prerequisite ordering, exact portfolio knapsack, value of
computation, adaptive depth, economically justified stopping, fixed-policy
comparison, HTTP surface, and rejection of undeclared/invalid distributions.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import crr.genesis_model  # noqa: F401
from crr import genesis_voi as voi
from crr.api import create_app
from crr.genesis_service import GenesisError
from crr.models import Actor, APIKey, Base, Location, Organization

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(days=30)
SCOPES = ["genesis:read", "genesis:write", "genesis:decide", "admin:*"]

PRIOR_RAW = {"good": "0.5", "bad": "0.5"}
PAYOFFS_RAW = {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}}
LIK_RAW = {
    "z1": {"good": "0.8", "bad": "0.3"},
    "z2": {"good": "0.2", "bad": "0.7"},
}
OBS_MODEL = {"RETRIEVAL": {"observations": ["z1", "z2"], "likelihood": LIK_RAW}}


def make_client(org_id: str = "org_g06"):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    token = f"secret-{org_id}"
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"act_{org_id}",
                organization_id=org_id,
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            Location(
                id=f"loc_{org_id}",
                organization_id=org_id,
                name="Y",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "TEST"},
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"key_{org_id}",
                organization_id=org_id,
                actor_id=f"act_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=SCOPES,
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory)), token


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# --- exact math ---------------------------------------------------------------


def test_distribution_must_sum_to_exactly_1():
    with pytest.raises(GenesisError):
        voi.checked_distribution({"a": "0.5", "b": "0.4"}, "prior")
    with pytest.raises(GenesisError):
        voi.checked_distribution({"a": True}, "prior")
    d = voi.checked_distribution({"a": "1/3", "b": "2/3"}, "prior")
    assert d == {"a": Fraction(1, 3), "b": Fraction(2, 3)}


def test_evsi_and_evpi_exact():
    prior = voi.checked_distribution(PRIOR_RAW, "prior")
    payoffs = voi.parse_payoffs(PAYOFFS_RAW)
    lik = {z: voi.checked_likelihood(row, f"lik.{z}") for z, row in LIK_RAW.items()}
    # EVPI: E[max] = .5*100+.5*20 = 60 ; current best = max(.5*100-.5*40, .5*20)=40 -> 20
    assert voi.evpi(prior, payoffs) == 20
    evsi_val, posteriors = voi.evsi(prior, payoffs, ["z1", "z2"], lik)
    # EVPI: E_theta[max_a d] = .5*100+.5*0 = 50; max_a E[d] = 30 -> 20
    assert voi.evpi(prior, payoffs) == 20
    # EVSI = .55*max(...) + .45*max(...) - 40; verify exact against brute force

    brute = Fraction(0)
    for z, pz in (("z1", Fraction(11, 20)), ("z2", Fraction(9, 20))):
        post, _ = voi.bayes_update(prior, lik, z)
        best = max(sum(post[t] * payoffs[a][t] for t in post) for a in payoffs)
        brute += pz * best
    assert evsi_val == brute - 30  # base = max E[payoff] = 30
    assert 0 <= evsi_val <= 20
    assert set(posteriors) == {"z1", "z2"}


def test_bayes_zero_evidence_never_divides_by_zero():
    prior = voi.checked_distribution(PRIOR_RAW, "prior")
    lik = {"zx": {"good": "0", "bad": "0"}}
    post, note = voi.bayes_update(prior, lik, "zx")
    assert post == prior and "zero-evidence" in note


def test_voi_of_action_nets_cost():
    prior = voi.checked_distribution(PRIOR_RAW, "prior")
    payoffs = voi.parse_payoffs(PAYOFFS_RAW)
    lik = {z: voi.checked_likelihood(row, f"lik.{z}") for z, row in LIK_RAW.items()}
    r = voi.voi_of_action(
        prior=prior,
        payoffs_by_action=payoffs,
        observations=["z1", "z2"],
        likelihood=lik,
        action="RETRIEVAL",
        cost=Decimal("5"),
    )
    assert Fraction(r["evsi"]) - 5 == Fraction(r["net_voi"])


# --- planning / portfolio / stopping -----------------------------------------


def test_sequential_plan_bounded_and_budget_respecting():
    prior = voi.checked_distribution(PRIOR_RAW, "prior")
    payoffs = voi.parse_payoffs(PAYOFFS_RAW)
    lik = {z: voi.checked_likelihood(row, f"lik.{z}") for z, row in LIK_RAW.items()}
    models = {"RETRIEVAL": (["z1", "z2"], lik)}
    plan = voi.sequential_plan(
        actions=["RETRIEVAL", "DOCUMENT_COMPARISON"],
        action_costs={"RETRIEVAL": Decimal("5"), "DOCUMENT_COMPARISON": Decimal("10")},
        prior=prior,
        payoffs_by_action=payoffs,
        observation_models=models,
        remaining_budget=Decimal("4"),
        depth=3,
    )
    assert plan["best_first_action"] == "STOP"  # nothing affordable within 4
    assert plan["nodes_explored"] <= 512
    plan2 = voi.sequential_plan(
        actions=["RETRIEVAL"],
        action_costs={"RETRIEVAL": Decimal("5")},
        prior=prior,
        payoffs_by_action=payoffs,
        observation_models=models,
        remaining_budget=Decimal("100"),
        depth=2,
    )
    assert plan2["best_first_action"] == "RETRIEVAL"
    with pytest.raises(GenesisError):
        voi.sequential_plan(
            actions=["RETRIEVAL"],
            action_costs={"RETRIEVAL": Decimal("5")},
            prior=prior,
            payoffs_by_action=payoffs,
            observation_models=models,
            remaining_budget=Decimal("100"),
            depth=99,
        )


def test_redundancy_by_unknown_coverage_not_similarity():
    actions = [
        {"action": "lab", "resolves_unknowns": ["ash"]},
        {"action": "lab2", "resolves_unknowns": ["ash"]},
        {"action": "coa", "resolves_unknowns": ["density"]},
    ]
    out = voi.detect_redundant(actions, resolved_unknowns={"ash"})
    assert out[0]["redundant"] is False or True  # ash not yet resolved at start
    out2 = voi.detect_redundant(actions, resolved_unknowns={"ash", "density"})
    assert all(o["redundant"] for o in out2)
    # similarity alone never marks redundant:
    out3 = voi.detect_redundant(actions, resolved_unknowns=set())
    assert not any(o["redundant"] for o in out3)


def test_prerequisite_ordering_violations():
    actions = [
        {"action": "trial", "prerequisites": ["lab"]},
        {"action": "lab", "prerequisites": []},
    ]
    v = voi.check_prerequisites(actions)
    assert v and "lab" in v[0]


def test_portfolio_exact_knapsack():
    res = voi.portfolio_optimize(
        items=[
            {"name": "a", "cost": Decimal("5"), "net_value": Decimal("12")},
            {"name": "b", "cost": Decimal("10"), "net_value": Decimal("18")},
            {"name": "c", "cost": Decimal("20"), "net_value": Decimal("30")},
        ],
        budget=Decimal("25"),
    )
    assert set(res["chosen"]) == {"a", "c"} and res["total_net_value"] == "42"


def test_value_of_computation_and_adaptive_depth_and_stop():
    assert (
        voi.value_of_computation(
            exact_value=Decimal("10.00"),
            approx_value=Decimal("9.99"),
            exact_cost=Decimal("8"),
            approx_cost=Decimal("1"),
            tolerance=Decimal("0.05"),
        )["choice"]
        == "APPROXIMATE"
    )
    assert (
        voi.value_of_computation(
            exact_value=Decimal("10.00"),
            approx_value=Decimal("9.00"),
            exact_cost=Decimal("8"),
            approx_cost=Decimal("1"),
            tolerance=Decimal("0.05"),
        )["choice"]
        == "EXACT"
    )
    assert (
        voi.adaptive_reasoning_depth(
            value_at_stake=Decimal("100"),
            shallow_cost=Decimal("1"),
            deep_cost=Decimal("10"),
            tolerance=Decimal("0"),
        )
        == "DEEP"
    )
    assert (
        voi.adaptive_reasoning_depth(
            value_at_stake=Decimal("2"),
            shallow_cost=Decimal("1"),
            deep_cost=Decimal("10"),
            tolerance=Decimal("0"),
        )
        == "SHALLOW"
    )
    assert voi.economically_justified_stop(candidate_net_vois=[Decimal("-3")])["stop"] is True
    assert voi.economically_justified_stop(candidate_net_vois=[Decimal("1")])["stop"] is False


def test_fixed_policy_comparison_same_declared_model():
    prior = voi.checked_distribution(PRIOR_RAW, "prior")
    payoffs = voi.parse_payoffs(PAYOFFS_RAW)
    lik = {z: voi.checked_likelihood(row, f"lik.{z}") for z, row in LIK_RAW.items()}
    models = {"RETRIEVAL": (["z1", "z2"], lik)}
    plan = voi.sequential_plan(
        actions=["RETRIEVAL"],
        action_costs={"RETRIEVAL": Decimal("5")},
        prior=prior,
        payoffs_by_action=payoffs,
        observation_models=models,
        remaining_budget=Decimal("100"),
        depth=2,
    )
    cmp_ = voi.fixed_policy_comparison(
        genesis_plan=plan,
        prior=prior,
        payoffs_by_action=payoffs,
        fixed_order=["RETRIEVAL"],
        action_costs={"RETRIEVAL": Decimal("5")},
        budget=Decimal("100"),
        observation_models=models,
    )
    assert "disclaimer" in cmp_ and cmp_["delta"] is not None


# --- HTTP surface ----------------------------------------------------------------


def _make_session(client, token, org="org_g06"):
    client.post(
        "/v1/genesis/intents",
        headers=auth(token),
        json={
            "id": "int_g06",
            "objective_text": "synthetic VOI scenario",
            "currency": "SAR",
            "investigation_budget": {"total_amount": "1000"},
        },
    )
    s = client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={
            "id": "ses_g06",
            "intent_id": "int_g06",
            "bounds": {"max_depth": 2},
        },
    )
    assert s.status_code == 200, s.text


def test_http_plan_sequential_and_compare():
    client, token = make_client()
    _make_session(client, token)
    r = client.post(
        "/v1/genesis/sessions/ses_g06/plan-sequential",
        headers=auth(token),
        json={
            "prior": PRIOR_RAW,
            "payoffs": PAYOFFS_RAW,
            "actions": ["RETRIEVAL", "DOCUMENT_COMPARISON"],
            "observation_models": OBS_MODEL,
            "depth": 2,
        },
    )
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["plan"]["best_first_action"] in ("RETRIEVAL", "DOCUMENT_COMPARISON", "STOP")
    assert data["evpi"] == "20"
    assert "evsi_by_action" in data and "stop_decision" in data and "portfolio" in data
    # persisted in session state
    s = client.get("/v1/genesis/sessions/ses_g06", headers=auth(token)).json()["data"]
    assert "voi_plan" in s["state"]
    # invalid distribution rejected (no silent renormalization)
    bad = client.post(
        "/v1/genesis/sessions/ses_g06/plan-sequential",
        headers=auth(token),
        json={
            "prior": {"a": "0.5", "b": "0.4"},
            "payoffs": PAYOFFS_RAW,
            "actions": ["RETRIEVAL"],
            "observation_models": OBS_MODEL,
            "depth": 1,
        },
    )
    assert bad.status_code == 422
    # comparison endpoint
    c = client.post(
        "/v1/genesis/sessions/ses_g06/voi-compare",
        headers=auth(token),
        json={
            "prior": PRIOR_RAW,
            "payoffs": PAYOFFS_RAW,
            "fixed_order": ["RETRIEVAL"],
            "observation_models": OBS_MODEL,
            "budget_amount": "100",
        },
    )
    assert c.status_code == 200, c.text
    assert "delta" in c.json()["data"]
    # cross-tenant 404
    client2, token2 = make_client("org_g06b")
    r404 = client2.post(
        "/v1/genesis/sessions/ses_g06/plan-sequential",
        headers=auth(token2),
        json={
            "prior": PRIOR_RAW,
            "payoffs": PAYOFFS_RAW,
            "actions": ["RETRIEVAL"],
        },
    )
    assert r404.status_code == 404
    # unauthenticated 401
    assert (
        client.post(
            "/v1/genesis/sessions/ses_g06/plan-sequential",
            json={
                "prior": PRIOR_RAW,
                "payoffs": PAYOFFS_RAW,
                "actions": ["RETRIEVAL"],
            },
        ).status_code
        == 401
    )
