"""The public sample is isolated from operational records and workspace rights."""

import json
from decimal import Decimal

from fastapi.testclient import TestClient

from crr.api import create_app
from crr.showcase import scenarios
from scripts.recipient_demo import open_demo


def test_exhibit_states():
    states = json.loads(scenarios())
    assert len(states) == 12
    base = states["12/11/0.20"]
    assert base["greedy"]["downside_sar"] == "4162.00"
    assert base["best"]["downside_sar"] == "4508.00"
    assert states["24/11/0.20"]["best"]["downside_sar"] == "5662.00"
    assert states["24/11/1.50"]["best"] == states["12/11/1.50"]["best"]
    for key, state in states.items():
        capacity, fines, _ = key.split("/")
        chosen = set(state["best"]["selected"])
        if capacity == "0":
            assert chosen.isdisjoint("CD")
        if fines == "13":
            assert chosen.isdisjoint("AC")
            assert all(state["options"][i]["status"] == "BLOCKED" for i in "AC")


def test_followed_load_matches_selected_route():
    base = json.loads(scenarios())["12/11/0.20"]
    assert "B" in base["best"]["selected"]
    load = base["concrete"]
    assert (load["input_t"], load["output_t"], load["km"]) == ("12", "10.20", "80")
    assert (load["fines"], load["limit"]) == ("8", "12")
    assert load["supplier_delta_sar"]["demo-material-construction"] == "900"
    assert load["buyer_delta_sar"] == "1354.00"
    assert load["joint_delta_sar"] == base["options"]["B"]["value"]
    costs = (
        "baseline_plus_handling_sar",
        "haul_sar",
        "fixed_sar",
        "processing_sar",
        "residual_cost_sar",
    )
    net = Decimal(load["avoided_purchase_sar"]) - sum(Decimal(load[k]) for k in costs)
    assert net == Decimal(load["joint_delta_sar"]) == Decimal("2254")


def test_revised_plan_and_trial_are_separate():
    base = json.loads(scenarios())["12/11/0.20"]
    story = base["journey"]
    assert base["best"]["selected"] == ["B", "C"]
    assert story["stone_limit"] == "10"
    assert story["alerts"] == ["PLAN_CHANGED", "VALUE_DOWN", "BLOCKED:C"]
    assert story["updated"]["selected"] == ["A", "D"]
    trial = story["trial"]
    assert trial["forecast_sar"] == story["updated"]["downside_sar"] == "4162.00"
    assert trial["gross_sar"] == "4100"
    assert trial["variance_before_program_sar"] == "-62.00"
    assert (
        Decimal(trial["gross_sar"]) - Decimal(story["review"]) - Decimal(story["fee"])
        == Decimal(trial["net_sar"])
        == 4000
    )


def test_demand_search_and_material_catalogue():
    story = json.loads(scenarios())["12/11/0.20"]["journey"]
    assert story["direction"] == "demand"
    assert story["review_required"] is True
    assert story["date_leads"] == 54
    assert story["materials"]["demo-material-agriculture"] == {
        "status": "INVESTIGATE",
        "moisture": "9",
        "limit": "10",
    }
    chips = story["materials"]["demo-material-wood"]
    assert chips["status"] == "MISSING_INPUT" and chips["moisture"] is None
    assert len(story["uses"]) == 16
    assert story["uses"]["Stone screenings"]["Road base trial"] == "CONFLICT"
    assert story["uses"]["HDPE trim"]["Pellet trial"] == "INVESTIGATE"


def test_demo_entry_and_destinations(tmp_path):
    assert TestClient(create_app()).get("/").status_code == 404
    engine, app, keys = open_demo(tmp_path / "sample.db", False)
    try:
        with TestClient(app) as client:
            for query, direction in (("/", "ltr"), ("/?ar=1", "rtl")):
                result = client.get(query)
                assert result.status_code == 200
                assert len(result.content) < 100_000
                assert f'dir="{direction}"' in result.text
                assert "[[" not in result.text and "@DATA@" not in result.text
                assert "@SCENE@" not in result.text and "@STORY@" not in result.text
                assert '<canvas id="model"' in result.text
                assert 'class="chapter"' not in result.text
                assert 'id="motion"' in result.text and 'id="caption"' in result.text
                assert "prefers-reduced-motion" in result.text
                assert '<details id="network" name="proof">' in result.text
                assert '<select id="sample">' in result.text
                assert '<table id="ledger">' in result.text
                assert '<dialog id="lab"' in result.text
                assert (
                    "Their raw material" if direction == "ltr" else "موادّهم الخام"
                ) in result.text
                assert all(key not in result.text for key in keys.values())
            for target, path in [
                ("offer", "/workspace/paths"),
                ("need", "/workspace/market"),
                ("network_ar", "/workspace/network?ar=1"),
                ("https://example.com", "/workspace"),
            ]:
                response = client.post(
                    "/workspace/login",
                    data={"api_key": keys["operator"], "destination": target},
                    follow_redirects=False,
                )
                assert response.status_code == 303
                assert response.headers["location"] == path
                assert client.get(path).status_code == 200
    finally:
        engine.dispose()
