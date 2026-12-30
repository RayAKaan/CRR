"""Invited private launcher, two identities, browser fixtures and rollback rehearsal."""

from contextlib import contextmanager
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_decision_workspace import DAY, NET, PILOT, fields, save
from test_guided_intake import BASE, POST, create
from test_nazmak import FORM, ORG
from test_nazmak_release import ISSUER, ORIGIN
from test_nazmak_release import configured as configured

from crr import identity, nazmak, recipient_api
from crr.invited import case_url
from crr.models import APIKey, WorkspaceDraft
from crr.showcase import script_source
from crr.workspace_ui import OFFLINE_GUARD
from scripts import check_preview, nazmak_preview


@contextmanager
def launch(monkeypatch, flag):
    monkeypatch.setenv("CRR_INVITED_PREVIEW", flag)
    engine, app = nazmak_preview.open_preview()
    try:
        with TestClient(
            app, base_url=ORIGIN, headers={"origin": ORIGIN}, follow_redirects=False
        ) as c:
            yield c
    finally:
        engine.dispose()


def access(c, subject, actor="operator", revoke=False):
    with c.app.state.session_factory.begin() as db:
        identity.manage(
            db, ISSUER, subject, ORG, actor, "revoke" if revoke else actor, "nazmak-admin"
        )
        assert db.scalar(select(APIKey)) is None


@pytest.fixture
def preview(configured, monkeypatch):
    subject = [str(uuid4())]

    def double(self, path, body=None, bearer=None, method=None):
        if path == "verify":
            return {"access_token": "fake-token", "expires_in": 300}
        assert path == "user" and bearer == "fake-token"
        return {"id": subject[0], "email_confirmed_at": "2026-12-26"}

    monkeypatch.setattr(nazmak.Provider, "call", double)
    monkeypatch.setattr(recipient_api, "_now", lambda: DAY)
    nazmak_preview.initialize()
    return subject


@pytest.mark.parametrize("ar", [0, 1])
def test_invitation_journeys(preview, monkeypatch, tmp_path, ar):
    pages = {}

    def capture(name, r, status=200):
        assert r.status_code == status, (name, r.status_code, r.text[:200])
        assert r.headers["cache-control"] == "no-store"
        assert 'dir="' + ("rtl" if ar else "ltr") + '"' in r.text
        assert "fake-token" not in r.text and 'name="api_key"' not in r.text
        if OFFLINE_GUARD in r.text:
            assert script_source(OFFLINE_GUARD) in r.headers["content-security-policy"]
        pages[name] = r.text
        return r

    with launch(monkeypatch, "1") as c:
        login = FORM | dict(ar=ar)
        for path in ("/", "/crr/demo"):
            r = c.get(path + f"?ar={ar}")
            script = r.text.split("<script>")[1].split("</script>")[0]
            assert script_source(script) in r.headers["content-security-policy"]
        capture("login", c.get(f"/login?ar={ar}"))
        capture("signup", c.get(f"/signup?ar={ar}"))
        access(c, preview[0])
        assert c.post("/auth/verify", data=login).status_code == 303
        capture("new", c.get(f"/workspace?ar={ar}&theme=light"))
        capture("supply", c.get(BASE))
        assert OFFLINE_GUARD in pages["supply"]
        capture("buyer", c.get("/workspace/market"))
        need, _ = create(c, need="1", example="1")
        capture("requirement", c.get(need))
        url, key = create(c, example="1")
        capture("material", c.get(url))
        endpoint = POST + "?draft=" + key
        changed = dict(
            draft=key,
            version=1,
            name='Stone "B" <test>',
            unit="kg",
            amount="١٢٠٠٠",
            batch="A-12",
            site="الموقع " * 9,
            profile="demo-material-construction",
            reading0="١٤",
        )
        bad = c.post(endpoint, data=changed | dict(amount="٥٫٥"))
        capture("bad-mass", bad, 422)
        assert 'name="amount" aria-invalid="true"' in bad.text
        assert "Stone &quot;B&quot; &lt;test&gt;" in bad.text
        assert 'value="A-12"' in bad.text and 'value="١٤"' in bad.text
        assert 'value="kg" selected' in bad.text and "Worth investigating" not in bad.text
        invalid = c.post(endpoint, data=changed | dict(reading0="101"))
        capture("bad-reading", invalid, 422)
        assert 'name="reading0" aria-invalid="true"' in invalid.text
        assert 'value="101"' in invalid.text
        assert c.post(endpoint, data=changed, headers={"origin": "null"}).status_code == 403
        assert c.post(endpoint, data=changed).status_code == 303
        conflict = c.post(endpoint, data=changed | dict(batch="copy <only>"))
        capture("conflict", conflict, 409)
        assert "copy &lt;only&gt;" in conflict.text and 'value="copy' not in conflict.text
        assert "copy" not in c.get(url).text.split('name="batch"')[1][:90]
        capture("return", c.get(f"/workspace?ar={ar}&theme=dark"))
        capture("case", c.get(case_url()))
        plan = capture("network", c.get(NET))
        update = fields(plan, "compare_version") | dict(capacity_t_0="١٠")
        failed = c.post(NET, data=update | dict(demand_t_0="--"))
        capture("limits", failed, 422)
        assert 'name="demand_t_0" aria-invalid="true"' in failed.text
        edited = capture("changed", c.post(NET, data=update))
        assert fields(edited, "compare_version")["capacity_t_0"] == "10"
        location, ref = save(c, edited)
        capture("saved", c.get(location))
        trial = dict(
            action="record",
            ref=ref,
            disposition="switch",
            supplier_before="٢٤٠٠",
            supplier_after="3300",
            buyer_before="6936",
            buyer_after="6000",
            fee="٥٠",
            review_cost="100",
            evidence="Synthetic-49",
            share_with_reviewer="synthetic-summary",
        )
        error = c.post(PILOT, data=trial | dict(fee="oops"))
        capture("observation", error, 422)
        assert (
            'name="fee" aria-invalid="true"' in error.text and 'value="Synthetic-49"' in error.text
        )
        assert c.post(PILOT, data=trial).status_code == 303
        capture("duplicate", c.post(PILOT, data=trial | dict(fee="45")), 409)
        assert c.post(PILOT, data=dict(action="accept", ref=ref, reason="Test")).status_code == 403
        assert c.post("/logout").status_code == 303
        preview[0] = str(uuid4())
        access(c, preview[0], "reviewer")
        assert c.post("/auth/verify", data=login).status_code == 303
        capture("reviewer", c.get(f"/workspace?ar={ar}"))
        assert c.get(url).status_code == 404
        assert c.post(endpoint, data=changed).status_code == 404
        assert c.get(location).status_code == 404
        capture("trial", c.get(PILOT))
        assert "1686" in pages["trial"]
        decision = dict(action="reject" if ar else "accept", ref=ref, reason="Test")
        failed = c.post(PILOT, data=decision | dict(reason=" "))
        capture("reason", failed, 422)
        assert 'aria-invalid="true"' in failed.text
        assert c.post(PILOT, data=decision).status_code == 303
        capture("decision", c.get(PILOT))
        access(c, preview[0], "reviewer", True)
        assert c.get(PILOT).status_code == 303
        assert c.post(PILOT, data=decision).status_code == 303
    # Disposable local artifact, never placed in the public package.
    (tmp_path / f"preview-{ar}.html").write_text(check_preview.harness(pages, ar), encoding="utf8")


def test_switch_off_and_restore(preview, monkeypatch):
    with launch(monkeypatch, "1") as c:
        access(c, preview[0])
        assert c.post("/auth/verify", data=FORM).status_code == 303
        url, key = create(c, name="Return visit")
        form = dict(draft=key, version=1, unit="t", name="Stale write")
        plan = fields(c.get(NET), "save_version")
    with launch(monkeypatch, "0") as c:
        assert c.post("/auth/verify", data=FORM).status_code == 303
        assert c.get(url).status_code == 404
        assert OFFLINE_GUARD not in c.get(BASE).text
        assert c.post(POST + "?draft=" + key, data=form).status_code == 404
        assert c.post(NET, data=plan).status_code in (400, 404, 422)
    with launch(monkeypatch, "1") as c:
        assert c.post("/auth/verify", data=FORM).status_code == 303
        assert "Return visit" in c.get(url).text
        access(c, preview[0], revoke=True)
        assert c.post(POST + "?draft=" + key, data=form).status_code == 303
        with c.app.state.session_factory() as db:
            assert db.get(WorkspaceDraft, key).version == 1
        assert c.get(url).status_code == 303
