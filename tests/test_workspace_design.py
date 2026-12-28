"""Phase 3 workspace navigation, preferences and actor-scoped work."""

from datetime import UTC, datetime
from html.parser import HTMLParser
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from crr import recipient_api
from crr.models import Actor, Organization
from crr.workspace_run_model import WorkspaceRun
from scripts.recipient_demo import open_demo


@pytest.fixture
def browser(tmp_path, monkeypatch):
    monkeypatch.setattr(recipient_api, "_now", lambda: datetime(2026, 12, 26, tzinfo=UTC))
    engine, app, keys = open_demo(tmp_path / "desk.db", False)
    try:
        with TestClient(app) as client:
            client.post("/workspace/login", data={"api_key": keys["operator"]})
            yield client, keys
    finally:
        engine.dispose()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            path = dict(attrs).get("href", "")
            if path.startswith("/workspace") and path != "/workspace/logout":
                self.urls.add(path)


def test_home_destinations_and_preferences(browser):
    c, _ = browser
    page = c.get("/workspace")
    assert page.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
    assert page.text.count('class="choice"') == 3
    assert "Try an example" in page.text
    links = Links()
    links.feed(page.text)
    assert {
        "/workspace/paths",
        "/workspace/market",
        "/workspace/network",
        "/workspace/recipients/find",
        "/workspace/sources",
        "/workspace/pilot",
    } <= links.urls
    for url in sorted(links.urls):
        response = c.get(url)
        assert response.status_code == 200, url
        assert 'id="navigation"' in response.text, url
        assert 'href="#main"' in response.text
    assert "<script" not in page.text
    page = c.get("/workspace?ar=1&theme=dark")
    assert 'dir="rtl"' in page.text and 'data-theme="dark"' in page.text
    assert 'href="/workspace/network?ar=1"' in page.text
    assert 'data-theme="dark"' in c.get("/workspace/market").text
    assert 'dir="rtl"' in c.get("/workspace").text
    assert 'data-theme="light"' in c.get("/workspace?theme=light").text
    assert 'data-theme="auto"' in c.get("/workspace?theme=bogus").text
    assert 'dir="ltr"' in c.get("/workspace?ar=0").text


def test_record_visibility_and_escaping(browser):
    c, keys = browser
    with c.app.state.session_factory.begin() as db:
        db.get(Actor, "operator").name = "<img src=invalid>"
        db.get(Organization, "comparison-demo").name = "Mill & Co"
        for actor, subject in [("operator", "<local batch>"), ("reviewer", "reviewer only")]:
            db.add(
                WorkspaceRun(
                    id=uuid4().hex,
                    organization_id="comparison-demo",
                    created_by=actor,
                    mode="resource_first",
                    subject_id=subject,
                    payload={},
                    created_at=datetime.now(UTC),
                )
            )
    page = c.get("/workspace").text
    assert "Mill &amp; Co" in page and "&lt;img src=invalid&gt;" in page
    assert "&lt;local batch&gt;" in page and "reviewer only" not in page
    c.post("/workspace/login", data={"api_key": keys["reviewer"]})
    review = c.get("/workspace").text
    assert "reviewer only" in review and "local batch" not in review
    assert "Review pilot records" in review


def test_watch_summary_and_pilot_language(browser):
    c, keys = browser
    h = {"Authorization": "Bearer " + keys["operator"]}
    plan = c.get("/v1/network/example", headers=h).json()["data"]
    url = "/v1/network/watches"
    ref = c.post(url, headers=h, json=plan).json()["data"]["ref"]
    page = c.get("/workspace").text
    assert "4508.00 SAR" in page and ref in page
    assert "Original plan estimate" in page
    pilot = c.get("/workspace/pilot?ref=" + ref)
    assert 'href="/workspace/pilot?ar=1&amp;ref=' + ref in pilot.text
    assert c.delete(url + "/" + ref, headers=h).status_code == 200
    assert ref not in c.get("/workspace").text


def test_disabled_features_are_absent(browser):
    c, _ = browser
    c.app.state.network_plans = {"comparison-demo": "disabled"}
    page = c.get("/workspace").text
    for path in ("network", "pilot"):
        assert f'href="/workspace/{path}' not in page
    assert "Run an assessment" in page
    assert c.get("/workspace/network").status_code == 403


def test_inventory_pagination_does_not_drop_or_repeat_records(browser):
    c, _ = browser
    for n in range(26):
        r = c.post(
            "/workspace/enter/state",
            follow_redirects=False,
            data={
                "state_id": f"sample_state_{n:02d}",
                "resource_id": f"sample_resource_{n:02d}",
                "state_type": "HDPE_OFFCUT",
                "quantity": "42.000",
                "unit": "t",
            },
        )
        assert r.status_code == 303
    first = c.get("/workspace").text
    assert 'href="?records=2#records"' in first
    second = c.get("/workspace?records=2").text
    assert 'href="?records=1#records"' in second
    for n in range(26):
        key = f"sample_state_{n:02d}"
        assert (key in first) != (key in second)
    assert "sample_state_00" in c.get("/workspace?records=invalid").text
