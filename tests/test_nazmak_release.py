"""Verify the public artifact and the separate, account-only synthetic preview."""

import re
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from crr import identity, nazmak
from crr.models import APIKey
from crr.showcase import script_source
from scripts import build_showcase, nazmak_preview

ORIGIN = "https://preview.test"
ISSUER = "https://synthetic.supabase.co"


@pytest.fixture
def configured(tmp_path, monkeypatch):
    path = tmp_path / "private.db"
    monkeypatch.setenv("CRR_DATABASE_URL", "sqlite:///" + path.as_posix())
    monkeypatch.setenv("CRR_AUTH_MODE", "supabase")
    monkeypatch.setenv("CRR_PUBLIC_ORIGIN", ORIGIN)
    monkeypatch.setenv("CRR_SUPABASE_URL", ISSUER)
    monkeypatch.setenv("CRR_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test_only")
    return path


def test_export_is_closed_and_repeatable(configured, tmp_path):
    target = tmp_path / "site"
    assert build_showcase.package(target) == 12
    assert not configured.exists()
    with pytest.raises(FileExistsError):
        build_showcase.package(target)
    headers = (target / "_headers").read_text()
    for path in target.rglob("*.html"):
        html = path.read_text("utf8")
        assert "sb_publishable" not in html and ORIGIN not in html
        assert "CRR" in html and "Nazmak" in html
        assert not re.search(r"<form|<input|/workspace|/login|/signup|/v1/", html)
        for href in re.findall(r'href="([^"]+)"', html):
            assert href.startswith("/") and (target / href[1:] / "index.html").is_file()
        if "<script>" in html:
            assert len(html.encode()) < 100_000
            source = script_source(html.split("<script>")[1].split("</script>")[0])
            assert source in headers and source in html
            assert 'id="work"' not in html
            assert ('data-view="demo"' in html) == (path.parent.name == "demo")
            assert ('dir="rtl"' in html) == ("ar" in path.relative_to(target).parts)
    assert build_showcase.package(target, verify=True) == 12
    (target / "extra.txt").write_text("extraneous")
    with pytest.raises(ValueError):
        build_showcase.package(target, verify=True)
    (target / "extra.txt").unlink()
    (target / "index.html").write_text("changed")
    with pytest.raises(ValueError):
        build_showcase.package(target, verify=True)


def test_fail_closed(configured, monkeypatch):
    with pytest.raises(RuntimeError, match="Initialize"):
        nazmak_preview.open_preview()
    configured.touch()
    with pytest.raises(RuntimeError, match="fixture"):
        nazmak_preview.open_preview()
    with pytest.raises(FileExistsError):
        nazmak_preview.initialize()
    monkeypatch.setenv("CRR_AUTH_MODE", "development")
    with pytest.raises(RuntimeError):
        nazmak_preview.open_preview()


def test_account_only_preview(configured, monkeypatch):
    nazmak_preview.initialize()
    subject = str(uuid4())

    def double(self, path, body=None, bearer=None, method=None):
        if path == "verify":
            return {"access_token": "test-token", "expires_in": 300}
        assert path == "user" and bearer == "test-token"
        return {"id": subject, "email_confirmed_at": "2026-12-26"}

    monkeypatch.setattr(nazmak.Provider, "call", double)
    engine, app = nazmak_preview.open_preview()
    try:
        with app.state.session_factory.begin() as db:
            assert db.scalar(select(APIKey)) is None
            identity.manage(
                db, ISSUER, subject, "comparison-demo", "operator", "operator", "nazmak-admin"
            )
        with TestClient(
            app, base_url=ORIGIN, headers={"origin": ORIGIN}, follow_redirects=False
        ) as c:
            assert c.get("/ready").json() == {"status": "ready"}
            for path in [
                "/docs",
                "/redoc",
                "/openapi.json",
                "/v1/actors",
                "/workspace/login/other",
            ]:
                assert c.get(path).status_code == 404
            assert c.get("/", headers={"host": "untrusted.test"}).status_code == 403
            assert c.post("/workspace/login", data={"api_key": "test"}).status_code == 404
            assert c.post("/login", headers={"origin": "null"}).status_code == 403
            assert c.post("/login", content=b"x" * 1048577).status_code == 413
            for path in ["/", "/crr", "/crr/demo?ar=1"]:
                r = c.get(path)
                assert r.status_code == 200 and "Operator sign-in" not in r.text
                assert r.headers["cache-control"] == "no-store"
                script = r.text.split("<script>")[1].split("</script>")[0]
                assert script_source(script) in r.headers["content-security-policy"]
            assert c.get("/workspace").status_code == 303
            login = c.post(
                "/auth/verify",
                data={
                    "email": "user@example.invalid",
                    "code": "123456",
                    "ar": "1",
                    "destination": "offer",
                },
            )
            assert login.headers["location"] == "/workspace/paths"
            assert 'dir="rtl"' in c.get(login.headers["location"]).text
            for path in ["/workspace/recipients?bulk=1", "/workspace/sources"]:
                r = c.get(path)
                assert r.status_code == 200
                script = r.text.split("<script>")[1].split("</script>")[0]
                assert script_source(script) in r.headers["content-security-policy"]
            assert c.post("/logout").status_code == 303
            assert c.get("/workspace").status_code == 303
    finally:
        engine.dispose()
    monkeypatch.setenv("CRR_SUPABASE_URL", "https://different.supabase.co")
    with pytest.raises(RuntimeError, match="Membership"):
        nazmak_preview.open_preview()


def test_monitor_tracks_membership_without_keys(configured, monkeypatch):
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from crr import network_api, network_operations, recipient_api
    from crr.api import Principal

    monkeypatch.setattr(recipient_api, "_now", lambda: datetime(2026, 12, 26, tzinfo=UTC))
    nazmak_preview.initialize()
    engine, app = nazmak_preview.open_preview()
    subject = str(uuid4())
    org = "comparison-demo"
    try:
        with app.state.session_factory() as db:
            identity.manage(db, ISSUER, subject, org, "operator", "operator", "nazmak-admin")
            db.commit()
            network_api.save(
                SimpleNamespace(app=app),
                db,
                Principal(org, "operator", list(recipient_api.WRITE)),
                network_api.example(),
            )
        assert network_operations.sweep(app)["changed"] == 1
        assert network_operations.sweep(app)["unchanged"] == 1
        with app.state.session_factory.begin() as db:
            identity.manage(db, ISSUER, subject, org, "operator", "revoke", "nazmak-admin")
        assert network_operations.sweep(app)["paused"] == 1
    finally:
        engine.dispose()
