"""MD-023 Phase 4. Real engine results, form round trips and two roles."""

import json
import re
from datetime import UTC, datetime, timedelta
from html import unescape
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from sqlalchemy import select
from test_nazmak import FORM, ORG, grant
from test_nazmak import customer as customer

from crr import network_api as api
from crr import recipient_api
from crr.decision_case import road_case
from crr.models import OutboxEvent
from crr.network_planning import solve
from crr.plan_review import Projection
from crr.resource_workspace import library

NET = "/workspace/network"
PILOT = "/workspace/pilot"
DAY = datetime(2026, 12, 26, 11, tzinfo=UTC)
pytestmark = pytest.mark.parametrize("customer", [True], indirect=True)


def fields(page, action):
    for group in re.findall(r"<form\b[^>]*>(.*?)</form>", page.text, re.S):
        if f'value="{action}"' in group:
            return {
                name: unescape(val)
                for name, val in re.findall(
                    r'<input [^>]*name="([^"]+)"[^>]*value="([^"]*)"', group
                )
            } | {"action": action}
    raise AssertionError(action)


@pytest.fixture
def operator(customer, monkeypatch):
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY)
    grant(customer)
    assert customer.post("/auth/verify", data=FORM).status_code == 303
    return customer


def save(c, page):
    response = c.post(NET, data=fields(page, "save_version"))
    assert response.status_code == 303
    location = response.headers["location"]
    return location, parse_qs(urlsplit(location).query)["ref"][0]


def test_actual_allocations_and_binding_limits(operator):
    c = operator
    page = c.get(NET)
    assert page.status_code == 200 and "Where the material goes" in page.text
    assert "Route map" in page.text and "Change under stress" in page.text
    assert "خريطة المسارات" in c.get(NET + "?ar=1").text
    net = api.example()
    report = solve(net, library(None, None, True)[0], DAY.date())
    expectation = Projection(net, report)
    assert expectation.best["downside_sar"] in page.text.replace(",", "")
    assert "A selected route already uses this batch" in page.text
    assert "<meter" in page.text and 'scope="row"' in page.text
    form = fields(page, "compare_version")
    changed = form | {"capacity_t_0": "10", "capacity_t_1": "0"}
    partial = c.post(NET, data=form | {"capacity_t_0": "10"})
    assert "Crushed concrete needs 12 t" in partial.text
    assert "P1 can take 10 t" in partial.text
    trial = c.post(NET, data=changed)
    assert trial.status_code == 200
    assert "Keep the current arrangement" in trial.text
    assert "Increase plant capacity" in trial.text and "What changed" in trial.text
    failed = c.post(NET, data=changed | {"demand_t_0": "invalid"})
    assert failed.status_code == 422
    repaired = fields(failed, "compare_version")
    assert repaired["capacity_t_0"] == "10" and repaired["demand_t_0"] == "invalid"
    assert c.post(NET, data=repaired | {"demand_t_0": "24"}).status_code == 200
    assert c.post(NET, data=changed, headers={"Origin": "https://other.invalid"}).status_code == 403
    assert "التغييرات" in c.get(NET + "?ar=1").text


def test_frozen_versions_and_replay(operator, monkeypatch):
    c = operator
    doc = road_case().network().model_dump_json()
    original = c.post(NET, data={"action": "load", "document": doc})
    assert "Downside output <bdi>10.20 t" in original.text
    assert "Base output · 10.8 t" in original.text
    location, key = save(c, original)
    prior = c.get(location)
    assert "Saved inputs and history" in prior.text
    form = fields(prior, "compare_version")
    assert form["ref"] == key and "origin" not in form
    response = c.post(NET, data=form | {"dispatch_sar_0": "1000", "origin": "bogus"})
    assert response.status_code == 200
    assert "2,254.00" in response.text and "1,254.00" in response.text
    assert "What changed" in response.text and "Dispatch per trip" in response.text
    revised, other = save(c, response)
    assert other != key and save(c, response)[1] == other
    assert "Open previous version" in c.get(revised).text
    assert "What changed" in c.get(revised).text
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY + timedelta(days=1))
    assert "Open previous version" in c.get(revised).text
    assert "What changed" in c.get(revised).text
    packet = c.post(NET, data=fields(prior, "download_saved")).json()
    assert packet["plan"] == json.loads(doc)
    assert packet["report"]["best"]["downside_sar"] == "2254.00"
    packet["report"]["best"]["downside_sar"] = "9999999"
    again = c.post(NET, data={"action": "load", "document": json.dumps(packet)})
    exported = c.post(NET, data=fields(again, "export_version")).json()
    assert exported["report"]["best"]["downside_sar"] == "2254.00"
    assert not exported["report"]["execution_allowed"]
    with c.app.state.session_factory() as db:
        for org, actor in [(ORG, "reviewer"), ("elsewhere", "operator")]:
            assert api.owned(db, SimpleNamespace(organization_id=org, actor_id=actor), key) is None
        assert (
            len(
                db.scalars(select(OutboxEvent).where(OutboxEvent.aggregate_type == api.WATCH)).all()
            )
            == 2
        )
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY + timedelta(days=450))
    assert "profile is unavailable" in c.get(location).text
    assert "needs review" in c.get("/workspace").text
    assert c.post(NET, data=fields(prior, "download_saved")).json()["plan"] == json.loads(doc)
    c.post(NET, data={"action": "stop", "ref": key})
    assert c.get(location).status_code == 404
    assert c.post(NET, data=fields(prior, "download_saved")).status_code == 404
    assert "Open previous version" not in c.get(revised).text


def test_two_role_trial_variance(operator):
    c = operator
    page = c.post(NET, data={"action": "load", "document": road_case().network().model_dump_json()})
    location, key = save(c, page)
    assert key in c.get("/workspace").text
    report = dict(
        action="record",
        ref=key,
        disposition="switch",
        supplier_before="2400",
        supplier_after="3300",
        buyer_before="6936",
        buyer_after="6000",
        fee="50",
        review_cost="100",
        evidence="Test-49",
        share_with_reviewer="synthetic-summary",
    )
    assert c.post(PILOT, data=report).status_code == 303
    ledger = c.get(PILOT)
    assert "Net vs forecast after costs" in ledger.text and "-568.00" in ledger.text
    assert "Waiting for review" in ledger.text
    assert "Awaiting independent review" in ledger.text
    assert "1836 − 100 − 50 = 1686 SAR" in ledger.text and "-418.00" in ledger.text
    assert 'value="accept"' not in ledger.text
    decision = dict(action="accept", ref=key, reason="Checked")
    assert c.post(PILOT, data=decision).status_code == 403
    c.post("/logout")
    subject = str(uuid4())
    c.app.state.profile["id"] = subject
    grant(c, "reviewer", "reviewer", subject)
    assert c.post("/auth/verify", data=FORM).status_code == 303
    assert c.get(location).status_code == 404
    assert "save_version" not in c.get(NET).text
    assert c.post(NET, data=fields(page, "save_version")).status_code == 403
    review = c.get(PILOT + "?ar=1")
    assert 'value="accept"' in review.text and "تتبع الفرق" in review.text
    assert "download_saved" not in review.text
    assert c.post(PILOT, data=decision | {"reason": ""}).status_code == 422
    assert c.post(PILOT, data=decision).status_code == 303
    assert c.post(PILOT, data=decision).status_code == 303
    assert c.post(PILOT, data=decision | {"action": "reject"}).status_code == 409
    assert "Checked" in c.get(PILOT).text and "1,686.00" in c.get(PILOT).text


def test_quote_replacement_and_invalid_export(operator):
    c = operator
    location, ref = save(c, c.get(NET))
    bad = c.post(NET, data={"action": "compare_quotes", "ref": ref, "quotes": "broken<one>"})
    assert bad.status_code == 422 and "broken&lt;one&gt;" in bad.text
    assert c.post(NET, data={"action": "load", "document": "[not json"}).status_code == 422
    from crr.network_operations import HEADER

    rows = [",".join(HEADER)]
    for bid in api.example().bids:
        item = bid.model_dump(mode="json") | {"revision": "new-" + bid.name}
        rows.append(",".join(item[k] for k in HEADER))
    updated = c.post(NET, data={"action": "compare_quotes", "ref": ref, "quotes": "\n".join(rows)})
    assert updated.status_code == 200
    assert "new-B" in updated.text and "What changed" in updated.text
    revised, _ = save(c, updated)
    assert "new-B" in c.get(revised).text and "new-B" not in c.get(location).text


def test_preview_tier_never_grants_watch_authority(operator):
    c = operator
    form = fields(c.get(NET), "save_version")
    c.app.state.network_plans[ORG] = "preview"
    html = c.get(NET).text
    assert "save_version" not in html and "export_version" in html
    assert c.post(NET, data=form).status_code == 403
    assert c.get(PILOT).status_code == 403


def test_link_from_draft_keeps_corrections_private(operator):
    c = operator
    url = c.post("/workspace/paths/draft", data={"example": "1"}).headers["location"]
    html = c.get(url).text
    href = unescape(re.search('href="([^"]+)">Compare original profile terms', html)[1])
    assert "draft" not in href and "reading" not in href
    assert c.get(href).status_code == 200
