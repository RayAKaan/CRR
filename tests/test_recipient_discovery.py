"""Exercise discovery from canonical demand through the existing comparison review."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.pool import StaticPool

from crr import recipient_api as api
from crr.demand_model import Demand
from crr.models import Actor, APIKey, Organization, OutboxEvent
from crr.recipient_workspace import sample
from scripts.recipient_demo import demo

NOW = datetime(2026, 12, 26, 11, tzinfo=UTC)
ROOT = "/v1/recipient-comparisons"
FIND = f"{ROOT}/discover"
SUBMIT = f"{ROOT}/from-demand"
FIRST = "demo-date_seed-0"
SECOND = "demo-date_seed-1"
WEB = "/workspace/recipients/find"


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    app, keys = demo(engine)
    monkeypatch.setattr(api, "_now", lambda: NOW)
    with app.state.session_factory.begin() as db:
        for d in db.scalars(select(Demand)):
            d.timing_start = NOW
            d.timing_end = NOW + timedelta(days=1)
        db.add(Organization(id="elsewhere", name="Other", status="ACTIVE", created_at=NOW))
        db.flush()
        for key, org, scopes in [
            ("writer", "comparison-demo", ["admin:*"]),
            ("limited", "comparison-demo", sorted(api.WRITE)),
            ("other", "elsewhere", ["admin:*"]),
        ]:
            db.add(
                Actor(
                    id=key,
                    organization_id=org,
                    name=key,
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            db.flush()
            db.add(
                APIKey(
                    id=key,
                    organization_id=org,
                    actor_id=key,
                    secret_hash=sha256(key.encode()).hexdigest(),
                    scopes=scopes,
                    created_at=NOW,
                )
            )
            keys[key] = key
    app.state.test_keys = keys
    with TestClient(app) as c:
        yield c
    engine.dispose()


def auth(c, key="operator"):
    return {"Authorization": "Bearer " + c.app.state.test_keys[key]}


def search(c, **kw):
    query = {**c.app.state.discovery_examples[0], **kw}
    response = c.post(FIND, json=query, headers=auth(c))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def payload(c):
    form = sample()
    return {
        "lot": {
            **c.app.state.discovery_examples[0],
            "batch": form["batch"],
            "current_net_sar": "6000",
        },
        "report": {k[4:]: v for k, v in form.items() if k.startswith("lab_")},
        "quotes": [
            {
                "demand_id": id_,
                "version": 1,
                "capacity_t": "10",
                "price_sar_t": price,
                "handling_sar_t": "20",
                "freight_sar": freight,
                "qa_sar": "100",
                "quote_through": form["lab_valid_through"],
            }
            for id_, price, freight in [(FIRST, "780", "400"), (SECOND, "820", "1100")]
        ],
    }


def submit(c):
    r = c.post(SUBMIT, json=payload(c), headers=auth(c))
    assert r.status_code == 200, r.text
    return r.json()["data"]


def accept(c, data, index=0, key="reviewer"):
    qid = data["recipients"][index]["qualification_id"]
    return c.post(
        f"{ROOT}/{data['id']}/reviews/{qid}",
        headers=auth(c, key),
        json={"decision": "accept", "reason": "Checked batch and specification."},
    )


def revise(c, **kw):
    r = c.patch(
        f"/v1/demands/{FIRST}",
        json=kw,
        headers={**auth(c, "writer"), "If-Match": "version-1", "Idempotency-Key": "change"},
    )
    assert r.status_code == 200, r.text


def test_shortlist_read_only_and_unit_conversion(client):
    with client.app.state.session_factory() as db:
        before = db.scalar(select(func.count()).select_from(OutboxEvent))
    data = search(client)
    assert data["authorization"] == "NONE" and data["synthetic"]
    a, b, c = data["results"]
    assert a["remaining_t"] == "12" and b["remaining_t"] == "10" and b["minimum_t"] == "1"
    assert a["status"] == b["status"] == "REQUEST_QUOTE"
    assert c["blockers"] == ["INSUFFICIENT_DEMAND"]
    assert not any("economics" in row or "price_sar_t" in row for row in data["results"])
    assert search(client, subfamily="no-match")["results"] == []
    with client.app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(OutboxEvent)) == before


def test_two_sites_review_and_invalidation(client):
    data = submit(client)
    assert data["outcome"] == "ABSTAIN" and data["authorization"] == "NONE"
    assert submit(client) == data
    assert accept(client, data, key="operator").status_code == 403
    assert accept(client, data).status_code == 200
    approved = accept(client, data, 1).json()["data"]
    a, b = approved["recipients"]
    assert approved["best_ids"] == [a["qualification_id"]] and a["economics"]["delta_sar"] == "1100"
    assert a["demand"] == {"demand_id": FIRST, "version": 1, "reference": FIRST}
    revise(client, status="PAUSED")
    response = client.get(f"{ROOT}/{data['id']}", headers=auth(client)).json()["data"]
    assert response["best_ids"] == [b["qualification_id"]]
    stale = response["recipients"][0]
    assert stale["economics"] is None and "DEMAND_CHANGED_OR_UNAVAILABLE" in stale["blockers"]
    assert client.post(SUBMIT, json=payload(client), headers=auth(client)).status_code == 409


def test_window_expires_before_quote_and_blocks_review(client, monkeypatch):
    data = submit(client)
    assert accept(client, data).status_code == 200
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=1))
    assert accept(client, data, 1).status_code == 409
    closed = client.get(f"{ROOT}/{data['id']}", headers=auth(client)).json()["data"]
    assert closed["outcome"] == "ABSTAIN"
    assert all("WINDOW_CLOSED" in r["blockers"] for r in closed["recipients"])


def test_revision_requires_new_review_even_when_still_matching(client):
    prior = submit(client)
    revise(client, quantity_max="15000")
    assert accept(client, prior).status_code == 409
    revised = payload(client)
    revised["quotes"][0]["version"] = 2
    result = client.post(SUBMIT, json=revised, headers=auth(client)).json()["data"]
    assert result["id"] != prior["id"] and result["outcome"] == "ABSTAIN"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"grade": "B"}, "GRADE_MISMATCH"),
        ({"physical_form": "shredded"}, "PHYSICAL_FORM_MISMATCH"),
        ({"family": "other"}, "FAMILY_MISMATCH"),
        ({"tonnes": "0.999"}, "BELOW_MINIMUM"),
        ({"tonnes": "12.001"}, "INSUFFICIENT_DEMAND"),
    ],
)
def test_lot_screen(client, change, reason):
    assert all(reason in r["blockers"] for r in search(client, **change)["results"])


@pytest.mark.parametrize(
    ("column", "value", "reason"),
    [
        ("status", "PAUSED", "DEMAND_INACTIVE"),
        ("unit_registry_version", "legacy", "UNIT_UNRESOLVED"),
        ("timing_start", NOW + timedelta(hours=1), "WINDOW_NOT_OPEN"),
        ("certifications", ["additional"], "ADDITIONAL_REQUIREMENTS"),
        ("quality_requirements", {"required_keys": ["metal"]}, "ADDITIONAL_REQUIREMENTS"),
        ("location_constraints", {"zone": "restricted"}, "ADDITIONAL_REQUIREMENTS"),
        ("regulatory_constraints", {"permit": True}, "ADDITIONAL_REQUIREMENTS"),
    ],
)
def test_recheck_before_submission(client, column, value, reason):
    body = payload(client)
    with client.app.state.session_factory.begin() as db:
        setattr(db.get(Demand, FIRST), column, value)
    row = next(r for r in search(client)["results"] if r["demand_id"] == FIRST)
    assert reason in row["blockers"]
    assert client.post(SUBMIT, json=body, headers=auth(client)).status_code == 409
    with client.app.state.session_factory() as db:
        assert not db.scalar(select(OutboxEvent))


def test_tenant_and_permission_boundary(client):
    lot = client.app.state.discovery_examples[0]
    assert client.post(FIND, json=lot).status_code == 401
    for key, status in [("other", 404), ("limited", 403)]:
        assert client.post(FIND, json=lot, headers=auth(client, key)).status_code == status
        assert (
            client.post(SUBMIT, json=payload(client), headers=auth(client, key)).status_code
            == status
        )
    data = submit(client)
    assert client.get(f"{ROOT}/{data['id']}", headers=auth(client, "limited")).status_code == 404
    with client.app.state.session_factory.begin() as db:
        d = db.get(Demand, FIRST)
        d.organization_id = "elsewhere"
        d.created_by = "other"
    assert FIRST not in str(search(client))
    body = payload(client)
    foreign = client.post(SUBMIT, json=body, headers=auth(client))
    body["quotes"][0]["demand_id"] = "absent"
    missing = client.post(SUBMIT, json=body, headers=auth(client))
    assert foreign.status_code == missing.status_code == 409
    assert FIRST not in foreign.text and "Desert Carbon" not in foreign.text


@pytest.mark.parametrize(
    "patch",
    [
        {"source_type": "REAL"},
        {"share_for_recipient_comparison": 1},
        {"recipient_discovery_v1": {"recipient": "Incomplete"}},
    ],
)
def test_opt_in_and_valid_profile_required(client, patch):
    with client.app.state.session_factory.begin() as db:
        provenance = db.get(Demand, FIRST).provenance
    # The canonical PATCH must persist a numeric 1 even though Python compares 1 == True.
    revise(client, provenance={**provenance, **patch})
    data = search(client)
    assert data["coverage"]["skipped"] == 1 and "Desert Carbon" not in str(data)
    terms = payload(client)
    terms["quotes"][0]["version"] = 2
    assert client.post(SUBMIT, json=terms, headers=auth(client)).status_code == 409


def test_no_quote_or_recipient_fabrication(client):
    body = payload(client)
    first = body["quotes"][0]
    for bad in [
        {"recipient": "Invented"},
        {"freight_sar": None},
        {"price_sar_t": 1.1},
        {"version": True},
        {"approved": True},
    ]:
        body["quotes"][0] = {**first, **bad}
        assert client.post(SUBMIT, json=body, headers=auth(client)).status_code == 422
    body["quotes"] = [first, first]
    assert client.post(SUBMIT, json=body, headers=auth(client)).status_code == 409
    body["quotes"] = [{**first, "capacity_t": "9.999"}]
    data = client.post(SUBMIT, json=body, headers=auth(client)).json()["data"]
    assert "INSUFFICIENT_CAPACITY" in data["recipients"][0]["blockers"]
    assert accept(client, data).status_code == 409


def test_pagination_and_strict_declarations(client, monkeypatch):
    monkeypatch.setattr(api.discovery, "PAGE", 2)
    first = search(client)
    assert first["coverage"]["next_cursor"] == SECOND
    response = client.post(
        FIND,
        json=client.app.state.discovery_examples[0],
        params={"after": SECOND},
        headers=auth(client),
    )
    last = response.json()["data"]
    assert last["coverage"]["next_cursor"] is None and len(last["results"]) == 1
    assert last["results"][0]["profile"]["recipient"] == "Small Kiln"
    assert client.post(FIND, json={"tonnes": "0"}, headers=auth(client)).status_code == 422


def test_workspace_and_scoped_reuse(client):
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    for i, expected in enumerate(["Desert Carbon", "Mill A", "Foundry"]):
        lot = client.app.state.discovery_examples[i]
        assert lot["subfamily"] in client.get(WEB, params={"example": i}).text
        assert expected in client.post(WEB, data=lot).text
    data = payload(client)
    form = {
        **data["lot"],
        **{"lab_" + k: v for k, v in data["report"].items()},
        **{"q0_" + k: v for k, v in data["quotes"][0].items()},
        "q0_select": "on",
    }
    invalid = client.post(WEB + "/compare", data={**form, "q0_freight_sar": ""})
    assert invalid.status_code == 422 and 'value="780"' in invalid.text
    result = client.post(WEB + "/compare", data=form)
    assert result.status_code == 200 and "No comparable offer yet" in result.text
    assert FIRST in result.text and "Reuse quotes" not in result.text
    assert (
        client.post(WEB, data=lot, headers={"Origin": "https://example.invalid"}).status_code == 403
    )
    revise(client, status="PAUSED")
    changed = client.post(WEB + "/compare", data={**form, "q0_freight_sar": ""})
    assert 'value="780"' not in changed.text


def test_new_canonical_demand_and_profile_restrictions(client):
    with client.app.state.session_factory() as db:
        provenance = db.get(Demand, FIRST).provenance
    declaration = {
        "source_type": "SYNTHETIC",
        "share_for_recipient_comparison": True,
        "private_note": "DO-NOT-PUBLISH",
        "recipient_discovery_v1": {
            **provenance["recipient_discovery_v1"],
            "recipient": "New Mill <trial>",
            "reference": "SYN-NEW",
        },
    }
    response = client.post(
        "/v1/demands",
        headers={**auth(client, "writer"), "Idempotency-Key": "new-synthetic-demand"},
        json={
            "required_state": "date_seed",
            "quantity_min": "1",
            "quantity_target": "11",
            "quantity_max": "14",
            "unit": "t",
            "unit_registry_version": "CRR-UNITS-0.1",
            "timing_start": NOW.isoformat(),
            "timing_end": (NOW + timedelta(hours=2)).isoformat(),
            "status": "ACTIVE",
            "provenance": declaration,
        },
    )
    assert response.status_code == 201, response.text
    new_id = response.json()["data"]["id"]
    data = search(client)
    assert "DO-NOT-PUBLISH" not in str(data)
    match = next(r for r in data["results"] if r["demand_id"] == new_id)
    assert match["remaining_t"] == "11" and match["status"] == "REQUEST_QUOTE"
    client.post("/workspace/login", data={"api_key": client.app.state.test_keys["operator"]})
    page = client.post(WEB, data=client.app.state.discovery_examples[0])
    assert "New Mill &lt;trial&gt;" in page.text and "DO-NOT-PUBLISH" not in page.text
    assert "What to ask this site" in page.text
    terms = payload(client)
    terms["quotes"][0]["demand_id"] = new_id
    result = client.post(SUBMIT, json=terms, headers=auth(client)).json()["data"]
    assert result["recipients"][0]["profile"]["recipient"] == "New Mill <trial>"
    assert "DO-NOT-PUBLISH" not in str(result)
