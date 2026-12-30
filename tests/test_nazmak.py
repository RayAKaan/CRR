"""Synthetic identity flows against the real app and a local Supabase protocol double."""

from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from crr import identity, nazmak
from crr.models import Actor, APIKey, BrowserSession, Membership, Organization, OutboxEvent
from scripts.recipient_demo import open_demo

ORG = "comparison-demo"
SUBJECT = str(uuid4())
ORIGIN = "https://nazmak.test"
URL = "https://synthetic.supabase.co"
EMAIL = "operator@example.invalid"
FORM = {"email": EMAIL, "code": "567890"}
COOKIE = identity.CUSTOMER_COOKIE


@pytest.fixture
def customer(tmp_path, monkeypatch, request):
    if getattr(request, "param", False):
        monkeypatch.setenv("CRR_INVITED_PREVIEW", "1")
    monkeypatch.setenv("CRR_AUTH_MODE", "supabase")
    monkeypatch.setenv("CRR_SUPABASE_URL", URL)
    monkeypatch.setenv("CRR_PUBLIC_ORIGIN", ORIGIN)
    monkeypatch.setenv("CRR_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_example")
    monkeypatch.setenv("CRR_GOOGLE_LOGIN", "1")
    engine, app, keys = open_demo(tmp_path / "customer.db", False)
    app.state.keys = keys
    app.state.calls = []
    app.state.profile = {
        "id": SUBJECT,
        "email_confirmed_at": "2026-12-20T00:00:00Z",
        "user_metadata": {"admin": True, "org": "elsewhere"},
    }

    def call(self, path, body=None, bearer=None, method=None):
        app.state.calls.append((path, body))
        if method == "PUT":
            assert path == "user" and bearer == "private-token"
            return {}
        if path.endswith("/challenge"):
            return {"id": str(uuid4())}
        if path == "user":
            assert bearer == "private-token"
            return app.state.profile
        if path == "otp":
            return {}
        if path == "verify" and body["token"] != FORM["code"]:
            raise nazmak.Denied
        return {
            "access_token": "private-token",
            "expires_in": 300,
            "refresh_token": "private-refresh",
        }

    monkeypatch.setattr(nazmak.Provider, "call", call)
    with app.state.session_factory.begin() as db:
        assert db.get(Actor, "nazmak-admin").role == "ORG_ADMIN"
    try:
        with TestClient(
            app, base_url=ORIGIN, headers={"origin": ORIGIN}, follow_redirects=False
        ) as c:
            yield c
    finally:
        engine.dispose()


def grant(c, role="operator", actor="operator", subject=SUBJECT):
    with c.app.state.session_factory.begin() as db:
        identity.manage(db, URL, subject, ORG, actor, role, "nazmak-admin")


def test_customer_entry(customer):
    c = customer
    assert "/login?start=offer" in c.get("/").text
    assert 'href="/?ar=1"' in c.get("/login?ar=1").text
    for url in (
        "/workspace/login?start=offer",
        "/login",
        "/signup",
        "/app",
        "/app/crr",
        "/settings",
    ):
        page = c.get(url, follow_redirects=True)
        assert page.status_code == 200
        assert "Nazmak" in page.text and "Continue with Google" in page.text
        assert "api_key" not in page.text and "Workspace key" not in page.text
        assert page.headers["cache-control"] == "no-store"
    page = c.get("/login?network=1&ar=1")
    assert 'dir="rtl"' in page.text and 'value="network_ar"' in page.text
    assert (
        c.post("/workspace/login", data={"api_key": c.app.state.keys["operator"]}).status_code
        == 404
    )
    assert c.get("/login", headers={"host": "elsewhere.invalid"}).status_code == 403
    for origin in ("null", "https://other.invalid", "http://nazmak.test"):
        assert c.post("/login", headers={"origin": origin}, data=FORM).status_code == 403
    assert not c.app.state.calls
    assert c.post("/login", json=FORM).status_code == 415
    assert c.post("/signup", data={"email": "bad"}).status_code == 422
    for path in ("/login", "/signup"):
        page = c.post(path, data={"email": EMAIL, "destination": "https://other.invalid"})
        assert "one-time-code" in page.text and "other.invalid" not in page.text
        assert c.app.state.calls[-1] == ("otp", {"email": EMAIL, "create_user": path == "/signup"})
    assert c.post("/auth/verify", data=FORM | {"code": "123456"}).status_code == 401
    assert c.post("/auth/verify", data=FORM).status_code == 403
    assert COOKIE not in c.cookies


def test_session_rotation_scope_and_logout(customer):
    c = customer
    grant(c)
    grant(c)
    r = c.post("/auth/verify", data=FORM | {"destination": "network_ar", "ar": "1"})
    assert r.status_code == 303 and r.headers["location"] == "/workspace/network?ar=1"
    assert 'dir="rtl"' in c.get(r.headers["location"]).text
    assert c.get("/login").headers["location"] == "/workspace"
    assert c.get("/settings").status_code == 200
    cookie = r.headers["set-cookie"]
    assert all(flag in cookie for flag in ("Secure", "SameSite=lax", "HttpOnly", "Max-Age=300"))
    assert "private-" not in cookie and EMAIL not in cookie
    old = c.cookies[COOKIE]
    with c.app.state.session_factory() as db:
        ticket = db.scalars(select(BrowserSession)).one()
        assert ticket.digest != old
        assert db.scalars(select(Membership)).one().actor_id == "operator"
        assert (
            len(
                db.scalars(
                    select(OutboxEvent).where(OutboxEvent.event_type == "NAZMAK_MEMBERSHIP_CHANGED")
                ).all()
            )
            == 1
        )
    r = c.post("/auth/verify", data=FORM | {"destination": "//other.invalid"})
    assert r.headers["location"] == "/workspace" and c.cookies[COOKIE] != old
    with c.app.state.session_factory() as db:
        assert len(db.scalars(select(BrowserSession)).all()) == 1
    current = c.cookies[COOKIE]
    assert c.post("/logout").status_code == 303
    assert COOKIE not in c.cookies
    c.cookies.set(COOKIE, current)
    assert c.get("/workspace").status_code == 303


def test_expiry_revocation_and_relink(customer, monkeypatch):
    c = customer
    grant(c)
    assert c.post("/auth/verify", data=FORM).status_code == 303
    with c.app.state.session_factory.begin() as db:
        db.get(Organization, ORG).status = "DISABLED"
    assert c.get("/workspace").status_code == 303
    with c.app.state.session_factory.begin() as db:
        db.get(Organization, ORG).status = "ACTIVE"
        db.get(Actor, "operator").active = False
    assert c.get("/workspace").status_code == 303
    with c.app.state.session_factory.begin() as db:
        db.get(Actor, "operator").active = True
    with pytest.raises(ValueError):
        grant(c, actor="reviewer")
    with pytest.raises(ValueError):
        grant(c, subject=str(uuid4()))
    grant(c, "revoke")
    grant(c)
    assert c.get("/workspace").status_code == 303
    assert c.post("/auth/verify", data=FORM).status_code == 303
    later = identity.now() + timedelta(seconds=301)
    monkeypatch.setattr(identity, "now", lambda: later)
    assert c.get("/workspace").status_code == 303


def test_google_binding_and_failure(customer, monkeypatch):
    c = customer
    grant(c)
    assert c.get("/auth/callback?code=x").status_code == 401
    start = c.post("/auth/google", data={"destination": "need"})
    url = urlsplit(start.headers["location"])
    assert url.netloc == "synthetic.supabase.co"
    params = parse_qs(url.query)
    assert params["redirect_to"] == [ORIGIN + "/auth/callback"]
    assert "code_challenge" in params and "code_verifier" not in params
    result = c.get("/auth/callback?code=x")
    assert result.headers["location"] == "/workspace/market"
    assert c.app.state.calls[-2][0] == "token?grant_type=pkce"
    assert c.get("/auth/callback?code=x").status_code == 401
    c.post("/logout")
    c.app.state.profile["email_confirmed_at"] = None
    assert c.post("/auth/verify", data=FORM).status_code == 401

    def unavailable(*args, **kwargs):
        raise nazmak.Unavailable("internal-detail")

    monkeypatch.setattr(nazmak.Provider, "call", unavailable)
    r = c.post("/login", data=FORM)
    assert r.status_code == 503 and "internal-detail" not in r.text


def test_development_session_does_not_store_key(tmp_path):
    engine, app, keys = open_demo(tmp_path / "dev.db", False)
    try:
        with TestClient(app, follow_redirects=False) as c:
            key = keys["operator"]
            assert c.post("/workspace/login", data={"api_key": key}).status_code == 303
            assert key not in c.cookies[identity.COOKIE]
            assert c.get("/workspace").status_code == 200
            with app.state.session_factory.begin() as db:
                db.get(APIKey, "operator").revoked = True
            assert c.get("/workspace").status_code == 303
    finally:
        engine.dispose()


def test_misconfiguration_never_falls_back(monkeypatch):
    monkeypatch.setenv("CRR_AUTH_MODE", "supabase")
    monkeypatch.delenv("CRR_SUPABASE_PUBLISHABLE_KEY", raising=False)
    with pytest.raises(RuntimeError):
        nazmak.configuration()


def test_password_recovery_and_second_factor(customer):
    c = customer
    grant(c)
    password = "some long synthetic password"
    assert c.post("/login", data={"email": EMAIL, "password": password}).status_code == 303
    assert c.app.state.calls[0][0] == "token?grant_type=password"
    page = c.post("/login", data={"email": EMAIL})
    assert 'pattern="[0-9]{6,10}"' in page.text
    r = c.post("/auth/verify", data=FORM | {"new_password": password})
    assert r.status_code == 303
    assert ("user", {"password": password}) in c.app.state.calls
    c.post("/logout")
    factor = str(uuid4())
    c.app.state.profile["factors"] = [{"id": factor, "status": "verified", "factor_type": "totp"}]
    r = c.post("/auth/verify", data=FORM)
    assert "Authenticator code" in r.text
    assert COOKIE not in c.cookies
    assert "private-token" not in str(c.cookies)
    assert c.post("/auth/factor", data={"code": "123456"}).status_code == 303
    assert c.app.state.calls[-2][0] == f"factors/{factor}/verify"
    assert c.post("/auth/factor", data={"code": "123456"}).status_code == 401


def test_reviewer_and_api_separation(customer):
    c = customer
    grant(c, "reviewer", "reviewer")
    assert c.post("/auth/verify", data=FORM).status_code == 303
    assert "Reviewer" in c.get("/settings").text
    assert 'value="watch"' not in c.get("/workspace/network").text
    assert c.get("/v1/network/example").status_code == 401
    header = {"Authorization": "Bearer " + c.app.state.keys["operator"]}
    assert c.get("/v1/network/example", headers=header).status_code == 200
    assert c.post("/workspace/network", data={"action": "stop", "ref": "x"}).status_code == 403


def test_http_transport(monkeypatch):
    import json

    class Connection:
        status = 200
        closed = False

        def __init__(self, host, timeout):
            assert host == "synthetic.supabase.co" and timeout == 6

        def request(self, method, path, body, headers):
            assert headers["apikey"] == "public"
            assert path == "/auth/v1/otp" and method == "POST"
            assert json.loads(body) == {"email": EMAIL}

        def getresponse(self):
            return self

        def read(self, limit):
            return b"{}"

        def close(self):
            Connection.closed = True

    monkeypatch.setattr(nazmak, "HTTPSConnection", Connection)
    provider = nazmak.Provider(URL, ORIGIN, "public")
    assert provider.call("otp", {"email": EMAIL}) == {}
    assert Connection.closed
    for status, error in [
        (302, nazmak.Unavailable),
        (400, nazmak.Denied),
        (503, nazmak.Unavailable),
    ]:
        Connection.status = status
        with pytest.raises(error):
            provider.call("otp", {"email": EMAIL})


def test_nazmak_entry_choices_and_resending_signup_code(customer):
    c = customer
    start = c.get("/?ar=1").text
    assert 'href="/login?ar=1"' in start and 'href="/signup?ar=1"' in start
    assert "/workspace/login" not in start
    login = c.get("/login?start=need").text
    assert "Email me a code" in login and 'name="password"' not in login
    assert "/login?ar=0&amp;destination=need&amp;method=password" in login
    password = c.get("/login?destination=need&method=password").text
    assert 'autocomplete="current-password"' in password and 'value="need"' in password
    assert "Email me a code" not in password
    assert "method=password" in c.get("/login?method=password&ar=1").text
    signup = c.get("/signup?ar=1").text
    assert 'dir="rtl"' in signup and "/crr/demo?ar=1" in signup
    assert 'name="password"' not in signup and "<script" not in signup
    for intent in ("login", "signup"):
        fields = {"email": EMAIL, "destination": "network_ar", "ar": "1"}
        path = "/" + intent
        challenge = c.post(path, data=fields)
        wrong = c.post("/auth/verify", data=fields | {"intent": intent, "code": "123456"})
        assert wrong.status_code == 401
        for response in (challenge, wrong):
            assert f'name="intent" value="{intent}"' in response.text
            assert f'action="{path}" method="post"' in response.text
            assert 'value="network_ar"' in response.text and 'dir="rtl"' in response.text
            assert 'href="/' + intent + '?ar=1&amp;destination=network_ar"' in response.text
            assert EMAIL not in response.headers.get("location", "")
        c.post(path, data=fields)
        assert c.app.state.calls[-1] == ("otp", {"email": EMAIL, "create_user": intent == "signup"})
        assert COOKIE not in c.cookies
    c.post("/login", data={"email": EMAIL, "intent": "signup"})
    assert c.app.state.calls[-1] == ("otp", {"email": EMAIL, "create_user": False})


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_invited_story_and_restricted_enrolment(customer):
    c = customer
    assert c.get("/crr/demo").status_code == 200
    assert "<a data-invited" in c.get("/").text
    assert "/workspace/login" not in c.get("/crr").text
    assert c.get("/workspace/login", follow_redirects=True).status_code == 200
    assert c.get("/signup").text.count("Accept your invitation") >= 1
    pending = c.post("/signup", data={"email": EMAIL, "destination": "road-sample-extra"})
    assert 'value="road-sample-extra"' in pending.text
    assert c.app.state.calls == [("otp", {"email": EMAIL, "create_user": False})]
    switch = c.post(
        "/auth/verify",
        data={
            "translate": "1",
            "email": EMAIL,
            "intent": "signup",
            "destination": "road-sample-extra",
        },
    )
    assert 'dir="rtl"' in switch.text and 'value="road-sample-extra"' in switch.text
    assert 'name="intent" value="signup"' in switch.text and len(c.app.state.calls) == 1
    bad = c.post("/auth/verify", data=FORM | {"new_password": "short"})
    assert bad.status_code == 422 and len(c.app.state.calls) == 1
    r = c.post("/auth/verify", data=FORM | {"new_password": "not permitted here"})
    assert r.status_code == 403 and COOKIE not in c.cookies
    assert "Workspace access pending" in r.text
    assert all(args != ({"password": "not permitted here"}) for _, args in c.app.state.calls)


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_invited_case_recovery_and_variations(customer, monkeypatch):
    import json
    import re
    from html import unescape

    from crr.invited import case_url

    c = customer
    grant(c)

    def login_url(path):
        return parse_qs(urlsplit(c.get(path).headers["location"]).query)

    url = case_url("missing", "extra")
    assert login_url(url + "&ar=1&other=private") == dict(
        ar=["1"], destination=["road-missing-extra"]
    )
    assert login_url("/workspace/market")["destination"] == ["need"]
    assert login_url("/workspace/paths")["destination"] == ["offer"]
    destination = {"destination": "road-missing-extra", "ar": "1"}
    assert c.post("/auth/verify", data=FORM | destination).headers["location"] == url
    page = c.get(url)
    assert 'dir="rtl"' in page.text and 'class="forecast hold"' in page.text
    assert 'name="document"' not in page.text
    assert (
        'href="/workspace/planner?case=road&amp;reading=missing&amp;fee=extra&amp;ar=0"'
        in page.text
    )
    assert c.get("/workspace/planner?case=road&reading=untrusted").status_code == 404
    home = c.get("/workspace?ar=0")
    assert "Explore the concrete case" in home.text and "api_key" not in home.text
    for fee, saving, joint, charge in [
        ("standard", "20", "2254.00", "0"),
        ("extra", "5", "1254.00", "1000"),
    ]:
        for reading, reason in [("missing", "A test is missing"), ("outside", "Above the buyer")]:
            held = c.get(case_url(reading, fee))
            assert reason in held.text and 'name="document"' not in held.text
            assert (
                "combined gain" not in held.text
                and "SAR</bdi></div>" not in held.text.split("forecast hold")[1]
            )
        response = c.get(case_url("sample", fee))
        assert response.headers["cache-control"] == "no-store"
        assert f"≈ −{saving}%" in response.text and "≈ +38%" in response.text
        doc = unescape(re.search(r'name="document" value="([^"]+)"', response.text)[1])
        assert json.loads(doc)["bids"][0]["dispatch_sar"] == charge
        report = c.post("/workspace/network", data={"action": "load", "document": doc})
        assert report.status_code == 200 and joint in report.text
        terms = unescape(re.search(r'href="([^"]*example_fee=[^"]*)"', response.text)[1])
        assert f'name="r0_dispatch_sar" value="{charge}"' in c.get(terms).text
    past = identity.now()
    monkeypatch.setattr(identity, "now", lambda: past + timedelta(hours=1))
    assert login_url(url)["destination"] == ["road-missing-extra"]
    expired = c.post("/workspace/network?resume=road-sample-extra", data={"document": "private"})
    assert expired.headers["location"] == "/login?ar=0&destination=road-sample-extra"
    unsafe = c.post("/workspace/network?resume=//other.invalid", data={"action": "watch"})
    assert unsafe.headers["location"] == "/login?ar=0&destination=network_en"


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_invited_mfa_and_oauth_returns(customer):
    c = customer
    grant(c, "reviewer", "reviewer")
    c.app.state.profile["factors"] = [
        {"id": str(uuid4()), "status": "verified", "factor_type": "totp"}
    ]
    return_to = {"destination": "road-outside-extra", "ar": "1"}
    assert c.post("/auth/google", data=return_to).status_code == 303
    error = c.get("/auth/callback")
    assert error.status_code == 401 and 'value="road-outside-extra"' in error.text
    c.post("/auth/google", data=return_to)
    challenge = c.get("/auth/callback?code=synthetic")
    assert 'action="/auth/factor"' in challenge.text and COOKIE not in c.cookies
    assert 'value="road-outside-extra"' in challenge.text
    response = c.post("/auth/factor", data={"code": "123456"} | return_to)
    assert response.headers["location"] == "/workspace/planner?case=road&reading=outside&fee=extra"
    assert "Open reviews" in c.get("/workspace?ar=0").text
    assert 'value="watch"' not in c.get("/workspace/network").text
    for unsafe in ("https://other.invalid", "//other.invalid", "road-outside-extra/../secret"):
        assert c.get("/login", params={"destination": unsafe}).headers["location"] == "/workspace"


def test_invited_preview_is_opt_in(customer):
    grant(customer)
    response = customer.post("/auth/verify", data=FORM | {"destination": "road-sample-standard"})
    assert response.headers["location"] == "/workspace"
    assert customer.get("/workspace/planner?case=road").status_code == 404
    assert "<a data-invited" not in customer.get("/").text
