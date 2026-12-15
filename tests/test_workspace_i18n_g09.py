"""MD018 G09 — Workspace i18n (ar/en), accessibility and role-specific navigation."""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import crr.genesis_model  # noqa: F401
from crr.api import create_app
from crr.models import Actor, APIKey, Base, Location, Organization
from crr.workspace_i18n import (
    CATALOGUE,
    LOCALES,
    direction,
    nav_links_for_role,
    normalize_locale,
    page_shell,
    role_for_scopes,
    translate,
)

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def _client(org_id: str, scopes: list[str], token: str):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"a_{org_id}",
                organization_id=org_id,
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            Location(
                id=f"l_{org_id}",
                organization_id=org_id,
                name="Y",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "TEST"},
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"k_{org_id}",
                organization_id=org_id,
                actor_id=f"a_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=scopes,
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory))


# --- catalogue / locale handling -----------------------------------------------


def test_locale_normalization_and_fallback():
    assert normalize_locale("ar") == "ar"
    assert normalize_locale("ar-SA") == "ar"
    assert normalize_locale("en-US") == "en"
    assert normalize_locale("fr") == "en"  # unsupported -> default, never crash
    assert normalize_locale(None) == "en"
    assert direction("ar") == "rtl" and direction("en") == "ltr"


def test_catalogue_complete_for_both_locales():
    for key, per_locale in CATALOGUE.items():
        for loc in LOCALES:
            assert loc in per_locale and per_locale[loc], f"missing {loc} for {key}"


def test_unknown_key_fails_closed_to_key():
    assert translate("does.not.exist", "ar") == "does.not.exist"


def test_every_catalogue_key_translates_in_both_locales():
    for key in CATALOGUE:
        assert translate(key, "en") != translate(key, "ar") or key.startswith("app.banner")


# --- role-specific navigation ---------------------------------------------------


def test_role_mapping_fail_closed():
    assert role_for_scopes(["admin:*"]) == "ORG_ADMIN"
    assert role_for_scopes(["assessments:compute"]) == "ANALYST"
    assert role_for_scopes(["genesis:write"]) == "ANALYST"
    assert role_for_scopes(["random:read"]) == "VIEWER"  # unknown scopes -> VIEWER
    assert role_for_scopes([]) == "VIEWER"


def test_nav_links_role_scoped_and_never_leak():
    viewer = {k for k, _, _ in nav_links_for_role("VIEWER", "en")}
    admin = {k for k, _, _ in nav_links_for_role("ORG_ADMIN", "en")}
    assert "nav.genesis" not in viewer and "nav.genesis" in admin
    assert "nav.run" not in viewer and "nav.run" in admin
    # viewer subset of analyst subset of admin
    analyst = {k for k, _, _ in nav_links_for_role("ANALYST", "en")}
    assert viewer <= analyst <= admin
    # Arabic labels present and differ from English
    ar = {k: label for k, _, label in nav_links_for_role("ORG_ADMIN", "ar")}
    en = {k: label for k, _, label in nav_links_for_role("ORG_ADMIN", "en")}
    assert all(ar[k] != en[k] for k in ar)


# --- accessible shell ------------------------------------------------------------


def test_page_shell_accessibility_features():
    html_en = page_shell(
        title_key="workspace.dashboard.title", body="<p>x</p>", locale="en", role="ANALYST"
    )
    assert 'lang="en"' in html_en and 'dir="ltr"' in html_en
    assert 'class="skip"' in html_en and 'href="#main"' in html_en
    assert '<main id="main"' in html_en and "aria-label" in html_en
    assert "<nav" in html_en and "aria-label" in html_en
    html_ar = page_shell(
        title_key="workspace.dashboard.title", body="<p>x</p>", locale="ar", role="VIEWER"
    )
    assert 'lang="ar"' in html_ar and 'dir="rtl"' in html_ar
    # role filter: viewer shell must not contain the genesis link
    assert "/v1/genesis/sessions" not in html_ar
    html_admin = page_shell(
        title_key="workspace.dashboard.title", body="<p>x</p>", locale="en", role="ORG_ADMIN"
    )
    assert "/v1/genesis/sessions" in html_admin


# --- HTTP surface -----------------------------------------------------------------


def test_http_localized_pages_and_catalogue():
    token = "tok-g09-admin"
    client = _client("org_g09", ["admin:*", "assessments:compute"], token)
    # login to get cookie
    r = client.post("/workspace/login", data={"api_key": token}, follow_redirects=False)
    assert r.status_code in (303, 302)
    r = client.get("/workspace/i18n/ar")
    assert r.status_code == 200
    assert 'lang="ar"' in r.text and 'dir="rtl"' in r.text
    assert "لوحة المتابعة" in r.text  # Arabic dashboard title
    assert "/v1/genesis/sessions" in r.text  # admin sees genesis link
    r_en = client.get("/workspace/i18n/en")
    assert 'lang="en"' in r_en.text and "Dashboard" in r_en.text
    # unsupported locale falls back to en
    r_fr = client.get("/workspace/i18n/fr")
    assert 'lang="en"' in r_fr.text
    # ?lang= override
    r_q = client.get("/workspace/i18n/en?lang=ar")
    assert 'lang="ar"' in r_q.text
    # catalogue endpoint
    cat = client.get("/v1/i18n/catalogue")
    assert cat.status_code == 200 and "ar" in cat.json()["locales"]
    # analyst role (assessments:compute, no admin): run link yes, genesis link NO
    vtoken = "tok-g09-analyst"
    vclient = _client("org_g09v", ["assessments:compute"], vtoken)
    vclient.post("/workspace/login", data={"api_key": vtoken}, follow_redirects=False)
    rv = vclient.get("/workspace/i18n/en")
    assert rv.status_code == 200
    assert "/workspace/run" in rv.text
    assert "/v1/genesis/sessions" not in rv.text  # role filter: never rendered
    assert "/workspace" in rv.text and "/workspace/logout" in rv.text
    # unauthenticated redirected to login
    anon = _client("org_g09a", ["admin:*"], "tok-g09-anon")
    ra = anon.get("/workspace/i18n/en", follow_redirects=False)
    assert ra.status_code == 303 and "/workspace/login" in ra.headers["location"]
