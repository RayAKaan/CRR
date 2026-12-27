"""Cross-check the bounded optimizer with an independent subset enumeration."""

from datetime import date
from decimal import Decimal as D
from itertools import combinations
from random import Random

import pytest

from crr.network_api import example
from crr.network_planning import Network, select, solve
from crr.resource_workspace import library


def run(body):
    records, now, _ = library(None, None, True)
    return solve(Network.model_validate(body), records, now.date())


def sample():
    return example().model_dump(mode="json")


def test_combination_beats_largest_first():
    r = run(sample())
    assert r["best"] == dict(selected=["B", "C"], downside_sar="4508.00", equal_optima=1)
    assert r["greedy"]["selected"] == ["A", "D"]
    assert r["improvement_sar"] == "346.00"
    assert sum(map(D, r["supplier_sar"].values())) + sum(map(D, r["buyer_sar"].values())) == 4508
    assert r["capacity_trials"][0]["ceiling_sar"] == "1154.00"
    assert r["retained"] == ["demo-material-paper"]
    assert not r["execution_allowed"] and r["authorization"] == "NONE"
    body = sample()
    body["plants"][1]["capacity_t"] = "24"
    assert run(body)["best"]["downside_sar"] == "5662.00"


def test_ties_and_no_subsidy():
    body = sample()
    b = body["bids"][1]
    body["bids"] = [b, b | {"name": "E", "quote_reference": "Q-E"}]
    assert run(body)["best"]["equal_optima"] == 2
    for bid in body["bids"]:
        bid["price_sar_input_t"] = "1"
    assert not run(body)["best"]["selected"]


def test_no_double_count_of_output_or_expired_quote():
    body = sample()
    body["needs"][0]["demand_t"] = "10.799"
    assert run(body)["best"]["selected"] == ["D"]
    records, _, _ = library(None, None, True)
    assert not solve(example(), records, date(2027, 1, 2))["best"]["selected"]


def test_fail_closed():
    body = sample()
    body["bids"][0]["shared"] = False
    with pytest.raises(ValueError):
        run(body)
    body = sample()
    body["plants"][0]["capacity_t"] = "-1"
    with pytest.raises(ValueError):
        run(body)
    body = sample()
    body["bids"][1]["quote_reference"] = body["bids"][0]["quote_reference"]
    with pytest.raises(ValueError):
        run(body)
    with pytest.raises(LookupError):
        solve(example(), [], date(2026, 12, 26))


def test_random_networks_against_exhaustive_oracle():
    rng = Random(88)
    for _ in range(100):
        cap = {p: rng.randint(1, 8) for p in "PQ"}
        need = {n: rng.randint(1, 8) for n in "XY"}
        bids = [
            dict(
                plant=rng.choice("PQ"),
                need=rng.choice("XY"),
                name=str(i),
                gain=D(rng.randint(1, 8)),
                input=rng.randint(1, 4),
                output=rng.randint(1, 4),
                lots=rng.sample("abcdef", rng.randint(1, 2)),
            )
            for i in range(8)
        ]
        scores = []
        for size in range(9):
            for option in combinations(bids, size):
                batches = [k for x in option for k in x["lots"]]
                if len(set(batches)) != len(batches):
                    continue
                if any(sum(x["input"] for x in option if x["plant"] == p) > cap[p] for p in cap):
                    continue
                if any(sum(x["output"] for x in option if x["need"] == n) > need[n] for n in need):
                    continue
                scores.append(sum(x["gain"] for x in option))
        result = select(bids, cap, need)
        assert D(result["downside_sar"]) == max(scores)
        assert result["equal_optima"] == scores.count(max(scores))
        assert result == select(bids[::-1], cap, need)
