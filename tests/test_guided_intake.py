"""MD-023. Exercise the invited browser surface and its local task with synthetic data."""

import re
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import select
from sqlalchemy.orm.exc import StaleDataError
from test_nazmak import FORM, ORG, grant
from test_nazmak import customer as customer
from test_recipient_discovery import payload

from crr import intake, recipient_api
from crr.demand_model import Demand
from crr.journey import EXAMPLES
from crr.models import OutboxEvent, WorkspaceDraft
from crr.recipient_service import CASE
from crr.resource_workspace import library

BASE = "/workspace/paths"
POST = BASE + "/draft"
FIND = "/workspace/recipients/find"
DAY = datetime(2026, 12, 26, 11, tzinfo=UTC)


@pytest.mark.parametrize(
    "note,expected",
    [
        ("I have 12000 kg of crushed concrete", "12"),
        ("لدي ١٢٫٥ طن من خرسانة مكسرة", "12.5"),
        ("نوى التمر ٨٠٠ كجم\nرطوبة: ٩٪", "0.8"),
        ("I need 2.5 tonnes for a trial", "2.5"),
        ("2 t or 20 kg", None),
        ("5–10 t", None),
        ("1,500 kg", None),
        ("٢ طن أو ٣ طن", None),
        ("~12 t", None),
        ("1e5 kg", None),
        ("−2 kg", None),
        ("0 t", None),
        ("10 lb", None),
        ("12 tons", None),
        ("1.5 kg", None),
        ("about 3 tonnes", None),
        ("10 t/day", None),
        ("حوالي ٢ طن", None),
        ("3 t + 12 lb", None),
        ("3 t\n20 lb", None),
        ("less than 3 t", None),
        ("أقل من ٢ طن", None),
        ("10 kg\n20 kg", None),
    ],
)
def test_local_task(note, expected):
    result = intake.infer_mass(note)
    if expected is None:
        assert result is None
    else:
        value, unit, source = result
        assert source in note and intake.tonnes(value, unit) == expected


def test_alias_task():
    rows, _, _ = library(None, None, True)
    for row, pr in rows:
        for label in [row.title, *pr.aliases, EXAMPLES.get(row.title, row.title)]:
            draft = intake.Draft(
                need=row.kind == "APPLICATION", language="ar", sample=True, note=label
            )
            assert (row.record_id, label) in list(intake.suggest(draft, rows, EXAMPLES))
    draft = intake.Draft(need=False, language="en", note="Date seeds or crushed concrete")
    assert len(list(intake.suggest(draft, rows, {}))) == 2
    assert not list(intake.suggest(draft, [], {}))


@pytest.fixture
def signed(customer, monkeypatch):
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY)
    grant(customer)
    assert customer.post("/auth/verify", data=FORM).status_code == 303
    return customer


def create(c, **data):
    saved = c.post(POST, data=data)
    assert saved.status_code == 303
    location = saved.headers["location"]
    assert re.fullmatch(BASE + r"\?draft=[a-f0-9]{32}", location)
    return location, location.split("=")[1]


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_local_fallback_recovery_and_access(signed, monkeypatch):
    c = signed

    def offline(*a, **kw):
        raise TimeoutError

    monkeypatch.setattr("crr.industrial_source_api.advisory_hint", offline)
    assert "What do you have?" in c.get(BASE).text
    assert "What do you need?" in c.get("/workspace/market").text
    url, key = create(c, note="I have 12 tonnes or 450 kg <script>alert(1)</script>")
    result = c.get(url)
    assert "Quantity unknown" in result.text and "<script>alert" not in result.text
    assert url in c.get("/workspace").text and url in c.get(BASE + "?drafts=1").text
    factory = c.app.state.session_factory
    with factory.begin() as db:
        for org, actor in [(ORG, "reviewer"), ("elsewhere", "operator")]:
            assert (
                intake.load(db, SimpleNamespace(organization_id=org, actor_id=actor), key) is None
            )
    with factory.begin() as db:
        db.get(WorkspaceDraft, key).actor_id = "reviewer"
    assert c.get(url).status_code == 404
    assert c.post(POST + "?draft=" + key, data={"draft": key, "version": "1"}).status_code == 404
    c.post("/logout")
    login = c.get(url).headers["location"]
    assert parse_qs(urlsplit(login).query)["destination"] == ["draft-" + key]
    assert (
        c.post("/auth/verify", data=FORM | {"destination": "draft-" + key}).headers["location"]
        == url
    )
    assert c.get(url).status_code == 404


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_edit_recheck_and_stale(signed):
    c = signed
    url, key = create(c, example=1)
    assert "Worth investigating" in c.get(url).text
    save = POST + "?draft=" + key
    data = dict(
        draft=key,
        version=1,
        unit="t",
        amount="12",
        profile="demo-material-construction",
        reading0="14",
    )
    assert c.post(save, data=data).status_code == 303
    assert "Requirement conflict" in c.get(url).text
    stale = c.post(save, data=data | {"reading0": "7"})
    assert stale.status_code == 409 and "14 ±" in stale.text
    assert c.post(save, data=data | {"version": 2, "reading0": "101"}).status_code == 422
    assert c.post(save, data=data | {"version": 2, "profile": "other"}).status_code == 404
    assert c.post(save, data=data | {"version": 2, "reading0": ""}).status_code == 303
    assert "Check evidence" in c.get(url).text
    fresh, _ = create(c, example=1)
    assert "8 ±" in c.get(fresh).text
    factory = c.app.state.session_factory
    with factory() as a, factory() as b:
        one = a.get(WorkspaceDraft, key)
        two = b.get(WorkspaceDraft, key)
        b.expunge(two)
        b.commit()
        b.add(two)
        one.payload = one.payload | {"batch": "new"}
        a.commit()
        two.payload = {"batch": "old"}
        with pytest.raises(StaleDataError):
            b.commit()


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_arabic_buyer_and_reports(signed):
    c = signed
    c.get("/workspace?ar=1")
    assert "ماذا تحتاج" in c.get("/workspace/market").text
    url, _ = create(c, need=1, example=1)
    html = c.get(url).text
    assert 'dir="rtl"' in html and "مواد محتملة" in html and "خرسانة مكسرة" in html
    url, key = create(c, note="خرسانة مكسرة ١٢ طن\nfines: 8%\nfines: 12%")
    form = dict(unit="t", amount="12", draft=key, version=1, switch=1)
    post = POST + "?draft=" + key
    assert c.post(post, data=form).status_code == 303
    form.pop("switch")
    assert (
        c.post(post, data=form | dict(version=2, profile="demo-material-construction")).status_code
        == 303
    )
    html = c.get(url).text
    assert "غير معروف" in html and "fines 12 percent" in html


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_atomic_csv(signed):
    c = signed
    valid = "name,amount,unit,batch\nDate seeds,1000,kg,North\nنوى التمر,٢,t,South"
    for row in ["a,1,lb,A", "a,1,t,North", "a,2,t", "=formula,2,t,B", 'a,1,t,"bad']:
        r = c.post(POST, data={"csv": valid + "\n" + row})
        assert r.status_code == 422 and "line 4" in r.text
    with c.app.state.session_factory() as db:
        assert not db.scalar(select(WorkspaceDraft))
    form = {"csv": valid, "need": 1, "submission": "a" * 32}
    r = c.post(POST, data=form)
    assert c.post(POST, data=form).status_code == 303
    assert r.status_code == 303
    html = c.get(r.headers["location"]).text
    assert "North" in html and "South" in html
    with c.app.state.session_factory() as db:
        assert sorted(
            intake.Draft(**r.payload).mass for r in db.scalars(select(WorkspaceDraft))
        ) == ["1", "2"]


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_named_search_quote_reuse(signed, monkeypatch):
    c = signed
    with c.app.state.session_factory.begin() as db:
        for demand in db.scalars(select(Demand)):
            demand.timing_start = DAY
            demand.timing_end = DAY + timedelta(days=1)
    html = c.get(FIND).text
    choice = re.search(r'<option value="([0-9a-f]{64})">[^<]*date seed', html, re.I)
    assert choice
    assert c.post(FIND, data={"material_choice": "fake"}).status_code == 409
    body = payload(c)
    lot = body["lot"]
    values = lot | {"material_choice": choice[1]}
    response = c.post(FIND, data=values)
    assert "Sites to check" in response.text
    with c.app.state.session_factory.begin() as db:
        from crr import recipient_discovery as discovery
        from crr import recipient_service as service

        data = discovery.Submission.model_validate(body)
        quotes, sources = discovery.resolve(db, ORG, data, c.app.state.unit_registry, DAY)
        service.submit(db, ORG, "operator", DAY, data.lot, data.report, quotes, sources)
    result = c.post(FIND, data=values).text
    assert "Load terms for editing" in result
    prefix = re.search(r'name="reuse" value="(q\d+_)"', result)[1]
    key = re.search(f'name="{prefix}demand_id" value="([^"]+)"', result)[1]
    form = lot | {"reuse": prefix, prefix + "demand_id": key, prefix + "version": "1"}
    loaded = c.post(FIND, data=form).text
    assert "Terms loaded" in loaded
    assert re.search(f'name="{prefix}price_sar_t"[^>]*value="(780|820)"', loaded)
    assert "Load terms" not in c.post(FIND, data=values | {"batch": "Other"}).text
    with c.app.state.session_factory.begin() as db:
        for demand in db.scalars(select(Demand)):
            demand.timing_end = DAY + timedelta(days=30)
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY + timedelta(days=15))
    assert "Load terms" not in c.post(FIND, data=values).text
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY)
    with c.app.state.session_factory.begin() as db:
        event = db.scalar(select(OutboxEvent).where(OutboxEvent.aggregate_type == CASE))
        event.actor_id = "reviewer"
    assert "Load terms" not in c.post(FIND, data=values).text
    with c.app.state.session_factory.begin() as db:
        db.scalar(
            select(OutboxEvent).where(OutboxEvent.aggregate_type == CASE)
        ).actor_id = "operator"
        for demand in db.scalars(select(Demand)):
            demand.version += 1
    assert "Load terms" not in c.post(FIND, data=values).text


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_matching_example_is_explicit(signed):
    c = signed
    url, key = create(c, note="I have 8000 kg of crushed concrete")
    html = c.get(url).text
    assert "Test example" in html and "Worth investigating" not in html
    form = dict(unit="kg", amount="8000", draft=key, version=1)
    save = POST + "?draft=" + key
    assert c.post(save, data=form | dict(try_profile="demo-material-mining")).status_code == 404
    assert (
        c.post(save, data=form | dict(try_profile="demo-material-construction")).status_code == 303
    )
    html = c.get(url).text
    assert "8 t" in html and "Worth investigating" in html
    assert "Example library" in html


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_submission_retry_cannot_undo_an_edit(signed):
    c = signed
    token = re.search('name="submission" value="([0-9a-f]{32})"', c.get(BASE).text)[1]
    form = {"name": "Stone", "amount": "12", "submission": token}
    location, key = create(c, **form)
    saved = c.post(
        POST + "?draft=" + key, data=dict(name="Stone", amount="15", unit="t", draft=key, version=1)
    )
    assert saved.status_code == 303
    assert create(c, **form) == (location, key)
    assert "15 t" in c.get(location).text
