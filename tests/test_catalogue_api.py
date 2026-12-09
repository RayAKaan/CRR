"""Acceptance for the optional synthetic catalogue against supported databases."""

from datetime import UTC, datetime
from hashlib import sha256

from fastapi.testclient import TestClient
from test_capability_api import CAPABILITY
from test_reservation_api import auth, reservation_fixture

from crr.api import create_app
from crr.demand_model import Demand
from crr.models import Actor, APIKey, Organization

BASE = "/v1/catalogue"
MATERIAL = {
    "kind": "material",
    "specification": {"family": "Synthetic", "material_class": "HDPE", "form": "offcut"},
}
QUALITY = {
    "kind": "quality",
    "specification": {
        "grade": "synthetic-clean",
        "evidence_requirements": ["synthetic-observation"],
    },
}
BINDING = {"material": {"id": "hdpe", "revision": 1}, "quality": {"id": "grade", "revision": 1}}
SCOPES = [
    "catalogue:read",
    "catalogue:write",
    "resources:read",
    "resources:write",
    "demands:read",
    "demands:write",
    "capabilities:read",
    "capabilities:write",
]


def catalogue_fixture(engine=None):
    legacy, token, engine = reservation_fixture(engine=engine)
    factory = legacy.app.state.session_factory
    now = datetime.now(UTC)
    with factory.begin() as session:
        session.get(APIKey, "key_buyer").scopes = SCOPES
        session.get(Demand, "dem_a").status = "ACTIVE"
        session.add(
            Organization(id="foreign", name="Synthetic tenant", status="ACTIVE", created_at=now)
        )
        session.flush()
        session.add(
            Actor(
                id="act_foreign",
                organization_id="foreign",
                name="Synthetic",
                role="ORG_ADMIN",
                active=True,
                created_at=now,
            )
        )
        session.flush()
        session.add_all(
            [
                APIKey(
                    id=key_id,
                    organization_id=tenant,
                    actor_id=actor_id,
                    secret_hash=sha256(value.encode()).hexdigest(),
                    scopes=scopes,
                    revoked=False,
                    created_at=now,
                )
                for key_id, tenant, actor_id, value, scopes in [
                    ("foreign_key", "foreign", "act_foreign", "foreign-token", SCOPES),
                    (
                        "catalogue_only",
                        "org_a",
                        "act_seller",
                        "catalogue-token",
                        ["catalogue:read", "catalogue:write"],
                    ),
                ]
            ]
        )
    return (
        TestClient(create_app(factory, catalogue_development_tenant="org_a")),
        legacy,
        token,
        engine,
    )


def exercise_catalogue(engine=None):
    client, legacy, token, _ = catalogue_fixture(engine)
    headers = auth(token)
    source = {"id": "rst_a", "revision": 1}
    demand = {"id": "dem_a", "revision": 1}
    comparison = {"source": source, "demand": demand}

    assert (
        legacy.put(f"{BASE}/definitions/hdpe/1", json=MATERIAL, headers=headers).status_code == 404
    )
    assert (
        client.post(f"{BASE}/compare", json=comparison, headers=auth("foreign-token")).status_code
        == 404
    )
    assert (
        client.post(f"{BASE}/compare", json=comparison, headers=auth("catalogue-token")).status_code
        == 403
    )
    unknown = client.post(f"{BASE}/compare", json=comparison, headers=headers)
    assert unknown.status_code == 200, unknown.text
    assert unknown.json()["data"]["outcome"] == "UNKNOWN"
    assert "catalogue" not in legacy.get("/v1/demands/dem_a", headers=headers).json()["data"]

    for definition_id, definition in [("hdpe", MATERIAL), ("grade", QUALITY)]:
        uri = f"{BASE}/definitions/{definition_id}/1"
        created = client.put(uri, json=definition, headers=headers)
        assert created.status_code == 201, created.text
        assert client.put(uri, json=definition, headers=headers).status_code == 200

    different = MATERIAL | {"specification": MATERIAL["specification"] | {"form": "pellet"}}
    assert (
        client.put(f"{BASE}/definitions/hdpe/1", json=different, headers=headers).status_code == 409
    )
    assert (
        client.put(f"{BASE}/definitions/hdpe/2", json=different, headers=headers).status_code == 201
    )
    initial = client.get(f"{BASE}/definitions/material/hdpe/1", headers=headers).json()["data"]
    assert initial["specification"]["form"] == "offcut"

    source_path = f"{BASE}/bindings/resource-state/rst_a/1"
    demand_path = f"{BASE}/bindings/demand/dem_a/1"
    wrong_type = BINDING | {"material": BINDING["quality"]}
    assert client.put(source_path, json=wrong_type, headers=headers).status_code == 404
    assert client.put(source_path, json=BINDING, headers=auth("catalogue-token")).status_code == 403
    assert client.put(source_path, json=BINDING, headers=headers).status_code == 201
    assert client.put(demand_path, json=BINDING, headers=headers).status_code == 201
    assert client.put(demand_path, json=BINDING, headers=headers).status_code == 200
    match = client.post(f"{BASE}/compare", json=comparison, headers=headers).json()["data"]
    assert (match["outcome"], match["qualification"]) == ("MATCH", "UNKNOWN")

    capability = legacy.post(
        "/v1/capabilities",
        json=CAPABILITY | {"location_id": "loc_a"},
        headers=auth(token, "catalogue-capability"),
    )
    assert capability.status_code == 201, capability.text
    capability_id = capability.json()["data"]["id"]
    capability_path = f"{BASE}/bindings/capability/{capability_id}/1"
    assert (
        client.put(
            capability_path, json={"material": BINDING["material"]}, headers=headers
        ).status_code
        == 201
    )
    result = client.post(
        f"{BASE}/compare",
        json=comparison | {"capability": {"id": capability_id, "revision": 1}},
        headers=headers,
    ).json()["data"]
    assert {"target_kind": "capability", "reason": "QUALITY_UNSPECIFIED"} in result["reasons"]
    assert result["outcome"] == "UNKNOWN"

    capability_revision = legacy.patch(
        f"/v1/capabilities/{capability_id}",
        json={"status": "ACTIVE"},
        headers=auth(token, "catalogue-capability-patch") | {"If-Match": '"version-1"'},
    )
    assert capability_revision.status_code == 200, capability_revision.text
    bound = client.put(
        f"{BASE}/bindings/capability/{capability_id}/2", json=BINDING, headers=headers
    )
    assert bound.status_code == 201, bound.text
    match = client.post(
        f"{BASE}/compare",
        json=comparison | {"capability": {"id": capability_id, "revision": 2}},
        headers=headers,
    ).json()["data"]
    assert (match["outcome"], match["qualification"]) == ("MATCH", "UNKNOWN")

    revised = legacy.patch(
        "/v1/demands/dem_a",
        json={"status": "PAUSED"},
        headers=auth(token, "catalogue-demand-patch") | {"If-Match": '"version-1"'},
    )
    assert revised.status_code == 200, revised.text
    assert client.get(demand_path, headers=headers).json()["data"]["material"]["revision"] == 1
    assert (
        client.post(f"{BASE}/compare", json=comparison, headers=headers).json()["data"]["outcome"]
        == "UNKNOWN"
    )
    new_binding = BINDING | {"material": {"id": "hdpe", "revision": 2}}
    assert (
        client.put(f"{BASE}/bindings/demand/dem_a/2", json=new_binding, headers=headers).status_code
        == 201
    )
    mismatch = client.post(
        f"{BASE}/compare",
        json=comparison | {"demand": {"id": "dem_a", "revision": 2}},
        headers=headers,
    ).json()["data"]
    assert mismatch["outcome"] == "MISMATCH"
    assert mismatch["qualification"] == "UNKNOWN"

    input_leg = {
        "material": BINDING["material"],
        "quantity": {"value": "10000", "unit": "kg", "unit_registry_version": "CRR-UNITS-0.1"},
    }
    expected_leg = {
        "material": new_binding["material"],
        "quantity": input_leg["quantity"] | {"value": "8000"},
    }
    basis = client.post(
        f"{BASE}/transformation-basis",
        json={"inputs": [input_leg], "expected_outputs": [expected_leg]},
        headers=headers,
    )
    assert basis.status_code == 200, basis.text
    data = basis.json()["data"]
    assert data["inputs"] == [input_leg] and data["expected_outputs"] == [expected_leg]
    assert data["actual_outputs"] is None and data["outcome"] == "UNKNOWN"


def test_synthetic_catalogue_contract_on_sqlite():
    exercise_catalogue()
