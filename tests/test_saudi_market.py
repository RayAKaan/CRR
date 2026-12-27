"""Snapshot integrity, time separation and synthetic commercial review."""

import csv
from decimal import Decimal as D
from pathlib import Path

import pytest

from crr import saudi_market as market
from crr.industrial_economics import participant_economics
from crr.market_workspace import reverse
from scripts.market_benchmark import compare


def test_snapshot():
    directory = market.rows("directory")
    assert len(directory) == len({r[0] for r in directory}) == 1183
    assert sum(r[1] == "food" for r in directory) == 1120
    assert sum(bool(r[2]) for r in directory) == 338
    assert market.directory("تمور", 0) == market.directory("dates", 0)
    assert market.directory("dates", 0)["count"] == 54
    assert len(market.rows("regions")) == 13
    assert sum(r[2] for r in market.rows("regions")) == 554097928
    uses = market.rows("uses")
    ids = {market.activity_id(u) for u in uses}
    assert len(ids) == len(uses) == 36
    assert {str(i) for i in range(10, 34)} <= ids
    assert market.research(activity="E2")["activity"][0] == "E Waste services"
    assert market.research(activity="E")["trade"] == []


def test_economics_reconciles_all_eligible_rows():
    trade = market.rows("trade")
    assert len(trade) == len({r[:2] for r in trade}) == 384
    assert sum(bool(f) for r in trade for f in r[3:5]) == 430
    assert len({r[0] for r in trade}) == 96
    count = 0
    for row in trade:
        r = market.observation(row)
        if not r["eligible"]:
            assert r["hold"] and "net" not in r
            continue
        count += 1
        i, e = (D(r[k]["sar_t"]) for k in ("Imports", "Exports"))
        for price in (e, e + 100):
            buyer = participant_economics(
                perspective="BUYER",
                conforming_output="1",
                price_per_unit=price,
                unit_cost=i * D(".792"),
                fixed_cost="300",
            )
            seller = participant_economics(
                perspective="SUPPLIER", conforming_output="1", price_per_unit=price, unit_cost="0"
            )
            assert buyer.margin + seller.margin - e == D(r["net"])
    assert count == 46


def test_lagged_decisions_and_missing_outcomes():
    result = market.research()
    assert len(result["leaders"]) == 7
    base, gross, net, stress = result["replay"]
    assert base["total"] == "0"
    assert (gross["selected"], gross["missing"], gross["negative"]) == (21, 6, 12)
    assert (net["selected"], net["missing"], net["positive"], net["negative"]) == (5, 3, 1, 1)
    assert D(net["total"]) == D("-1044.07144")
    assert stress["total"] is None
    assert market.research(cost=1000000)["leaders"] == []
    observations = [market.observation(r) for r in market.rows("trade") if r[0] == "470710"]
    assert market.replay(observations[:-1])[2]["decisions"] == [
        {"hs": "470710", "year": 2024, "next_net": None}
    ]
    assert market.replay(observations)[2]["decisions"][0]["next_net"] is not None


@pytest.mark.parametrize("mass", [None, "0", "-1", "999999"])
def test_no_low_or_missing_mass(mass):
    row = ["000001", 2024, "trial", ["3000", mass, "ALL"], ["20", "1000000", "SAU"], ""]
    assert not market.observation(row)["eligible"]
    row[3][1] = "1000000"
    assert market.observation(row)["eligible"]
    row[-1] = "disputed"
    assert not market.observation(row)["eligible"]


def test_reverse():
    all_uses = reverse("")["uses"]
    assert len(all_uses) == 16
    matches = [m for k in all_uses for m in reverse(k)["matches"]]
    assert len(matches) == 20
    assert all(not m["clues"] for m in matches if m["status"] != "INVESTIGATE")
    assert next(
        m for m in matches if m["resource"] == "Date seeds" and m["status"] == "INVESTIGATE"
    )["clues"] == ["dates"]


def test_paired_ledger():
    with Path("docs/examples/market-benchmark.csv").open() as f:
        rows = list(csv.DictReader(f))
    r = compare(rows)
    assert r["manual"]["arm_minus_crr_sar"] == "-60"
    assert r["manual"]["one_sided"] == 1
    assert r["crr"]["abstained"] == 1 and r["crr"]["losses"] == 1
    assert r["competitor"] == r["crr_advisory"] == {"paired": 0, "missing": 2}
    assert compare(rows[:-1])["manual"]["paired"] == 1
    with pytest.raises(ValueError):
        compare(rows + rows)
    for change in ({"input_t": "999"}, {"disposition": "keep"}, {"extra_cost": "-1"}):
        with pytest.raises(ValueError):
            compare([*rows[:-1], rows[-1] | change])
