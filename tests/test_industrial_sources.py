"""Source-to-discovery checks with the real scoped app and isolated synthetic data."""

import csv
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from io import StringIO

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from crr import industrial_source_api as commands
from crr import industrial_sources as sources
from crr import recipient_api as api
from crr.api import create_app
from crr.demand_model import Demand
from crr.domain.errors import DomainError
from crr.industrial_source_workspace import encode, examples
from crr.intelligence.service import IntelligenceService
from crr.intelligence_model import InferenceRun
from crr.knowledge_model import KnowledgeEntry
from crr.models import Actor, APIKey, Organization, OutboxEvent
from scripts.recipient_demo import open_demo

NOW = datetime(2026, 12, 26, 10, tzinfo=UTC)
URL = "/v1/industrial-sources"
WEB = "/workspace/sources"
COMPARE = "/v1/recipient-comparisons"
LOT = {
    "family": "metal",
    "subfamily": "copper",
    "grade": "A",
    "physical_form": "offcuts",
    "tonnes": "10",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "_now", lambda: NOW)
    monkeypatch.delenv("CRR_INTELLIGENCE_TASKS_EVALUATED", raising=False)
    engine, app, keys = open_demo(tmp_path / "sources.db", True)
    app.state.test_keys = keys
    with app.state.session_factory.begin() as db:
        db.add(Organization(id="other", name="Other", status="ACTIVE", created_at=NOW))
        db.flush()
        for actor, org in [("other", "other"), ("outsider", "comparison-demo")]:
            db.add(
                Actor(
                    id=actor,
                    organization_id=org,
                    name=actor,
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            db.flush()
            db.add(
                APIKey(
                    id=actor,
                    organization_id=org,
                    actor_id=actor,
                    secret_hash=sha256(actor.encode()).hexdigest(),
                    scopes=["admin:*"],
                    created_at=NOW,
                )
            )
            keys[actor] = actor
    with TestClient(app) as c:
        yield c
    engine.dispose()


def auth(c, key="operator"):
    return {"Authorization": "Bearer " + c.app.state.test_keys[key]}


def upload(c, raw=None, key="operator", confirm=True):
    return c.post(
        URL,
        json={
            "csv_text": raw if raw is not None else examples(),
            "confirm_synthetic_sharing": confirm,
        },
        headers=auth(c, key),
    )


def submit(c, raw=None):
    r = upload(c, raw)
    assert r.status_code == 200, r.text
    assert r.json()["data"]["authorization"] == "NONE"
    return r.json()["data"]["record_ids"]


def review(c, rid, decision="accept", key="reviewer"):
    return c.post(
        f"{URL}/{rid}/review",
        headers=auth(c, key),
        json={"decision": decision, "reason": "Checked synthetic issuer and terms."},
    )


def discover(c, **changes):
    r = c.post(COMPARE + "/discover", headers=auth(c), json={**LOT, **changes})
    assert r.status_code == 200, r.text
    return r.json()["data"]


def inbox(c):
    return c.get(URL, headers=auth(c)).json()["data"]["items"]


def rows():
    return list(csv.DictReader(StringIO(examples())))


def test_ideas_and_requests_are_independent(client):
    use, request = submit(client)
    assert submit(client) == [use, request] and len(inbox(client)) == 2
    assert all(r["status"] == "PENDING" for r in inbox(client))
    assert not discover(client)["results"] and not discover(client)["use_ideas"]["items"]
    assert review(client, use).json()["data"]["demand_id"] is None
    assert not discover(client)["results"]
    idea = discover(client)["use_ideas"]["items"][0]
    assert idea["reference"] == "IN-101" and "recipient" not in idea
    assert not discover(client, grade="B")["use_ideas"]["items"]
    accepted = review(client, request).json()["data"]
    assert accepted == review(client, request).json()["data"]
    assert review(client, request, "reject").status_code == 409
    result = discover(client)["results"]
    assert len(result) == 1 and result[0]["status"] == "REQUEST_QUOTE"
    assert result[0]["demand_id"] == accepted["demand_id"]
    assert result[0]["remaining_t"] == "12"
    assert "INSUFFICIENT_DEMAND" in discover(client, tonnes="12.001")["results"][0]["blockers"]
    with client.app.state.session_factory() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.event_type == "demand.created")
            )
            == 1
        )
        assert db.get(Demand, accepted["demand_id"]).version == 1


def test_withdrawal_invalidates_saved_ranking(client):
    use, request = submit(client)
    assert review(client, use).status_code == 200
    did = review(client, request).json()["data"]["demand_id"]
    end = (NOW + timedelta(days=5)).date().isoformat()
    r = client.post(
        COMPARE + "/from-demand",
        headers=auth(client),
        json={
            "lot": {**LOT, "batch": "Lot-4", "current_net_sar": "6000"},
            "report": {
                "issuer": "Test lab",
                "reference": "Test 123",
                "batch": "Lot-4",
                "property_code": "purity",
                "method": "P1",
                "unit": "percent",
                "value": "99",
                "uncertainty": "0.4",
                "observed": NOW.date().isoformat(),
                "valid_through": end,
            },
            "quotes": [
                {
                    "demand_id": did,
                    "version": 1,
                    "capacity_t": "10",
                    "price_sar_t": "800",
                    "handling_sar_t": "20",
                    "freight_sar": "300",
                    "qa_sar": "100",
                    "quote_through": end,
                }
            ],
        },
    )
    data = r.json()["data"]
    assert data["outcome"] == "ABSTAIN"
    path = COMPARE + "/" + data["id"]
    qid = data["recipients"][0]["qualification_id"]
    reviewed = client.post(
        path + "/reviews/" + qid,
        headers=auth(client, "reviewer"),
        json={"decision": "accept", "reason": "Reviewed batch evidence."},
    ).json()["data"]
    assert reviewed["recipients"][0]["economics"]["net_sar"] == "7400"
    for rid in (request, use):
        assert review(client, rid, "withdraw").json()["data"]["status"] == "WITHDRAWN"
        assert review(client, rid, "withdraw").status_code == 200
    assert not discover(client)["results"] and not discover(client)["use_ideas"]["items"]
    invalid = client.get(path, headers=auth(client)).json()["data"]
    assert invalid["outcome"] == "ABSTAIN" and invalid["recipients"][0]["economics"] is None
    with client.app.state.session_factory() as db:
        assert db.get(Demand, did).status == "CANCELLED"


def test_authority_and_isolation(client):
    assert client.get(URL).status_code == 401
    assert upload(client, key="other").status_code == 404
    assert upload(client, key="reviewer").status_code == 403
    assert upload(client, confirm=1).status_code == 422
    assert upload(client, confirm=False).status_code == 409
    assert inbox(client) == []
    use, _ = submit(client)
    assert review(client, use, key="operator").status_code == 403
    assert review(client, use, key="other").status_code == 404
    assert review(client, use, key="outsider").status_code == 409
    client.app.state.synthetic_reviewers = frozenset({"outsider"})
    rid = upload(client, examples().replace("IN-", "NEW-"), key="outsider").json()["data"][
        "record_ids"
    ][0]
    assert review(client, rid, key="outsider").status_code == 409
    assert review(client, use).status_code == 409
    assert not set(create_app().openapi()["paths"]) & {URL, WEB}


def test_expiry_and_revisions(client, monkeypatch):
    use, request = submit(client)
    assert review(client, use).status_code == 200
    newer = encode([{**r, "revision": "2", "valid_through": "2027-02-01"} for r in rows()])
    assert upload(client, newer).status_code == 409
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=14))
    assert discover(client)["use_ideas"]["items"]
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=15))
    assert not discover(client)["use_ideas"]["items"]
    assert review(client, request).status_code == 409
    assert {item["status"] for item in inbox(client)} == {"EXPIRED"}
    assert len(submit(client, newer)) == 2
    assert len(inbox(client)) == 4


def test_import_rollback_and_rejection(client):
    first = rows()[0]
    rid = submit(client, encode([first]))[0]
    mixed = encode([{**first, "reference": "A-new"}, {**first, "application": "Change"}])
    assert upload(client, mixed).status_code == 409
    assert len(inbox(client)) == 1
    assert review(client, rid, "reject").status_code == 200
    assert review(client, rid).status_code == 409
    assert not discover(client)["use_ideas"]["items"]
    assert upload(client, encode([{**first, "revision": "3"}])).status_code == 409
    new = submit(client, encode([{**first, "revision": "2"}]))[0]
    assert new != rid and len(inbox(client)) == 2


@pytest.mark.parametrize(
    ("which", "key", "value"),
    [
        (0, "recipient", "Unverified"),
        (0, "revision", "0"),
        (0, "reference", "unknown"),
        (1, "method", ""),
        (1, "site", ""),
        (1, "observed", "2027-01-01"),
        (1, "valid_through", "2026-12-24"),
        (1, "requested_t", "1.999"),
        (1, "requested_t", "0"),
        (1, "requested_t", "1e10"),
        (1, "kind", "DEMAND"),
        (1, "unit", ""),
        (1, "bound", "approx"),
    ],
)
def test_bad_source_is_not_imported(monkeypatch, which, key, value):
    monkeypatch.setattr(api, "_now", lambda: NOW)
    data = rows()
    data[which][key] = value
    with pytest.raises(DomainError):
        sources.parse(encode(data), NOW.date())


def test_csv_guards():
    record = rows()[0]
    for raw in [
        "",
        "x" * 64001,
        examples().replace("reference", "revision"),
        encode([record, record]),
        examples() + "truncated,row",
        encode([{**record, "reference": str(n)} for n in range(26)]),
    ]:
        with pytest.raises(DomainError):
            sources.parse(raw, api._now().date())


def test_receipt_required_and_invalidated_source(client):
    use, request = submit(client)
    with client.app.state.session_factory.begin() as db:
        db.get(KnowledgeEntry, use).state = "REJECTED"
    assert review(client, use).status_code == 409
    assert review(client, request).status_code == 200
    with client.app.state.session_factory.begin() as db:
        db.get(KnowledgeEntry, request).state = "SUPERSEDED"
    assert not discover(client)["results"]


def test_advisory_disabled_and_manual_preview(client, monkeypatch):
    service = IntelligenceService(allowlist=frozenset())
    service.kill_switch_tenant("comparison-demo", "operator", False)
    monkeypatch.setattr(commands, "default_service", lambda: service)
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    record = rows()[0]
    preview = client.post(WEB + "/preview", data={**record, "issuer": "<b>Issuer</b>"})
    assert "&lt;b&gt;Issuer" in preview.text and "<b>Issuer" not in preview.text
    result = client.post(
        WEB + "/preview", data={"csv_text": examples(), "check": "deterministic-fallback"}
    )
    assert "Jev disabled" in result.text and "Submit for independent review" in result.text
    assert not inbox(client)
    denied = client.post(
        WEB + "/import",
        data={"csv_text": examples(), "confirm": "on"},
        headers={"Origin": "https://example.invalid"},
    )
    assert denied.status_code == 403


def test_restart_retains_sources_and_rotates_keys(tmp_path, monkeypatch):
    monkeypatch.setenv("CRR_INTELLIGENCE_TASKS_EVALUATED", "1")
    monkeypatch.delenv("CRR_INTELLIGENCE_DISABLED", raising=False)
    service = IntelligenceService(allowlist=frozenset())
    monkeypatch.setattr(commands, "default_service", lambda: service)
    path = tmp_path / "keep.db"
    engine, app, keys = open_demo(path, True)
    app.state.test_keys = keys
    with TestClient(app) as c:
        c.post("/workspace/login", data={"api_key": keys["operator"]})
        preview = c.post(
            WEB + "/preview", data={"csv_text": examples(), "check": "deterministic-fallback"}
        )
        assert "Jev suggestion for copper: metal" in preview.text
        blocked = c.post(WEB + "/preview", data={"csv_text": examples(), "check": "laya-local"})
        assert "Jev unavailable" in blocked.text
        with app.state.session_factory() as db:
            assert db.scalar(select(func.count()).select_from(InferenceRun)) == 1
        assert not inbox(c)
        use, request = submit(c)
        review(c, use)
        review(c, request)
        old = auth(c)
    engine.dispose()
    engine, app, keys = open_demo(path, True)
    app.state.test_keys = keys
    with TestClient(app) as c:
        assert c.get(URL, headers=old).status_code == 401
        assert len(inbox(c)) == 2 and len(discover(c)["results"]) == 1
        assert len(discover(c)["use_ideas"]["items"]) == 1
    engine.dispose()


def test_refuse_non_demo(tmp_path):
    import sqlite3

    path = tmp_path / "other.sqlite"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE sentinel (x int)")
    previous = path.read_bytes()
    with pytest.raises(RuntimeError):
        open_demo(path, True)
    assert path.read_bytes() == previous


def test_search_queue_pagination_and_hidden_history(client, monkeypatch):
    use, request = submit(client)

    def listing(**params):
        return client.get(URL, params=params, headers=auth(client)).json()["data"]

    assert len(listing(q="COPPER")["items"]) == 2
    assert len(listing(q="cable")["items"]) == 1
    assert len(listing(q="IN-101")["items"]) == 1
    assert not listing(q="%")["items"]
    assert len(listing(pending=True)["items"]) == 2
    assert review(client, use).status_code == 200
    assert listing(pending=True)["items"][0]["record_id"] == request
    assert review(client, request, "reject").status_code == 200
    assert not listing(pending=True)["items"]
    monkeypatch.setattr(sources, "MAX_ROWS", 1)
    one = listing()
    two = listing(after=one["next_cursor"])
    assert {one["items"][0]["record_id"], two["items"][0]["record_id"]} == {use, request}
    assert two["next_cursor"] is None
    assert len(discover(client)["use_ideas"]["items"]) == 1
    assert client.get(URL, params={"after": "missing"}, headers=auth(client)).status_code == 409


PATHS = "/workspace/paths"


def test_resource_workbench(client, monkeypatch):
    assert client.get(PATHS, follow_redirects=False).status_code == 303
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    assert PATHS in client.get("/workspace/recipients").text
    assert "Date seeds" not in client.get(PATHS).text
    data = {"ref": "demo-material-agriculture", "demo": 1}
    show = client.get(PATHS, params=data)
    assert show.headers["cache-control"] == "no-store"
    assert "Carbon media trial" in show.text and 'class="card INVESTIGATE"' in show.text
    assert "Evidence needed" in show.text and "ash" in show.text
    reverse = client.get(PATHS, params={"demo": 1, "ref": "demo-application-agriculture"})
    assert "Olive pruning chips" in reverse.text and "Date seeds" in reverse.text
    trial = client.post(PATHS + "/trial", data={**data, "value": "11"})
    assert 'class="card CONFLICT"' in trial.text
    assert "What-if reading" not in client.get(PATHS, params=data).text
    assert client.post(PATHS + "/trial", data={**data, "value": "NaN"}).status_code == 422
    assert client.get(PATHS, params={"ref": data["ref"]}).status_code == 404
    result = client.post(
        PATHS + "/extract",
        data={"demo": 1, "text": "نوى التمر\nرطوبة: ٨٫٥٪\nash=2 ppm\n<script>\nash=4GB"},
    )
    assert "Line 2 · moisture · 8.5 percent" in result.text
    assert "Line 3 · ash · 2 ppm" in result.text and "2 reading(s)" in result.text
    assert "Date seeds" in result.text and "&lt;script&gt;" in result.text
    assert "<script>" not in result.text
    service = IntelligenceService(allowlist=frozenset())
    service.kill_switch_tenant("comparison-demo", "operator", False)
    monkeypatch.setattr(commands, "default_service", lambda: service)
    data["provider"] = "deterministic-fallback"
    assert client.post(PATHS + "/hint", data=data).status_code == 403
    disabled = client.post(PATHS + "/hint", data=data, headers={"Origin": "http://testserver"})
    assert "Jev disabled" in disabled.text and "Carbon media trial" in disabled.text
    client.post("/workspace/login", data={"api_key": "other"})
    assert client.get(PATHS, params={"demo": 1}).status_code == 404


def test_explicit_advisory_preserves_screen(client, monkeypatch):
    monkeypatch.setenv("CRR_INTELLIGENCE_TASKS_EVALUATED", "1")
    service = IntelligenceService(
        allowlist=frozenset(), session_factory=client.app.state.session_factory
    )
    monkeypatch.setattr(commands, "default_service", lambda: service)
    with client.app.state.session_factory.begin() as db:
        service.create_budget(
            db, org="comparison-demo", actor="operator", max_calls=2, label="demo"
        )
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    for kind in ("material", "application"):
        response = client.post(
            PATHS + "/hint",
            headers={"Origin": "http://testserver"},
            data={
                "ref": f"demo-{kind}-copper",
                "demo": "1",
                "provider": "deterministic-fallback",
            },
        )
        assert "Advisory only" in response.text and 'class="card INVESTIGATE"' in response.text
        assert "material_class · metal" in response.text
    with client.app.state.session_factory.begin() as db:
        assert db.scalar(select(func.count()).select_from(InferenceRun)) == 2


def test_saved_path_matrix(client, monkeypatch):
    """32 real lookups, checking all 256 expected edges/nonedges in both directions."""
    from crr import knowledge_api
    from crr.resource_workspace import library

    monkeypatch.setattr(knowledge_api, "_now", lambda: NOW)
    samples, _, _ = library(None, None, True)
    ids = {}
    for row, _ in samples:
        fields = (
            "kind",
            "entry_id",
            "title",
            "family",
            "content",
            "source_identity",
            "source_revision",
        )
        payload = {k: getattr(row, k) for k in fields}
        response = client.post(
            "/v1/knowledge/entries", json=payload, headers=auth(client, "operator")
        )
        assert response.status_code == 200, response.text
        ids[row.kind, row.family] = response.json()["data"]["record_id"]
    assert len(ids) == 32
    checks = 0
    for (kind, family), ref in ids.items():
        path = "/v1/knowledge/resource-paths/" + ref
        response = client.get(path, headers=auth(client, "operator"))
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["coverage"]["scanned"] == 16
        assert not data["coverage"]["truncated"]
        side = "application" if kind == "MATERIAL" else "material"
        by_family = {x[side]["family"]: x["status"] for x in data["results"]}
        assert len(by_family) == len(data["results"])
        for target, candidate in ids:
            if target == kind:
                continue
            source, dest = (family, candidate) if kind == "MATERIAL" else (candidate, family)
            expected = None
            if source == dest or (source, dest) == ("construction", "mining"):
                expected = "INVESTIGATE"
            elif (source, dest) == ("mining", "construction"):
                expected = "CONFLICT"
            elif {source, dest} == {"agriculture", "wood"}:
                expected = "MISSING_INPUT"
            assert by_family.get(candidate) == expected, (kind, source, dest)
            checks += 1
    assert checks == 512
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    saved = client.get(PATHS, params={"ref": ids["APPLICATION", "agriculture"]})
    assert "Date seeds" in saved.text and "Olive pruning chips" in saved.text
    assert "Fictional sample" not in saved.text


PLANNER = "/workspace/planner"
PREVIEW = "/v1/opportunity-plans/preview"


def test_planner_workspace_and_tenant(client):
    from crr.planner_workspace import defaults, sample

    assert client.get(PLANNER, follow_redirects=False).status_code == 303
    data = sample().model_dump(mode="json")
    assert client.post(PREVIEW, json=data, headers=auth(client, "other")).status_code == 404
    assert (
        client.post(PREVIEW, json={**data, "demo": False}, headers=auth(client)).status_code == 404
    )
    assert (
        client.post(PREVIEW, json={**data, "approved": True}, headers=auth(client)).status_code
        == 422
    )
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    with client.app.state.session_factory.begin() as db:
        before = db.scalar(select(func.count()).select_from(OutboxEvent))
    preview = client.post(PREVIEW, json=data, headers=auth(client))
    assert preview.status_code == 200 and preview.headers["cache-control"] == "no-store"
    result = preview.json()["data"]
    assert result["review_first"] == ["R4"]
    assert client.get(PLANNER + "?demo=1").status_code == 200
    packet = client.post(PLANNER, data={**defaults(), "download": "yes"})
    assert packet.json() == result
    assert "attachment" in packet.headers["content-disposition"]
    assert not result["execution_allowed"]
    with client.app.state.session_factory.begin() as db:
        assert db.scalar(select(func.count()).select_from(OutboxEvent)) == before
    invalid = client.post(PLANNER, data={**defaults(), "r0_name": "<script>", "r0_distance_km": ""})
    assert invalid.status_code == 422 and "distance_km" in invalid.text
    assert "&lt;script&gt;" in invalid.text and "<script>" not in invalid.text


def test_saved_planner_reloads_current_evidence(client, monkeypatch):
    from crr import knowledge_api
    from crr.planner_workspace import sample
    from crr.resource_workspace import library

    monkeypatch.setattr(knowledge_api, "_now", lambda: NOW)
    body = sample().model_dump(mode="json")
    body["demo"] = False
    replace = {}
    entries = {}
    for row, _ in library(None, None, True)[0]:
        if row.family not in ("construction", "mining"):
            continue
        fields = (
            "kind",
            "entry_id",
            "title",
            "family",
            "content",
            "source_identity",
            "source_revision",
        )
        item = {k: getattr(row, k) for k in fields}
        entries[row.entry_id] = item
        response = client.post("/v1/knowledge/entries", json=item, headers=auth(client))
        replace[row.entry_id] = response.json()["data"]["record_id"]
    for r in body["routes"]:
        r["application_id"] = replace[r["application_id"]]
    for s in body["supplies"]:
        s["material_id"] = replace[s["material_id"]]
    data = client.post(PREVIEW, json=body, headers=auth(client)).json()["data"]
    assert data["review_first"] == ["R4"]
    review = data["options"][2]["reviews"][0]
    assert review["batch"] == "construction" and review["regulatory"]
    q = review["qualification_request"]
    assert q["requirements"][0]["mandatory"] and not q["evidence_ids"]
    response = client.post("/v1/qualifications/evaluate", json=q, headers=auth(client, "outsider"))
    assert response.json()["data"]["results"][0]["outcome"] == "UNKNOWN"
    outdated = entries["demo-material-construction"]
    assert (
        client.post(
            "/v1/knowledge/entries", json={**outdated, "content": {}}, headers=auth(client)
        ).status_code
        == 200
    )
    assert client.post(PREVIEW, json=body, headers=auth(client)).status_code == 404


def test_market_access_and_reverse_lookup(client):
    web = "/workspace/market"
    endpoint = "/v1/saudi-market"
    assert client.get(web, follow_redirects=False).status_code == 303
    assert client.get(endpoint, headers=auth(client, "other")).status_code == 404
    for query in (
        "cost=-1",
        "cost=1000001",
        "region=unknown",
        "activity=99",
        "need=other",
        "hs=999999",
        "offset=-1",
        "approved=1",
    ):
        assert client.get(endpoint + "?" + query, headers=auth(client)).status_code == 422
    params = {"q": "تمور", "need": "demo-application-agriculture"}
    first = client.get(endpoint, params=params, headers=auth(client))
    assert first.status_code == 200 and first.headers["cache-control"] == "no-store"
    data = first.json()["data"]
    assert data["authorization"] == "NONE" and not data["buyer_confirmed"]
    assert data["directory"]["count"] == 54
    second = client.get(
        endpoint, params=params | {"region": "Hail", "offset": 10}, headers=auth(client)
    ).json()["data"]
    assert first.json()["data"]["trade"] == second["trade"]
    assert second["region"]["name"] == "Hail"
    assert not {x["license"] for x in data["directory"]["items"]}.intersection(
        x["license"] for x in second["directory"]["items"]
    )
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    page = client.get(web, params=params)
    assert "Investigate dates" in page.text and "MISSING_INPUT" in page.text
    assert page.headers["cache-control"] == "no-store"
    assert "<script>alert" not in client.get(web, params={"q": "<script>alert(1)</script>"}).text
    with client.app.state.session_factory.begin() as db:
        assert db.scalar(select(func.count()).select_from(InferenceRun)) == 0


def test_network_watch_lifecycle(client, monkeypatch):
    path = "/v1/network"
    url = path + "/watches"
    h = auth(client)
    body = client.get(path + "/example", headers=h).json()["data"]
    assert (
        client.post(path + "/preview", headers=auth(client, "other"), json=body).status_code == 404
    )
    assert client.post(url, headers=auth(client, "reviewer"), json=body).status_code == 403
    assert client.post(url, headers=h, json=body | {"approved": True}).status_code == 422
    ref = client.post(url, headers=h, json=body).json()["data"]["ref"]
    assert client.post(url, headers=h, json=body).json()["data"]["ref"] == ref
    assert client.get(url, headers=h).json()["data"]["active"] == [ref]
    w = url + "/" + ref
    assert client.get(w, headers=auth(client, "outsider")).status_code == 404
    assert client.delete(w, headers=auth(client, "outsider")).status_code == 404
    r = client.get(w, headers=h)
    assert r.headers["cache-control"] == "no-store"
    assert "CAPACITY:P2" in r.json()["data"]["alerts"]
    assert "EXPIRING:A" in r.json()["data"]["alerts"]
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=10))
    result = client.get(w, headers=h).json()["data"]
    assert {"PLAN_CHANGED", "VALUE_DOWN", "BLOCKED:A"} <= set(result["alerts"])
    assert result["baseline"]["downside_sar"] == "4508.00"
    assert not result["current"]["best"]["selected"]
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=400))
    assert client.get(w, headers=h).json()["data"]["alerts"] == ["PROFILE_UNAVAILABLE"]
    assert client.delete(w, headers=h).status_code == 200
    assert client.delete(w, headers=h).status_code == 200
    assert client.get(w, headers=h).status_code == 404
    assert client.post(url, headers=h, json=body).status_code == 409
    assert not client.get(url, headers=h).json()["data"]["active"]


def test_network_features_and_browser(client):
    url = "/workspace/network"
    h = auth(client)
    assert client.get(url, follow_redirects=False).status_code == 303
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    assert 'dir="rtl"' in client.get(url + "?ar=1").text
    assert client.post(url, data={"action": "watch"}).status_code == 403
    client.app.state.network_plans = {}
    assert 'value="watch"' not in client.get(url).text
    body = client.get("/v1/network/example", headers=h).json()["data"]
    assert client.post("/v1/network/watches", json=body, headers=h).status_code == 403
    assert client.post("/v1/network/preview", json=body, headers=h).status_code == 200
    body["bids"].append(body["bids"][0] | {"name": "more", "quote_reference": "more"})
    assert client.post("/v1/network/preview", json=body, headers=h).status_code == 403
    client.app.state.network_plans = {"comparison-demo": "disabled"}
    assert client.get(url).status_code == 403


def test_network_watch_restart_and_poll(tmp_path, monkeypatch):
    from scripts import network_monitor

    monkeypatch.setattr(api, "_now", lambda: NOW)
    path = tmp_path / "keep.db"
    engine, app, keys = open_demo(path, True)
    app.state.test_keys = keys
    with TestClient(app) as c:
        old = auth(c)
        body = c.get("/v1/network/example", headers=old).json()["data"]
        ref = c.post("/v1/network/watches", headers=old, json=body).json()["data"]["ref"]
    engine.dispose()
    engine, app, keys = open_demo(path, True)
    app.state.test_keys = keys
    with TestClient(app) as c:
        assert c.get("/v1/network/watches", headers=old).status_code == 401

        def fetch(key, suffix):
            return c.get("/v1/network/watches" + suffix, headers=auth(c)).json()["data"]

        monkeypatch.setattr(network_monitor, "fetch", fetch)
        state, updates = network_monitor.changes("", {})
        assert updates[0]["ref"] == ref
        assert not network_monitor.changes("", state)[1]
        monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=10))
        assert "VALUE_DOWN" in network_monitor.changes("", state)[1][0]["alerts"]
    engine.dispose()


def test_network_operations(client, monkeypatch):
    from pathlib import Path

    from crr.network_operations import sweep

    h = auth(client)
    path = "/v1/network"
    raw = client.get(path + "/example", headers=h).json()["data"]
    watches = path + "/watches"
    ref = client.post(watches, headers=h, json=raw).json()["data"]["ref"]
    url = watches + "/" + ref
    csv_text = Path("docs/examples/quote-update.csv").read_text()

    def preview(text, key="operator"):
        return client.post(url + "/reprice", json={"csv_text": text}, headers=auth(client, key))

    assert preview(csv_text, "outsider").status_code == 404
    assert preview(csv_text, "other").status_code == 404
    result = preview(csv_text).json()["data"]
    assert result["report"]["best"]["selected"] == ["A", "D"]
    assert result["baseline"]["selected"] == ["B", "C"]
    for invalid in (
        csv_text.split("Q-D")[0],
        csv_text.replace("Q-D", "Q-C"),
        csv_text.replace("QC-2", "QB-2"),
        csv_text.replace("300", "NaN"),
        csv_text.replace("2026-12-26", "2025-01-01"),
        csv_text.replace("Q-A,QA-2", "Q-A,Q-A"),
    ):
        assert preview(invalid).status_code == 422
    assert client.get(watches, headers=h).json()["data"]["active"] == [ref]
    with client.app.state.session_factory.begin() as db:
        db.get(APIKey, "operator").expires_at = max(NOW, datetime.now(UTC)) + timedelta(days=12)
    assert sweep(client.app)["changed"] == 1
    assert sweep(client.app)["unchanged"] == 1
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=9))
    assert sweep(client.app)["changed"] == 1
    history = client.get(url + "/history", headers=h).json()["data"]
    assert len(history) == 2 and "VALUE_DOWN" in history[0]["alerts"]
    assert client.get(url + "/history", headers=auth(client, "outsider")).status_code == 404
    client.delete(url, headers=h)
    assert not any(sweep(client.app).values())


def test_server_monitor_lifecycle(tmp_path, monkeypatch):
    import time

    from crr.network_operations import install_monitor, sweep

    monkeypatch.setattr(api, "_now", lambda: NOW)
    engine, app, keys = open_demo(tmp_path / "auto.db", True)
    app.state.test_keys = keys
    with app.state.session_factory.begin() as db:
        db.get(APIKey, "operator").expires_at = max(NOW, datetime.now(UTC)) + timedelta(days=1)
    install_monitor(app, 0.1)
    with TestClient(app) as c:
        body = c.get("/v1/network/example", headers=auth(c)).json()["data"]
        ref = c.post("/v1/network/watches", headers=auth(c), json=body).json()["data"]["ref"]
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            history = c.get(f"/v1/network/watches/{ref}/history", headers=auth(c)).json()["data"]
            if history:
                break
            time.sleep(0.05)
        assert len(history) == 1
        with app.state.session_factory.begin() as db:
            db.get(APIKey, "operator").revoked = True
        assert sweep(app)["paused"] == 1
    engine.dispose()


def test_pilot_reporting(client):
    h = auth(client)
    route = "/v1/pilot-outcomes"
    body = client.get("/v1/network/example", headers=h).json()["data"]

    def watch():
        return client.post("/v1/network/watches", headers=h, json=body).json()["data"]["ref"]

    ref = watch()
    url = route + "/" + ref
    entry = dict(
        disposition="switch",
        supplier_before="100",
        supplier_after="80",
        buyer_before="500",
        buyer_after="450",
        review_cost="10",
        fee="25",
        evidence="Fictional ticket A",
        share_with_reviewer="synthetic-summary",
    )

    def record(key="operator", **terms):
        return client.post(url, headers=auth(client, key), json=entry | terms)

    assert record("other").status_code == 404
    assert record("outsider").status_code == 404
    assert record(disposition="keep").status_code == 422
    assert record(share_with_reviewer="no").status_code == 422
    assert record(fee="-1").status_code == 422
    result = record().json()["data"]
    assert result["summary"]["net_sar"] == "-5"
    assert result["summary"]["break_even_fee_sar"] == "20"
    assert result["summary"]["either_party_loses"]
    assert result["summary"]["forecast_sar"] == "4508.00"
    assert record().json()["data"] == result
    assert record(fee="0").status_code == 409

    def ledger(key):
        return client.get(route, headers=auth(client, key)).json()["data"]

    assert not ledger("outsider")["items"]
    assert ledger("operator")["accepted_net_sar"] is None

    def review(key, decision="accept"):
        return client.post(
            url + "/review",
            headers=auth(client, key),
            json=dict(decision=decision, reason="Reviewed synthetic records"),
        )

    assert review("operator").status_code == 403
    assert review("outsider").status_code == 403
    assert review("reviewer").status_code == 200
    assert review("reviewer").status_code == 200
    assert review("reviewer", "reject").status_code == 409
    assert ledger("operator")["accepted_net_sar"] == "-5"
    body["plants"][0]["capacity_t"] = "0"
    url = route + "/" + watch()
    assert record().status_code == 409
    assert record(evidence="Ticket B").status_code == 200
    assert review("reviewer", "reject").status_code == 200
    assert ledger("operator")["accepted"] == ledger("operator")["losses"] == 1


def test_pilot_zero_cost_and_private_view(client):
    from crr.pilot_outcomes import Observation, reconcile

    data = Observation(
        disposition="abstain",
        supplier_before="0",
        supplier_after="0",
        buyer_before="100",
        buyer_after="100",
        review_cost="0",
        fee="0",
        evidence="Fictional register",
        share_with_reviewer="synthetic-summary",
    )
    assert reconcile(data, "0")["return_multiple"] is None
    assert client.get("/workspace/pilot", follow_redirects=False).status_code == 303
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    page = client.get("/workspace/pilot?ar=1")
    assert 'dir="rtl"' in page.text and page.headers["cache-control"] == "no-store"
    assert client.post("/workspace/pilot", data={"action": "record"}).status_code == 403


def test_network_browser_round_trip(client, monkeypatch):
    import json
    from html.parser import HTMLParser
    from pathlib import Path

    from crr.network_operations import sweep

    class Fields(HTMLParser):
        def __init__(self):
            super().__init__()
            self.values = {}

        def handle_starttag(self, tag, attrs):
            fields = dict(attrs)
            if tag == "input" and "name" in fields:
                self.values[fields["name"]] = fields.get("value", "")

    url = "/workspace/network"

    def login_as(key):
        response = client.post(
            "/workspace/login",
            data={"api_key": client.app.state.test_keys[key]},
            follow_redirects=False,
        )
        assert response.status_code == 303

    def submit(**form):
        return client.post(
            url, data=form, headers={"origin": "http://testserver"}, follow_redirects=False
        )

    login_as("operator")
    fields = Fields()
    fields.feed(client.get(url).text)
    export = submit(action="export", **fields.values)
    assert export.status_code == 200
    snapshot = export.json()
    assert snapshot["report"]["best"]["downside_sar"] == "4508.00"
    snapshot["report"]["best"]["downside_sar"] = "999999.00"
    for document in (snapshot, snapshot["plan"]):
        page = submit(action="load", document=json.dumps(document))
        assert page.status_code == 200
        assert "4508.00" in page.text and "999999.00" not in page.text
    assert (
        submit(action="load", document=json.dumps(snapshot | {"approve": True})).status_code == 422
    )
    assert submit(action="unknown", **fields.values).status_code == 422
    assert submit(action="watch").status_code == 422
    assert submit(action="stop").status_code == 422
    assert submit(action="refresh").status_code == 422

    saved = submit(action="watch", **fields.values)
    assert saved.status_code == 303
    location = saved.headers["location"]
    ref = location.split("ref=")[1]
    assert sweep(client.app)["changed"] == 1
    assert sweep(client.app)["unchanged"] == 1
    assert "Recorded changes" in client.get(location).text
    assert 'dir="rtl"' in client.get(url + "?ar=1&ref=" + ref).text
    quotes = Path("docs/examples/quote-update.csv").read_text()
    assert submit(action="refresh", ref=ref, quotes=quotes).status_code == 200
    assert submit(action="refresh", ref=ref, quotes="invalid").status_code == 422
    for actor in ("other", "outsider"):
        login_as(actor)
        assert client.get(location).status_code == 404
        assert submit(action="stop", ref=ref).status_code == 404
        assert submit(action="refresh", ref=ref, quotes=quotes).status_code == 404
    login_as("operator")
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=10))
    page = client.get(location)
    assert "4508.00" in page.text and "Value decreased" in page.text
    assert submit(action="stop", ref=ref).status_code == 303
    assert client.get(location).status_code == 404
