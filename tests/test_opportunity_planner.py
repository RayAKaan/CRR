"""Exact, independent synthetic economics and investigation benchmarks."""

from decimal import Decimal as D
from fractions import Fraction as F
from itertools import product

import pytest
from pydantic import ValidationError

from crr import opportunity_planner as op
from crr.planner_workspace import defaults, parse, sample
from crr.resource_workspace import library

# 4 * 4 * 4 * 4 * 4 * 2 = 2048 named economic cases. The oracle uses rational
# expressions directly, never calls participant_economics or a route helper.
GRID = list(
    product(
        ("0.001", "1", "12.375", "100.125"),
        ("0.05", "0.5", "0.875", "1"),
        ("0", "120", "500", "1000.05"),
        ("-20", "0", "50.25", "300"),
        ("0", "25", "200", "900.01"),
        ("0", "4000.99"),
    )
)


@pytest.fixture(scope="module")
def example():
    return sample()


@pytest.mark.parametrize("t,y,v,current,price,fixed", GRID)
def test_independent_cash_and_mass(example, t, y, v, current, price, fixed):
    lot = example.supplies[0].model_copy(update={"current_net_sar_t": current})
    route = example.routes[0].model_copy(
        update=dict(
            yield_rate=y,
            avoided_sar_output_t=v,
            adverse_yield="0",
            adverse_avoided_sar_output_t="0",
            price_sar_input_t=price,
            investment_sar=fixed,
        )
    )
    a = op.economics(route, [(lot, D(t))])
    q = F(t)
    out = q * F(y)
    # Default per-input costs: supplier handling 25, processing 75, freight 80*0.2.
    joint = out * F(v) - q * (F(current) + 116) - (q - out) * 50 - 1500 - F(fixed)
    supplier = q * (F(price) - F(current) - 25)
    assert F(a["joint_delta_sar"]) == joint
    assert F(a["supplier_delta_sar"][lot.material_id]) == supplier
    assert F(a["buyer_delta_sar"]) == joint - supplier
    assert F(a["output_t"]) == out
    assert F(a["residual_t"]) + out == q
    b = a["break_even"]
    assert (F(b["max_distance_km"]) - 80) * q / 5 == joint
    assert (F(y) - F(b["min_yield"])) * q * (F(v) + 50) == joint
    assert F(b["max_investment_sar"]) - F(fixed) == joint
    if a["negotiation_sar_input_t"] is not None:
        proposal = F(a["negotiation_sar_input_t"])
        assert proposal > F(current) + 25
        assert q * (proposal - F(current) - 25) < joint
    if b["min_total_input_t"] is not None:
        assert F(b["min_total_input_t"]) * (joint + 1500 + F(fixed)) == q * (1500 + F(fixed))


def run(body):
    records, now, _ = library(None, None, True)
    return op.plan(body, records, now.date())


def test_pooled_and_robust_and_optional():
    assert parse(defaults()) == sample()
    result = run(sample())
    assert [r["status"] for r in result["options"]] == [
        "KEEP_CURRENT",
        "BLOCKED",
        "SENSITIVE",
        "ROBUST",
    ]
    assert result["review_first"] == ["R4"]
    assert result["options"][1]["blockers"] == ["BELOW_MINIMUM"]
    pooled = result["options"][2]
    assert D(pooled["base"]["joint_delta_sar"]) == 5996
    assert D(pooled["adverse"]["joint_delta_sar"]) == -3484
    assert len(pooled["reviews"]) == 2
    assert D(pooled["base"]["fixed_sar"]) == 2500
    assert all(r["qualification_request"]["evidence_ids"] == [] for r in pooled["reviews"])
    assert not result["execution_allowed"] and result["mandatory_review"]
    assert result["authorization"] == "NONE"
    probe = result["investigation"]
    assert probe["first"] == ["Desktop check"]
    assert probe["tests"][0]["follow_up"] == {"pass": ["R3"], "fail": ["R4"]}
    assert F(probe["tests"][0]["net_voi"]) == F("1104.6")
    assert F(probe["tests"][1]["net_voi"]) == F("624.65")


@pytest.mark.parametrize("probability", ["0", "0.1", "0.5", "0.95", "1"])
@pytest.mark.parametrize(
    "hit,false_alarm",
    [("0", "0"), ("0.5", "0.5"), ("0.8", "0.2"), ("1", "0"), ("0", "1"), ("1", "1")],
)
def test_information_vs_no_test_and_fixed_test(probability, hit, false_alarm):
    plan = sample()
    info = plan.information
    info.base_probability = probability
    info.probes[0].pass_given_base = hit
    info.probes[0].pass_given_adverse = false_alarm
    report = run(plan)["investigation"]
    p = F(probability)

    def best(a, b):
        return max(0, 5996 * a - 3484 * b, 1800 * a + 1254 * b)

    baseline = best(p, 1 - p)
    alternatives = {
        "Desktop check": (F(hit), F(false_alarm), 100),
        "Pilot test": (F("0.95"), F("0.05"), 1250),
    }
    net = {}
    for name, (h, f, cost) in alternatives.items():
        gain = best(p * h, (1 - p) * f) + best(p * (1 - h), (1 - p) * (1 - f)) - baseline
        assert 0 <= gain <= F(report["evpi_sar"])
        net[name] = gain - cost
    assert {r["action"]: F(r["net_voi"]) for r in report["tests"]} == net
    # Compare with researching nothing and always running the more accurate test.
    selected = net[report["first"][0]] if report["first"] else 0
    assert selected == max(0, *net.values())


def test_budget_abstention_expiry_and_ties():
    body = sample()
    body.information.budget_sar = "0"
    assert run(body)["investigation"]["status"] == "STOP_OPTIONAL"
    body.information = None
    assert run(body)["investigation"]["status"] == "BOUNDS_ONLY"
    body.routes = [body.routes[-1], body.routes[-1].model_copy(update={"name": "Equal"})]
    assert run(body)["review_first"] == ["R1", "R2"]
    for route in body.routes:
        route.quote_through = route.observed
    data = run(body)
    assert data["decision"] == "ABSTAIN"
    assert all("base" not in a for a in data["options"])


def test_renegotiation_does_not_mint_value():
    body = sample()
    body.routes = body.routes[-1:]
    route = body.routes[0]
    route.price_sar_input_t = "1"
    original = run(body)["options"][0]
    assert original["status"] == "RENEGOTIATE"
    route.price_sar_input_t = original["base"]["negotiation_sar_input_t"]
    adjusted = run(body)["options"][0]
    assert D(adjusted["base"]["joint_delta_sar"]) == D(original["base"]["joint_delta_sar"])
    assert adjusted["status"] in ("SENSITIVE", "ROBUST")
    # No representable mutually improving offer in a sub-halala interval.
    route.avoided_sar_output_t = "500.01"
    route.yield_rate = "1"
    route.processing_sar_input_t = "134"
    assert run(body)["options"][0]["base"]["negotiation_sar_input_t"] is None


def test_capacity_identity_and_missing_evidence():
    body = sample()
    body.routes[1].max_output_t = "21.599"
    assert "CAPACITY" in run(body)["options"][2]["blockers"]
    body.supplies[0].material_id = "demo-material-wood"
    for route in body.routes:
        route.application_id = "demo-application-agriculture"
    outcome = run(body)
    assert outcome["decision"] == "ABSTAIN"
    assert outcome["options"][0]["reviews"][0]["missing"] == ["moisture"]
    body.supplies[0].material_id = "unavailable"
    with pytest.raises(LookupError):
        run(body)


@pytest.mark.parametrize(
    "key,value",
    [
        ("yield_rate", "1.5"),
        ("adverse_yield", "0.99"),
        ("observed", "2027-05-01"),
        ("price_sar_input_t", "NaN"),
        ("dispatch_sar", ""),
        ("processing_sar_input_t", 123),
        ("shared", "yes"),
        ("mandatory_qa_sar", None),
    ],
)
def test_invalid_terms(key, value):
    raw = sample().model_dump(mode="json")
    raw["routes"][0][key] = value
    with pytest.raises(ValidationError):
        op.Plan.model_validate(raw)


def test_proposal_is_separate_from_supplied_terms():
    body = sample()
    body.routes[-1].price_sar_input_t = "1"
    result = run(body)
    blocked = result["options"][1]
    assert blocked["additional_input_t"] == "8"
    row = result["options"][-1]
    assert row["status"] == "RENEGOTIATE"
    assert not result["review_first"]
    offer = row["hypothetical_offer"]
    assert offer["downside_improves_all"]
    assert D(offer["buyer_downside_sar"]) > 0
    assert min(D(x) for x in offer["supplier_delta_sar"].values()) > 0
    assert body.routes[-1].price_sar_input_t == "1"
    assert D(offer["buyer_downside_sar"]) + sum(map(D, offer["supplier_delta_sar"].values())) == D(
        row["adverse"]["joint_delta_sar"]
    )


def test_duplicate_batch_and_missing_volume():
    body = sample()
    items, now, _ = library(None, None, True)
    by_id = {r.record_id: p for r, p in items}
    anchor, partner = [by_id[s.material_id] for s in body.supplies]
    anchor.available_t = None
    out = op.plan(body, items, now.date())
    assert out["decision"] == "ABSTAIN"
    assert all("UNKNOWN_VOLUME" in r["blockers"] for r in out["options"])
    partner.batch = anchor.batch
    with pytest.raises(ValueError, match="batch"):
        op.plan(body, items, now.date())
