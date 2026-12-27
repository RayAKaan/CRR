"""Discovery uses synthetic knowledge only, without buyer, route or AI prerequisites."""

import json
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization

EXAMPLE = Path(__file__).resolve().parents[1] / "docs/examples/application-discovery.json"


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    app = create_app(factory, catalogue_development_tenant="demo")
    Base.metadata.create_all(engine)
    now = datetime(2026, 1, 1, tzinfo=UTC)
    with factory.begin() as db:
        for org in ("demo", "other"):
            db.add(Organization(id=org, name=org, status="ACTIVE", created_at=now))
            db.add(
                Actor(
                    id=org,
                    organization_id=org,
                    name=org,
                    role="ORG_ADMIN",
                    active=True,
                    created_at=now,
                )
            )
        for key, org, scopes in [
            ("editor", "demo", ["knowledge:read", "knowledge:write"]),
            ("reader", "demo", ["knowledge:read"]),
            ("writer", "demo", ["knowledge:write"]),
            ("other", "other", ["knowledge:read", "knowledge:write"]),
        ]:
            db.add(
                APIKey(
                    id=key,
                    organization_id=org,
                    actor_id=org,
                    secret_hash=sha256(key.encode()).hexdigest(),
                    scopes=scopes,
                    revoked=False,
                    created_at=now,
                )
            )
    with TestClient(app) as client:
        yield client
    engine.dispose()


def add(client, row, key="editor"):
    response = client.post(
        "/v1/knowledge/entries", json=row, headers={"Authorization": f"Bearer {key}"}
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]["record_id"]


def explore(client, material, key="reader"):
    return client.get(
        f"/v1/knowledge/materials/{material}/applications",
        headers={"Authorization": f"Bearer {key}"},
    )


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_actual_example_without_demand(client):
    material, carbon, roast, straw = [add(client, row) for row in example()]
    data = explore(client, material).json()["data"]
    assert data == explore(client, material).json()["data"]
    assert data["authorization"] == "NONE" and data["synthetic"]
    assert not data["authoritative_usable"] and data["human_review_required"]
    assert data["material"]["revision"] == 1
    results = {r["application"]["record_id"]: r for r in data["results"]}
    assert set(results) == {carbon, roast, straw}
    assert results[carbon]["status"] == "INVESTIGATE"
    assert results[carbon]["processing_steps"] == ["carbon processing"]
    assert "Batch moisture report" in results[carbon]["evidence_needed"]
    assert results[roast]["status"] == "MISSING_INPUT"
    assert results[roast]["missing_fields"] == ["material_condition"]
    assert results[straw]["status"] == "CONFLICT"
    assert {c["field"] for c in results[straw]["conflicts"]} == {"subfamily", "physical_form"}


def test_tenant_and_scope_isolation(client):
    source, app, *_ = example()
    material = add(client, source)
    foreign = add(client, source, "other")
    add(client, app, "other")
    assert explore(client, material).json()["data"]["results"] == []
    assert explore(client, foreign).status_code == 404
    assert explore(client, material, "writer").status_code == 403
    assert explore(client, foreign, "other").status_code == 403
    assert explore(client, add(client, app)).status_code == 404


def test_latest_revision_only_even_when_withdrawn_or_reclassified(client):
    source, app, *_ = example()
    material = add(client, source)
    add(client, app)
    latest = add(client, app)
    (result,) = explore(client, material).json()["data"]["results"]
    assert result["application"]["record_id"] == latest
    assert result["application"]["revision"] == 2
    add(client, {**app, "state": "REJECTED"})
    add(client, {**app, "entry_id": "different", "family": "metal"})
    assert explore(client, material).json()["data"]["results"] == []
    add(client, {**source, "state": "UNDER_REVIEW"})
    assert explore(client, material).status_code == 404


def test_unrecognized_or_over_limit_profiles_disclosed(client, monkeypatch):
    monkeypatch.setattr("crr.application_discovery.MAX_PROFILES", 2)
    material, app, *_ = example()
    ref = add(client, material)
    add(client, {**app, "entry_id": "a", "content": {}})
    app["content"]["discovery_v1"]["approved"] = True
    add(client, {**app, "entry_id": "b"})
    add(client, {**app, "entry_id": "c"})
    data = explore(client, ref).json()["data"]
    assert data["results"] == []
    assert data["coverage"] == {
        "family": material["family"],
        "scanned": 2,
        "skipped_missing_or_invalid_profile": 2,
        "truncated": True,
    }


def test_grade_screen_uses_declared_material_not_title(client):
    material = add(
        client,
        {
            "kind": "MATERIAL",
            "entry_id": "scrap",
            "title": "Grade B scrap",
            "family": "metal",
            "subfamily": "aluminium",
            "grade": "A",
        },
    )
    add(
        client,
        {
            "kind": "APPLICATION",
            "entry_id": "metal-intake",
            "family": "metal",
            "content": {
                "discovery_v1": {
                    "subfamily": "aluminium",
                    "grade": "B",
                    "processing_steps": [],
                    "evidence_needed": ["Lot assay"],
                }
            },
        },
    )
    (result,) = explore(client, material).json()["data"]["results"]
    assert result["status"] == "CONFLICT"
    assert result["conflicts"] == [{"field": "grade", "required": "B", "declared": "A"}]


def resource_examples():
    path = EXAMPLE.parents[2] / "src/crr/data/resource_examples.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_two_way_paths_and_revision_scope(client, monkeypatch):
    from crr import knowledge_api

    today = datetime(2026, 12, 26, tzinfo=UTC)
    monkeypatch.setattr(knowledge_api, "_now", lambda: today)
    rows = resource_examples()
    mat, app, other = rows[:3]
    mid, aid, oid = [add(client, row) for row in rows[:3]]

    def get(ref, key="reader"):
        return client.get(
            "/v1/knowledge/resource-paths/" + ref, headers={"Authorization": f"Bearer {key}"}
        )

    forward = get(mid).json()["data"]
    assert forward["authorization"] == "NONE" and not forward["authoritative_usable"]
    reverse = get(aid).json()["data"]
    assert reverse["results"][0] == forward["results"][0]
    assert reverse["results"][1]["material"]["record_id"] == oid
    assert reverse["results"][1]["missing"] == ["moisture"]
    assert get(aid, "other").status_code == 403
    assert get(aid, "writer").status_code == 403
    assert get("unknown").status_code == 404
    monkeypatch.setattr(knowledge_api, "_now", lambda: datetime(2028, 1, 1, tzinfo=UTC))
    assert get(mid).status_code == 404
    monkeypatch.setattr(knowledge_api, "_now", lambda: today)
    add(client, {**app, "content": {}})
    assert get(aid).status_code == 404
    assert not get(mid).json()["data"]["results"]


def test_bad_profile_denied(client):
    row = resource_examples()[0]
    row["content"]["resource_v1"]["reports"][0]["batch"] = "other"
    response = client.post(
        "/v1/knowledge/entries", json=row, headers={"Authorization": "Bearer editor"}
    )
    assert response.status_code == 422
