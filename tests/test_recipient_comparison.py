"""Exercise direct-lot comparison through authenticated endpoints and independent sessions."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr import recipient_api as api
from crr.api import create_app
from crr.domain.errors import DomainError
from crr.knowledge_model import EvidenceRecord, KnowledgeEntry
from crr.models import Actor, APIKey, Base, Organization, OutboxEvent
from crr.qualification_model import Qualification, QualificationReview
from crr.recipient_screen import Lot, Report, blockers, decision, economics, parse_recipients
from crr.recipient_workspace import sample

NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
URL = "/v1/recipient-comparisons"
ROOT = "/workspace/recipients"


def auth(key):
    return {"Authorization": "Bearer " + key}


def app_for(factory):
    return create_app(
        factory,
        catalogue_development_tenant="demo",
        verification_development_tenant="demo",
        synthetic_reviewers=frozenset({"qa", "submitter"}),
    )


def seed(engine):
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as db:
        for org in ("demo", "foreign"):
            db.add(Organization(id=org, name=org, status="ACTIVE", created_at=NOW))
        db.flush()
        for key, scopes in [
            ("submitter", ["admin:*"]),
            ("qa", sorted(api.REVIEW)),
            ("reader", sorted(api.READ)),
            ("foreign", ["admin:*"]),
            ("outsider", ["admin:*"]),
            ("limited", ["assessments:compute"]),
        ]:
            org = "foreign" if key == "foreign" else "demo"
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
                    revoked=False,
                    created_at=NOW,
                )
            )
    return factory


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(api, "_now", lambda: NOW)
    monkeypatch.setattr("crr.knowledge_api._now", lambda: NOW)


@pytest.fixture(scope="module")
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    factory = seed(engine)
    with TestClient(app_for(factory)) as c:
        yield c
    engine.dispose()


def inputs(batch="lot-one"):
    values = sample()
    return {
        "lot": {**{k: values[k] for k in Lot.model_fields}, "batch": batch},
        "report": {**{k: values["lab_" + k] for k in Report.model_fields}, "batch": batch},
        "recipients_csv": values["recipients_csv"],
    }


def create(client, batch):
    response = client.post(URL, json=inputs(batch), headers=auth("submitter"))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def review(client, data, index=0, key="qa", decision="accept"):
    qid = data["recipients"][index]["qualification_id"]
    return client.post(
        f"{URL}/{data['id']}/reviews/{qid}",
        headers=auth(key),
        json={"decision": decision, "reason": "Checked lot report and recipient terms"},
    )


def test_independent_screen_and_persistence(client, monkeypatch):
    data = create(client, "lot-one")
    assert data["outcome"] == "ABSTAIN" and data["authorization"] == "NONE"
    assert data["synthetic"] and all(r["economics"] is None for r in data["recipients"])
    assert review(client, data, key="submitter").status_code == 409
    assert review(client, data, key="outsider").status_code == 403
    assert review(client, data, key="reader").status_code == 403
    assert review(client, data, key="foreign").status_code == 404
    assert review(client, data, index=2).status_code == 409
    assert review(client, data, index=1).json()["data"]["outcome"] == "HIGHER_NET"
    response = review(client, data)
    assert response.status_code == 200, response.text
    ranked = response.json()["data"]
    a, b, c = ranked["recipients"]
    assert ranked["best_ids"] == [a["qualification_id"]]
    assert Decimal(a["economics"]["net_sar"]) == 7100
    assert Decimal(a["economics"]["delta_sar"]) == 1100
    assert Decimal(a["economics"]["break_even_freight_sar"]) == 1500
    assert Decimal(b["economics"]["net_sar"]) == 6800
    assert c["economics"] is None and "INSUFFICIENT_CAPACITY" in c["blockers"]
    assert review(client, data).json()["data"] == ranked
    assert review(client, data, decision="reject").status_code == 409
    assert create(client, "lot-one") == ranked
    path = f"{URL}/{data['id']}"
    with TestClient(app_for(client.app.state.session_factory)) as fresh:
        assert fresh.get(path, headers=auth("reader")).json()["data"] == ranked
        fresh.app.state.synthetic_reviewers = frozenset()
        assert fresh.get(path, headers=auth("reader")).json()["data"]["outcome"] == "ABSTAIN"
    assert client.get(path, headers=auth("foreign")).status_code == 404
    assert client.get(path, headers=auth("limited")).status_code == 403
    assert client.get(path).status_code == 401
    monkeypatch.setattr(api, "_now", lambda: NOW + timedelta(days=15))
    expired = client.get(path, headers=auth("reader")).json()["data"]
    assert expired["outcome"] == "ABSTAIN"
    assert {"QUOTE_EXPIRED", "REPORT_EXPIRED"} <= set(expired["recipients"][0]["blockers"])


def test_knowledge_bridge_and_rejection(client):
    data = create(client, "lot-two")
    result = review(client, data, decision="reject").json()["data"]
    assert result["recipients"][0]["blockers"] == ["REJECTED"]
    assert result["outcome"] == "ABSTAIN"
    path = "/v1/knowledge/materials/" + data["material_record_id"] + "/applications"
    ideas = client.get(path, headers=auth("reader")).json()["data"]
    assert data["recipients"][0]["application_record_id"] in {
        r["application"]["record_id"] for r in ideas["results"]
    }
    assert not ideas["authoritative_usable"]


def test_generic_review_cannot_unlock(client):
    data = create(client, "lot-three")
    qid = data["recipients"][0]["qualification_id"]
    response = client.post(
        f"/v1/qualifications/{qid}/review",
        headers=auth("qa"),
        json={"decision": "APPROVED_WITHIN_SCOPE", "reason": "Generic review"},
    )
    assert response.status_code == 200
    row = client.get(f"{URL}/{data['id']}", headers=auth("reader")).json()["data"]["recipients"][0]
    assert row["economics"] is None and row["blockers"] == ["REVIEW_NOT_APPLICABLE"]


def test_invalid_import_atomic_and_no_fake_review(client):
    def counts():
        with client.app.state.session_factory() as db:
            return [
                db.scalar(select(func.count()).select_from(t))
                for t in (
                    KnowledgeEntry,
                    EvidenceRecord,
                    Qualification,
                    QualificationReview,
                    OutboxEvent,
                )
            ]

    before = counts()
    bad = inputs("lot-bad")
    assert client.post(URL, json=bad, headers=auth("reader")).status_code == 403
    assert client.post(URL, json=bad, headers=auth("foreign")).status_code == 404
    assert (
        client.post(URL, json={**bad, "approved": True}, headers=auth("submitter")).status_code
        == 422
    )
    bad["recipients_csv"] += "truncated,row"
    response = client.post(URL, json=bad, headers=auth("submitter"))
    assert response.status_code == 422 and "Line 5" in response.text
    assert counts() == before


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("freight_sar", None, "MISSING_FREIGHT_SAR"),
        ("capacity_t", None, "MISSING_CAPACITY_T"),
        ("capacity_t", "9.999", "INSUFFICIENT_CAPACITY"),
        ("qa_sar", None, "MISSING_QA_SAR"),
        ("grade", "b", "GRADE_MISMATCH"),
        ("property_code", "metal", "PROPERTY_CODE_MISMATCH"),
        ("method", "m2", "METHOD_MISMATCH"),
        ("unit", "kg", "UNIT_MISMATCH"),
        ("limit", "7.19", "LIMIT_NOT_MET_WITH_UNCERTAINTY"),
        ("quote_through", NOW.date() - timedelta(days=1), "QUOTE_EXPIRED"),
    ],
)
def test_blockers(field, value, code):
    payload = inputs()
    lot = Lot(**payload["lot"])
    lab = Report(**payload["report"])
    quote = parse_recipients(payload["recipients_csv"])[0]
    assert code in blockers(lot, quote.model_copy(update={field: value}), lab, NOW.date())


def test_report_edges():
    payload = inputs()
    lot = Lot(**payload["lot"])
    lab = Report(**payload["report"])
    quote = parse_recipients(payload["recipients_csv"])[0]
    assert blockers(lot, quote, None, NOW.date()) == ["LAB_REPORT_REQUIRED"]
    assert blockers(lot, quote, lab.model_copy(update={"batch": "other"}), NOW.date()) == [
        "BATCH_MISMATCH"
    ]
    assert blockers(lot, quote, lab, NOW.date() - timedelta(days=1)) == ["FUTURE_OBSERVATION"]
    assert not blockers(lot, quote, lab, lab.valid_through)
    floor = quote.model_copy(update={"bound": "min", "limit": "6.8"})
    assert not blockers(lot, floor, lab, NOW.date())
    assert blockers(lot, floor.model_copy(update={"limit": "6.81"}), lab, NOW.date())


@pytest.mark.parametrize(
    ("current", "outcome"), [("7100", "TIE"), ("7100.01", "KEEP_CURRENT"), ("-20", "HIGHER_NET")]
)
def test_delta(current, outcome):
    payload = inputs()
    lot = Lot(**{**payload["lot"], "current_net_sar": current})
    quote = parse_recipients(payload["recipients_csv"])[0]
    row = {"qualification_id": "r", "economics": economics(lot, quote)}
    assert decision([row])["outcome"] == outcome
    if outcome == "HIGHER_NET":
        assert decision([row, dict(row, qualification_id="s")])["best_ids"] == ["r", "s"]


@pytest.mark.parametrize("value", ["NaN", "-1", "1e9", "Infinity", "0.003", "9" * 500])
def test_csv_rejects_bad_money(value):
    with pytest.raises(DomainError):
        parse_recipients(inputs()["recipients_csv"].replace(",400,", f",{value},"))


def test_browser_forms(client):
    with TestClient(client.app) as browser:
        assert browser.get(ROOT, follow_redirects=False).status_code == 303
        browser.post("/workspace/login", data={"api_key": "submitter"})
        assert "Load three example quotes" in browser.get(ROOT).text
        form = sample()
        form["batch"] = form["lab_batch"] = "<b>batch</b>"
        invalid = browser.post(ROOT, data={**form, "tonnes": "-1"})
        assert invalid.status_code == 422 and "&lt;b&gt;batch" in invalid.text
        response = browser.post(ROOT, data=form)
        assert "No comparable offer yet" in response.text
        assert "<b>batch</b>" not in response.text
        assert response.headers["cache-control"] == "no-store"
        browser.get("/workspace/logout")
        browser.post("/workspace/login", data={"api_key": "qa"})
        assert "Confirm profile and report" in browser.get(response.url).text


def test_no_evidence_and_changed_evidence_block(client):
    payload = inputs("lot-evidence")
    response = client.post(URL, json={**payload, "report": None}, headers=auth("submitter"))
    data = response.json()["data"]
    assert "LAB_REPORT_REQUIRED" in data["recipients"][0]["blockers"]
    assert review(client, data).status_code == 409
    approved = review(client, create(client, "new-report")).json()["data"]
    assert approved["outcome"] == "HIGHER_NET"
    qid = approved["recipients"][0]["qualification_id"]
    other = create(client, "other-report")
    response = client.post(
        f"/v1/qualifications/{qid}/evidence",
        headers=auth("submitter"),
        json={"evidence_ids": [other["evidence_id"]]},
    )
    assert response.status_code == 200
    rechecked = client.get(f"{URL}/{approved['id']}", headers=auth("reader")).json()["data"]
    assert rechecked["outcome"] == "ABSTAIN"
    assert "EVIDENCE_SET_CHANGED" in rechecked["recipients"][0]["blockers"]


def test_csv_bounds_and_incomplete_destination():
    header, first, *_ = inputs()["recipients_csv"].splitlines()
    assert (
        parse_recipients("\ufeff" + header + "\n" + first.replace(",400,", ",,"))[0].freight_sar
        is None
    )
    for text in [
        header + "\n" + first + "\n" + first,
        header.replace("site", "recipient") + "\n" + first,
        header + "\n" + first.replace(",bales,", ",unknown,"),
        header + "\n" + first.replace("2027-01-09", "0"),
        "x" * 64001,
        "\n".join([header] + [first.replace("Mill A", str(i)) for i in range(26)]),
    ]:
        with pytest.raises(DomainError):
            parse_recipients(text)


def test_reuse_quotes_without_old_lab_or_decision(client):
    data = create(client, "reuse-lot")
    with TestClient(client.app) as browser:
        browser.post("/workspace/login", data={"api_key": "submitter"})
        form = browser.get(ROOT, params={"reuse": data["id"]})
        assert "Mill A" in form.text and "TEST-42" not in form.text
        assert 'name="lab_batch" type="text" value=""' in form.text
        assert (
            browser.post(
                ROOT, data=sample(), headers={"Origin": "https://example.invalid"}
            ).status_code
            == 403
        )


def test_routes_require_explicit_opt_in():
    app = create_app()
    assert not any(path.startswith((URL, ROOT)) for path in app.openapi()["paths"])
