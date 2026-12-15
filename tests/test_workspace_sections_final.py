"""MD018-FINAL Section 8 — complete Workspace section surface tests."""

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
from crr.workspace_api import SECTION_ROLES, WORKSPACE_SECTIONS

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


def _client(org_id: str, scopes: list[str], token: str) -> TestClient:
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


def test_all_17_sections_declared():
    assert len(WORKSPACE_SECTIONS) == 17
    assert set(WORKSPACE_SECTIONS) == {
        "today",
        "genesis",
        "objectives",
        "resources",
        "demand",
        "capabilities",
        "possibilities",
        "investigations",
        "qualifications",
        "decisions",
        "commercial",
        "execution",
        "evidence",
        "value",
        "developer",
        "administration",
        "monitoring",
    }


def test_role_section_sets_fail_closed_and_nested():
    assert SECTION_ROLES["VIEWER"] <= SECTION_ROLES["ANALYST"] <= SECTION_ROLES["ORG_ADMIN"]
    assert "genesis" not in SECTION_ROLES["VIEWER"]
    assert "administration" not in SECTION_ROLES["ANALYST"]
    assert SECTION_ROLES["ORG_ADMIN"] == frozenset(WORKSPACE_SECTIONS)


def test_http_sections_admin_sees_all_analyst_blocked():
    admin = _client("org_s_admin", ["admin:*", "assessments:compute"], "tok-admin")
    admin.post("/workspace/login", data={"api_key": "tok-admin"}, follow_redirects=False)
    r = admin.get("/workspace/sections")
    assert r.status_code == 200
    for name, _title in WORKSPACE_SECTIONS.items():
        assert f"/workspace/section/{name}" in r.text, f"admin missing {name}"
    # each section page renders for admin
    for name in WORKSPACE_SECTIONS:
        rr = admin.get(f"/workspace/section/{name}")
        assert rr.status_code == 200, f"{name}: {rr.status_code}"
        assert 'lang="en"' in rr.text and "<main" in rr.text
    # analyst cannot see administration/execution (held) sections
    analyst = _client("org_s_an", ["assessments:compute"], "tok-an")
    analyst.post("/workspace/login", data={"api_key": "tok-an"}, follow_redirects=False)
    ra = analyst.get("/workspace/sections")
    assert "/workspace/section/administration" not in ra.text
    assert "/workspace/section/genesis" in ra.text
    r404 = analyst.get("/workspace/section/administration")
    assert r404.status_code == 404  # no existence leak
    # unknown section 404
    assert admin.get("/workspace/section/nope").status_code == 404
    # unauthenticated redirect
    anon = _client("org_s_anon", ["admin:*"], "tok-anon")
    assert anon.get("/workspace/sections", follow_redirects=False).status_code == 303
    # Arabic rendering of a section page
    rar = admin.get("/workspace/section/today?lang=ar")
    assert 'lang="ar"' in rar.text and 'dir="rtl"' in rar.text
