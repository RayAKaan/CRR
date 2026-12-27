"""The public sample is isolated from operational records and workspace rights."""

import json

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
                assert result.text.count('class="chapter"') == 4
                assert '<dialog id="lab"' in result.text
                assert ("Watch the story" if direction == "ltr" else "شاهد القصة") in result.text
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
