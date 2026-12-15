"""R05 - application-triggered monitoring reassessment (resource transition)."""

import hashlib
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Location, Organization, Resource, ResourceState

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
TOKEN = "crr_r05_token"


def _client():
    import crr.cloud_durable  # noqa: F401
    import crr.genesis_model  # noqa: F401
    import crr.intelligence_model  # noqa: F401

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as s:
        for org in ("org_a", "org_b"):
            s.add(Organization(id=org, name=org, status="ACTIVE", created_at=NOW))
            s.add(
                Actor(
                    id=f"act_{org}",
                    organization_id=org,
                    name="A",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            s.add(
                APIKey(
                    id=f"key_{org}",
                    organization_id=org,
                    actor_id=f"act_{org}",
                    secret_hash=hashlib.sha256(f"{TOKEN}-{org}".encode()).hexdigest(),
                    scopes=["admin:*"],
                    revoked=False,
                    created_at=NOW,
                )
            )
        s.add(
            Location(
                id="loc_a", organization_id="org_a", name="Yard", provenance={}, created_at=NOW
            )
        )
        s.add(
            Resource(
                id="res_1",
                organization_id="org_a",
                resource_type="HDPE",
                version=1,
                created_by="act_org_a",
                provenance={},
                created_at=NOW,
            )
        )
        s.add(
            ResourceState(
                id="rst_1",
                organization_id="org_a",
                resource_id="res_1",
                resource_version=1,
                state_type="HDPE_OFFCUT",
                quantity_value="100.000",
                unit="t",
                unit_registry_version="CRR-UNITS-0.1",
                location_id="loc_a",
                effective_at=NOW,
                recorded_at=NOW,
                created_by="act_org_a",
                provenance={"source": "t"},
                quality={},
                physical_properties={},
                predecessor_state_ids=[],
            )
        )
    return TestClient(create_app(session_factory=factory)), factory


def _create_intent(client, org, intent_id, dependency):
    r = client.post(
        "/v1/genesis/intents",
        headers={"Authorization": f"Bearer {TOKEN}-{org}"},
        json={
            "id": intent_id,
            "objective_text": "monitor",
            "scope": {
                "watches": [
                    {
                        "id": f"w-{intent_id}",
                        "intent_id": intent_id,
                        "dependency_id": dependency,
                        "field": "quantity",
                        "condition": "CHANGED",
                    }
                ]
            },
        },
    )
    assert r.status_code == 200, r.text


def _transition(client, org):
    r = client.post(
        "/v1/resource-states/rst_1/transitions",
        headers={
            "Authorization": f"Bearer {TOKEN}-{org}",
            "If-Match": '"version-1"',
            "Idempotency-Key": f"tr-{org}-{datetime.now(UTC).timestamp()}",
        },
        json={
            "kind": "CORRECTION",
            "reason": "recount",
            "occurred_at": NOW.isoformat(),
            "state_type": "HDPE_OFFCUT",
            "quantity": {"value": "90.000", "unit": "t", "unit_registry_version": "CRR-UNITS-0.1"},
            "location_id": "loc_a",
            "provenance": {"source": "t"},
        },
    )
    return r


def test_resource_change_schedules_reassessment_for_watchers_only():
    client, factory = _client()
    _create_intent(client, "org_a", "int_a", "res_1")  # watches res_1 (same tenant)
    _create_intent(client, "org_b", "int_b", "res_1")  # watches res_1 (other tenant)
    _create_intent(client, "org_a", "int_c", "res_other")  # unrelated dependency

    r = _transition(client, "org_a")
    assert r.status_code == 201, r.text

    with factory() as s:
        from crr.cloud_durable import CloudJobRow

        jobs = s.scalars(select(CloudJobRow)).all()
        assert len(jobs) == 1, [(j.id, j.organization_id) for j in jobs]
        job = jobs[0]
        assert job.kind == "MONITORING_REASSESSMENT"
        assert job.organization_id == "org_a"
        assert job.payload["intent_id"] == "int_a"


def test_reassessment_executes_and_preserves_history():
    client, factory = _client()
    _create_intent(client, "org_a", "int_a", "res_1")
    _transition(client, "org_a")

    with factory() as s:
        from crr.cloud_durable import CloudJobRow, dispatch

        job = s.scalars(select(CloudJobRow)).first()
        payload = job.payload
    result = dispatch("MONITORING_REASSESSMENT", payload)
    assert result["intent_id"] == "int_a"
    assert any(t["watch_id"] == "w-int_a" for t in result["triggered"])  # quantity changed
    assert result["new_assessment"]["attributed_to_change"].startswith("chg_res_1")
    assert "previous_assessment" in result
