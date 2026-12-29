"""Round-trip real browser form values through the integrated decision journey."""

import json
from datetime import UTC, datetime
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from crr import recipient_api
from scripts.recipient_demo import open_demo


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(recipient_api, "_now", lambda: datetime(2026, 12, 26, tzinfo=UTC))
    engine, app, keys = open_demo(tmp_path / "journey.db", False)
    try:
        with TestClient(app) as c:
            c.post("/workspace/login", data={"api_key": keys["operator"]})
            yield c
    finally:
        engine.dispose()


class Controls(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.fields = {}
        self.urls = []
        self.feed(page.text)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a":
            self.urls.append(data.get("href", ""))
        if tag == "input" and "name" in data:
            self.fields[data["name"]] = data.get("value", "")


def follow(c, page, pattern):
    return c.get(next(link for link in Controls(page).urls if pattern in link))


def quote(c, need=False):
    start = c.get("/workspace/market" if need else "/workspace/paths")
    assert start.status_code == 200 and start.headers["cache-control"] == "no-store"
    matches = follow(c, start, "ref=demo-")
    assert matches.status_code == 200
    page = follow(c, matches, "planner?guided=1")
    assert page.status_code == 200
    return Controls(page).fields


PLANNER = "/workspace/planner"
NETWORK = "/workspace/network"


@pytest.mark.parametrize("need", [False, True])
def test_guided_flow(client, need):
    if need:
        client.get("/workspace?ar=1")
    fields = quote(client, need)
    response = client.post(PLANNER, data=fields)
    assert response.status_code == 200
    assert ("السيناريو المتحفظ" if need else "Downside") in response.text
    report = client.post(PLANNER, data=fields | {"download": "yes"}).json()
    row = report["options"][0]
    assert row["status"] == "ROBUST"
    doc = Controls(response).fields["document"]
    bid = json.loads(doc)["bids"][0]
    assert bid["lots"] == [fields["s0_material_id"]]
    assert bid["application_id"] == fields["r0_application_id"]
    data = {"action": "load", "document": doc}
    assert client.post(NETWORK, data=data).status_code == 403
    network = client.post(
        NETWORK + "?ar=" + str(int(need)), data=data, headers={"origin": "http://testserver"}
    )
    assert network.status_code == 200
    assert row["adverse"]["joint_delta_sar"] in network.text


def test_guided_failures(client):
    fields = quote(client)
    assert client.post(PLANNER, data=fields | {"demo": "0"}).status_code == 404
    invalid = client.post(PLANNER, data=fields | {"r0_distance_km": '"><script>'})
    assert invalid.status_code == 422 and "<script>" not in invalid.text
    assert Controls(invalid).fields["r0_distance_km"] == '"><script>'
    for changes in [
        {"r0_max_input_t": "11"},
        {"r0_price_sar_input_t": "1"},
        {"r0_quote_through": "2026-12-02"},
    ]:
        result = client.post(PLANNER, data=fields | changes)
        assert result.status_code == 200 and "document" not in Controls(result).fields


def test_watch_and_record_variance(client):
    headers = {"origin": "http://testserver"}
    result = client.post(PLANNER, data=quote(client))
    document = Controls(result).fields["document"]
    preview = client.post(NETWORK, data=dict(action="load", document=document), headers=headers)
    fields = Controls(preview).fields
    watch = client.post(NETWORK, data=fields | dict(action="watch"), headers=headers)
    assert watch.status_code == 200
    pilot = follow(client, watch, "/pilot?ar=0&ref=")
    assert "Original downside estimate" in pilot.text
    entry = dict(
        ref=Controls(pilot).fields["ref"],
        action="record",
        disposition="switch",
        supplier_before="100",
        supplier_after="80",
        buyer_before="500",
        buyer_after="450",
        review_cost="10",
        fee="25",
        evidence="Synthetic ticket 4",
        share_with_reviewer="synthetic-summary",
    )
    invalid = client.post(pilot.url, data=entry | {"fee": "bad"}, headers=headers)
    assert invalid.status_code == 422 and Controls(invalid).fields["buyer_after"] == "450"
    record = client.post(pilot.url, data=entry, headers=headers)
    assert "Change vs forecast before fees and review" in record.text
    assert "-20 SAR" in record.text and "50 SAR" in record.text
    assert "Awaiting review" in record.text


def test_single_quote_review(client):
    path = "/workspace/recipients"
    client.get("/workspace?ar=1")
    start = client.get(path + "?single_quote=1&example=1")
    fields = Controls(start).fields
    assert "شروط العرض" in start.text and "recipients_csv" not in fields
    fields["offer_bound"] = "max"
    response = client.post(path, data=fields)
    assert response.status_code == 200
    assert "Mill A" in response.text and "لا يوجد عرض" in response.text
    assert "INDEPENDENT_REVIEW_REQUIRED".replace("_", " ").lower() in response.text


def test_language_and_permissions(client):
    client.get("/workspace?ar=1")
    assert 'dir="rtl"' in client.get(NETWORK).text
    assert 'dir="rtl"' in client.get("/workspace/recipients/find").text
    client.app.state.network_plans = {"comparison-demo": "disabled"}
    result = client.post(PLANNER, data=quote(client))
    assert "document" not in Controls(result).fields
    assert client.get(NETWORK).status_code == 403


def test_illustrations_stay_separate_and_localized(client):
    client.get("/workspace?ar=1")
    sample = client.get("/workspace/market")
    assert "تجربة أساس الطريق" not in sample.text
    examples = follow(client, sample, "demo=1&need=1")
    assert "تجربة أساس الطريق" in examples.text
    match = follow(client, sample, "ref=demo-")
    assert "تجهيز الركام" in match.text and "Prepare aggregate" not in match.text
    assert "frame-ancestors 'none'" in match.headers["content-security-policy"]
    trial = client.post(
        "/workspace/paths/trial", data={"ref": "demo-material-agriculture", "value": "11"}
    )
    assert trial.status_code == 200
    assert "Test economics" not in trial.text
    assert 'name="recipients_csv"' in client.get("/workspace/recipients?bulk=1").text


def test_recipient_results_preserve_language(client, monkeypatch):
    # Recorded demand is seeded relative to the demo clock, unlike the fixed planning example.
    monkeypatch.setattr(recipient_api, "_now", lambda: datetime.now(UTC))
    client.get("/workspace?ar=1")
    path = "/workspace/recipients/find"
    form = client.get(path + "?example=0")
    results = client.post(path, data=Controls(form).fields)
    assert results.status_code == 200 and "الطلب المسجل" in results.text
    assert "Desert Carbon" in results.text
    assert "شروط العرض" in results.text and 'dir="rtl"' in results.text


@pytest.mark.parametrize("need", [False, True])
def test_story_terms_round_trip_to_network_and_download(client, need):
    from crr.decision_case import road_case
    from crr.showcase import story_facts

    facts = json.loads(story_facts())
    fields = quote(client, need)
    assert fields["r0_dispatch_sar"] == "0"
    assert fields["r0_application_id"] == "demo-application-mining"
    headers = {"origin": "http://testserver"}
    for extra, buyer, joint in [(False, "1354.00", "2254.00"), (True, "354.00", "1254.00")]:
        if extra:
            fields["compare_fee"] = "extra"
        result = client.post(PLANNER, data=fields)
        name = "extra dispatch fee" if extra else "no extra dispatch fee"
        assert "Road aggregate · " + name in result.text
        savings = facts["feeBuyer" if extra else "buyer"]
        assert f"≈ {savings}%" in result.text
        fields = Controls(result).fields
        packet = client.post(PLANNER, data=fields | {"download": "yes"})
        assert "crr-review.json" in packet.headers["content-disposition"]
        downside = packet.json()["options"][0]["adverse"]
        assert (downside["buyer_delta_sar"], downside["joint_delta_sar"]) == (buyer, joint)
        snapshot = fields["document"]
        assert json.loads(snapshot) == road_case(extra_fee=extra).network().model_dump(mode="json")
        page = client.post(NETWORK, data={"action": "load", "document": snapshot}, headers=headers)
        assert "Road aggregate · " + name in page.text
        export = client.post(
            NETWORK, data=Controls(page).fields | {"action": "export"}, headers=headers
        )
        assert "network.json" in export.headers["content-disposition"]
        assert export.json()["plan"] == json.loads(snapshot)
        assert export.json()["report"]["best"]["downside_sar"] == joint
    edited = client.post(PLANNER, data=fields | {"r0_distance_km": "81", "compare_fee": "none"})
    assert "edited terms" in edited.text
    assert Controls(edited).fields["r0_distance_km"] == "81"
    assert Controls(edited).fields["r0_dispatch_sar"] == "0"
    page = client.post(
        NETWORK,
        data={"action": "load", "document": Controls(edited).fields["document"]},
        headers=headers,
    )
    assert "Road aggregate · " not in page.text
