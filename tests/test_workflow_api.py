"""MD012 CP14-CP17/CP67: opportunity freshness revalidation and workflow graph.

Synthetic only. The revalidation endpoint must recompute server-side and never
trust the stored or client-supplied route as authoritative.
"""

from datetime import UTC, datetime

from sqlalchemy import update
from test_opportunity_api import (
    auth,
    make_client,
    opportunity_payload,
    route_provenance,
    seed_direct,
)

from crr.demand_model import Demand

NOW = datetime.now(UTC).replace(microsecond=0)
SCOPES = ["routes:compute", "opportunities:write", "opportunities:read"]


def _make_opportunity(client, token, engine, org_id="org_a"):
    candidate, fingerprint = route_provenance(client, token, org_id)
    payload = opportunity_payload(candidate, fingerprint, org_id)
    created = client.post(
        "/v1/opportunities",
        json=payload,
        headers=auth(token) | {"Idempotency-Key": f"wf-{org_id}"},
    )
    assert created.status_code == 201, created.text
    return created.json()["data"]["id"]


def test_revalidate_fresh_opportunity():
    client, token, engine = make_client(scopes=SCOPES)
    seed_direct(engine)
    opp_id = _make_opportunity(client, token, engine)
    response = client.post(f"/v1/opportunities/{opp_id}/revalidate", headers=auth(token))
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["verdict"] == "FRESH"
    assert data["reasons"] == []
    assert data["recomputed"]["candidate_present"] is True
    assert data["recomputed"]["candidate_status"] == "FEASIBLE"
    assert data["advisory"]
    # read-only: opportunity unchanged
    fetched = client.get(f"/v1/opportunities/{opp_id}", headers=auth(token))
    assert fetched.json()["data"]["status"] == "OPEN"


def test_revalidate_detects_stale_demand_version():
    client, token, engine = make_client(scopes=SCOPES)
    seed_direct(engine)
    opp_id = _make_opportunity(client, token, engine)
    with engine.begin() as connection:
        connection.execute(update(Demand).where(Demand.id == "dem_org_a").values(version=2))
    response = client.post(f"/v1/opportunities/{opp_id}/revalidate", headers=auth(token))
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["verdict"] == "STALE"
    assert any("DEMAND_VERSION_CHANGED" in r for r in data["reasons"])


def test_revalidate_detects_inactive_demand():
    client, token, engine = make_client(scopes=SCOPES)
    seed_direct(engine)
    opp_id = _make_opportunity(client, token, engine)
    with engine.begin() as connection:
        connection.execute(
            update(Demand).where(Demand.id == "dem_org_a").values(status="CANCELLED")
        )
    response = client.post(f"/v1/opportunities/{opp_id}/revalidate", headers=auth(token))
    data = response.json()["data"]
    assert data["verdict"] == "STALE"
    assert any("DEMAND_NOT_ACTIVE" in r for r in data["reasons"])
    assert data["recomputed"]["candidate_present"] is False  # ACTIVE-only demand scan


def test_revalidate_tenant_isolation_and_scope():
    client, token, engine = make_client(scopes=SCOPES)
    seed_direct(engine)
    opp_id = _make_opportunity(client, token, engine)
    # second tenant cannot see it
    client2, token2, engine2 = make_client(scopes=SCOPES)
    seed_direct(engine2, "org_b")
    hidden = client2.post(f"/v1/opportunities/{opp_id}/revalidate", headers=auth(token2))
    assert hidden.status_code == 404
    # missing scope denied
    client3, token3, _ = make_client(scopes=["opportunities:read"])
    denied = client3.post(f"/v1/opportunities/{opp_id}/revalidate", headers=auth(token3))
    assert denied.status_code in (401, 403, 404)
    missing = client.post("/v1/opportunities/opp_nope/revalidate", headers=auth(token))
    assert missing.status_code == 404


def test_workflow_graph_links_and_tenant_isolation():
    client, token, engine = make_client(
        scopes=SCOPES + ["offers:write", "offers:read", "agreements:write", "agreements:read"]
    )
    seed_direct(engine)
    opp_id = _make_opportunity(client, token, engine)
    workflow = client.get(f"/v1/opportunities/{opp_id}/workflow", headers=auth(token))
    assert workflow.status_code == 200, workflow.text
    data = workflow.json()["data"]
    assert data["opportunity"]["id"] == opp_id
    assert data["offers"] == [] and data["agreements"] == []
    assert data["lifecycle_distinction"]["verified"] == "verification determinations"
    # cross-tenant: not visible
    client2, token2, engine2 = make_client(scopes=SCOPES)
    seed_direct(engine2, "org_b")
    hidden = client2.get(f"/v1/opportunities/{opp_id}/workflow", headers=auth(token2))
    assert hidden.status_code == 404


def test_base_api_surface_still_additive():
    import json
    from pathlib import Path

    from crr.api import create_app

    base = json.loads((Path(__file__).parent / "base_api_paths.json").read_text())
    current = {p: sorted(create_app().openapi()["paths"][p].keys()) for p in base}
    for path, methods in base.items():
        assert path in current
        for method in methods:
            assert method in current[path]
    spec = create_app().openapi()
    assert "/v1/opportunities/{opportunity_id}/revalidate" in spec["paths"]
    assert "/v1/opportunities/{opportunity_id}/workflow" in spec["paths"]
