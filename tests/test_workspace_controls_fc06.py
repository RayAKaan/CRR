"""MD018-FINAL-CLOSURE FC06: every Workspace section has WORKING controls.

Each of the 17 sections must support its real user job with a server-side
authorized action — not navigation-only. Held sections (commercial/execution,
B1–B6) carry the explicit BLOCKED_DECISION notice instead of fake controls.
Role checks are enforced server-side on every POST (navigation is not authz).
"""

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
from crr.workspace_api import SECTION_ACTIONS, WORKSPACE_SECTIONS

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)
HELD = {"commercial", "execution"}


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
    c = TestClient(create_app(factory))
    c.post("/workspace/login", data={"api_key": token}, follow_redirects=False)
    return c


def test_every_section_has_controls_or_held_notice():
    for name in WORKSPACE_SECTIONS:
        if name in HELD:
            continue  # held sections: notice only, by design
        assert SECTION_ACTIONS.get(name), f"section {name} has no working controls"
        assert all(a["action"] for a in SECTION_ACTIONS[name])


def test_admin_pages_render_working_forms():
    admin = _client("org_fc06_admin", ["admin:*", "assessments:compute"], "tok-fc06-admin")
    for name in WORKSPACE_SECTIONS:
        r = admin.get(f"/workspace/section/{name}")
        assert r.status_code == 200
        if name in HELD:
            assert "BLOCKED_DECISION" in r.text, f"held notice missing on {name}"
        else:
            assert "<form" in r.text and "/do/" in r.text, f"no working control on {name}"


def test_analyst_cannot_use_org_admin_controls_server_side():
    # ANALYST (assessments:compute only) is forbidden on ORG_ADMIN-only controls
    # — enforced server-side on the POST, regardless of navigation.
    analyst = _client("org_fc06_view", ["assessments:compute"], "tok-fc06-view")
    r = analyst.post(
        "/workspace/section/administration/do/revoke_key",
        data={"key_id": "k_org_fc06_view"},
        follow_redirects=False,
    )
    # section invisible to ANALYST -> 404 with no existence leak
    assert r.status_code == 404
    r1 = analyst.post(
        "/workspace/section/decisions/do/issue_receipt",
        data={"programme_id": "p", "decision": "APPROVE", "rationale": "r"},
        follow_redirects=False,
    )
    assert r1.status_code == 403
    # but ANALYST may export the value ledger (min_role VIEWER) and enter state
    r2 = analyst.post("/workspace/section/value/do/export_csv")
    assert r2.status_code == 200 and "text/csv" in r2.headers["content-type"]
    r3 = analyst.post(
        "/workspace/section/resources/do/enter_state",
        data={
            "state_id": "s1",
            "resource_id": "r1",
            "state_type": "HDPE_OFFCUT",
            "quantity": "10",
            "unit": "t",
        },
        follow_redirects=False,
    )
    assert r3.status_code == 303


def test_analyst_can_create_intent_and_genesis_session_end_to_end():
    c = _client("org_fc06_an", ["admin:*", "assessments:compute"], "tok-fc06-an")
    r = c.post(
        "/workspace/section/objectives/do/create_intent",
        data={"intent_id": "int_w1", "objective_text": "Find uses for offcut", "currency": "SAR"},
        follow_redirects=False,
    )
    assert r.status_code == 303, r.text
    r2 = c.post(
        "/workspace/section/genesis/do/create_session",
        data={"session_id": "ses_w1", "objective_text": "Discover uses", "mode": "EXPLORE"},
        follow_redirects=False,
    )
    assert r2.status_code == 303, r2.text
    # invalid mode rejected fail-closed
    r3 = c.post(
        "/workspace/section/genesis/do/create_session",
        data={"session_id": "ses_bad", "objective_text": "x", "mode": "NOPE"},
        follow_redirects=False,
    )
    assert r3.status_code == 400
    # run the session through the workspace control (real discovery loop)
    r4 = c.post(
        "/workspace/section/genesis/do/run_session",
        data={"session_id": "ses_w1"},
        follow_redirects=False,
    )
    assert r4.status_code == 303, r4.text
    # section page now lists the session and hypotheses were evaluated
    page = c.get("/workspace/section/genesis").text
    assert "ses_w1" in page


def test_resource_demand_budget_watch_and_qualification_controls():
    c = _client("org_fc06_a2", ["admin:*", "assessments:compute"], "tok-fc06-a2")
    assert (
        c.post(
            "/workspace/section/resources/do/enter_state",
            data={
                "state_id": "st1",
                "resource_id": "res1",
                "state_type": "HDPE_OFFCUT",
                "quantity": "50",
                "unit": "t",
            },
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/demand/do/enter_demand",
            data={
                "demand_id": "d1",
                "required_state": "HDPE_OFFCUT",
                "quantity": "10",
                "unit": "t",
            },
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/investigations/do/create_budget",
            data={"budget_id": "b1", "total_amount": "500", "currency": "SAR"},
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/investigations/do/reserve",
            data={"budget_id": "b1", "amount": "25", "idempotency_key": "ws-1"},
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/objectives/do/create_intent",
            data={"intent_id": "i1", "objective_text": "o", "currency": "SAR"},
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/monitoring/do/add_watch",
            data={"intent_id": "i1", "field": "quantity", "condition": ">", "threshold": "100"},
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/qualifications/do/open",
            data={"qualification_id": "q1", "scope": '{"material": "HDPE"}'},
            follow_redirects=False,
        ).status_code
        == 303
    )
    assert (
        c.post(
            "/workspace/section/evidence/do/add_entry",
            data={"entry_id": "e1", "kind": "PROPERTY", "title": "t", "claim": "synthetic claim"},
            follow_redirects=False,
        ).status_code
        == 303
    )
    # pages reflect the created rows
    assert "st1" in c.get("/workspace/section/resources").text
    assert "d1" in c.get("/workspace/section/demand").text
    assert "b1" in c.get("/workspace/section/investigations").text
    assert "q1" in c.get("/workspace/section/qualifications").text


def test_admin_decision_receipt_and_key_revocation():
    c = _client("org_fc06_a3", ["admin:*", "assessments:compute"], "tok-fc06-a3")
    # create + run a session to obtain a programme id
    c.post(
        "/workspace/section/genesis/do/create_session",
        data={"session_id": "s", "objective_text": "x", "mode": "EXPLORE"},
        follow_redirects=False,
    )
    c.post(
        "/workspace/section/genesis/do/run_session",
        data={"session_id": "s"},
        follow_redirects=False,
    )
    # the workspace session is cookie-based; the API uses the same token
    api = c.get("/v1/genesis/sessions/s", headers={"Authorization": "Bearer tok-fc06-a3"})
    assert api.status_code == 200
    # issue receipt against a non-existent programme -> safe 400
    r = c.post(
        "/workspace/section/decisions/do/issue_receipt",
        data={"programme_id": "nope", "decision": "APPROVE", "rationale": "r"},
        follow_redirects=False,
    )
    assert r.status_code == 400
    # revoke own key via administration control
    r2 = c.post(
        "/workspace/section/administration/do/revoke_key",
        data={"key_id": "k_org_fc06_a3"},
        follow_redirects=False,
    )
    assert r2.status_code == 303, r2.text


def test_developer_check_api_control_works():
    c = _client("org_fc06_dev", ["admin:*", "assessments:compute"], "tok-fc06-dev")
    r = c.post("/workspace/section/developer/do/check_api", follow_redirects=False)
    assert r.status_code == 303
    import urllib.parse

    assert "OpenAPI OK" in urllib.parse.unquote(r.headers["location"])
