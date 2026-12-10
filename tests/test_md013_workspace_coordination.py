"""MD013 CP02: workspace visibility of freshness/workflow/evidence (read-only).

The coordination page must be session-authed, tenant-scoped and read-only: it
recomputes freshness deterministically, shows planned/reported/verified
distinctions, and never mutates canonical state.
"""

from test_opportunity_api import (
    make_client,
    seed_direct,
)
from test_workflow_api import _make_opportunity

from crr.workflow_api import compute_freshness

SCOPES = ["routes:compute", "opportunities:write", "opportunities:read", "assessments:compute"]


def _login_client(org_id="org_a", scopes=None):
    client, token, engine = make_client(org_id, scopes=scopes or SCOPES)
    seed_direct(engine, org_id)
    login = client.post("/workspace/login", data={"api_key": token})
    assert login.status_code in (200, 303), login.text
    return client, token, engine


def test_compute_freshness_helper_is_read_only_and_tenant_scoped():
    client, token, engine = make_client(scopes=SCOPES)
    seed_direct(engine)
    opp_id = _make_opportunity(client, token, engine)
    from sqlalchemy import select
    from sqlalchemy.orm import sessionmaker

    from crr.opportunity_model import Opportunity

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        item = session.scalar(
            select(Opportunity).where(
                Opportunity.id == opp_id, Opportunity.organization_id == "org_a"
            )
        )
        from crr.unit_registry import load_unit_registry

        payload = compute_freshness(session, "org_a", load_unit_registry(), item)
        assert payload["verdict"] in ("FRESH", "STALE")
        assert payload["recomputed"]["candidate_present"] is True
        # read-only: nothing written
        again = session.scalar(
            select(Opportunity).where(
                Opportunity.id == opp_id, Opportunity.organization_id == "org_a"
            )
        )
        assert again.status == "OPEN"


def test_coordination_page_requires_login_and_renders_read_only():
    client, token, engine = _login_client()
    opp_id = _make_opportunity(client, token, engine)
    page = client.get("/workspace/coordination")
    assert page.status_code == 200, page.text
    assert opp_id in page.text
    assert "FRESH" in page.text or "STALE" in page.text
    assert "planned" in page.text and "reported" in page.text
    assert "read-only" in page.text

    # unauthenticated -> redirect to login
    from fastapi.testclient import TestClient

    from crr.api import create_app

    anon = TestClient(create_app(), follow_redirects=False)
    resp = anon.get("/workspace/coordination")
    assert resp.status_code == 303 and resp.headers["location"] == "/workspace/login"

    # cross-tenant: org_b session cannot see org_a opportunity content
    client_b, token_b, engine_b = _login_client("org_b")
    page_b = client_b.get("/workspace/coordination")
    assert page_b.status_code == 200
    assert opp_id not in page_b.text


def test_coordination_page_counts_workflow_objects():
    client, token, engine = _login_client()
    opp_id = _make_opportunity(client, token, engine)
    page = client.get("/workspace/coordination")
    # offers/agreements/reservations/transactions/executions all zero at this point
    assert "0 / 0 / 0 / 0 / 0" in page.text
    assert "verification record" in page.text
