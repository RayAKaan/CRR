"""Synthetic Phase 6 acceptance fixture using actual v1 execution reports."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import select
from test_reservation_api import auth, create_scheduled_transaction, reservation_fixture

from crr.api import create_app
from crr.models import Actor, APIKey, Organization, OutboxEvent, ResourceState

BASE = "/v1/synthetic-verification/records"
REVIEWER = "fixture-verifier"
CLAIMANT_SCOPES = [
    "evidence:submit",
    "claims:submit",
    "verification:determine",
    "verification:read",
]
REVIEWER_SCOPES = [
    "executions:read",
    "verification:read",
    "evidence:admit",
    "evidence:read",
    "verification:determine",
    "verification:reconcile",
]


def verification_fixture(engine=None):
    legacy, token, engine = reservation_fixture(engine=engine)
    factory = legacy.app.state.session_factory
    now = datetime.now(UTC)
    with factory.begin() as session:
        buyer = session.get(APIKey, "key_buyer")
        buyer.scopes = [*buyer.scopes, *CLAIMANT_SCOPES]
        session.add(Organization(id="foreign", name="Synthetic", status="ACTIVE", created_at=now))
        session.flush()
        session.add_all(
            [
                Actor(
                    id="act_reviewer",
                    organization_id="org_a",
                    name="Synthetic reviewer",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=now,
                ),
                Actor(
                    id="act_foreign",
                    organization_id="foreign",
                    name="Synthetic outsider",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=now,
                ),
            ]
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
                    ("synthetic-review", "org_a", "act_reviewer", REVIEWER, REVIEWER_SCOPES),
                    (
                        "synthetic-no-private",
                        "org_a",
                        "act_seller",
                        "metadata-reader",
                        ["executions:read", "verification:read"],
                    ),
                    ("synthetic-foreign", "foreign", "act_foreign", "foreign-token", ["admin:*"]),
                ]
            ]
        )
    transaction_id = create_scheduled_transaction(legacy, token, "verification-fixture")
    created = legacy.post(
        "/v1/executions",
        json={"transaction_id": transaction_id},
        headers=auth(token, "verification-create"),
    )
    assert created.status_code == 201, created.text
    execution_path = f"/v1/executions/{created.json()['data']['id']}"
    planned = legacy.post(
        f"{execution_path}/operations/planned",
        json={"operation_type": "PICKUP", "planned_for": (now + timedelta(days=1)).isoformat()},
        headers=auth(token, "verification-plan") | {"If-Match": created.headers["ETag"]},
    )
    assert planned.status_code == 201, planned.text
    plan_id = planned.json()["data"]["operations"][0]["id"]
    reported = legacy.post(
        f"{execution_path}/operations/reported",
        json={
            "planned_operation_id": plan_id,
            "occurred_at": (now + timedelta(minutes=1)).isoformat(),
            "quantity_value": "4.000",
            "quantity_unit": "t",
            "unit_registry_version": "CRR-UNITS-0.1",
        },
        headers=auth(token, "verification-report") | {"If-Match": planned.headers["ETag"]},
    )
    assert reported.status_code == 201, reported.text
    report_id = reported.json()["data"]["operations"][-1]["id"]
    client = TestClient(
        create_app(
            factory,
            verification_development_tenant="org_a",
            synthetic_reviewers=frozenset({"act_reviewer", "act_buyer"}),
        )
    )
    return client, legacy, token, engine, execution_path, plan_id, report_id


def quantity(value, unit="kg"):
    return {"value": value, "unit": unit, "unit_registry_version": "CRR-UNITS-0.1"}


def admitted_claim(client, token, report_id):
    for record_id, content in [
        ("weight", "synthetic weight observation"),
        ("conflict", "synthetic alternative observation"),
    ]:
        exhibit = {
            "kind": "exhibit",
            "report_id": report_id,
            "synthetic_text": content,
            "source": "controlled fixture",
        }
        created = client.put(f"{BASE}/{record_id}/1", json=exhibit, headers=auth(token))
        assert created.status_code == 201, created.text
        assert created.json()["data"]["result"]["sha256"] == sha256(content.encode()).hexdigest()
        assert "synthetic_text" not in created.json()["data"]
        queued = {
            "kind": "admission",
            "exhibit": {"id": record_id, "revision": 1},
            "decision": "ADMITTED",
            "reason": "synthetic provenance checked",
        }
        admitted = client.put(f"{BASE}/{record_id}/1", json=queued, headers=auth(REVIEWER))
        assert admitted.status_code == 201, admitted.text
    claim = {
        "kind": "claim",
        "report_id": report_id,
        "quantity": quantity("3000"),
        "supporting": [{"id": "weight", "revision": 1}],
        "contradicting": [{"id": "conflict", "revision": 1}],
        "rationale": "partial quantity",
    }
    recorded = client.put(f"{BASE}/pickup/1", json=claim, headers=auth(token))
    assert recorded.status_code == 201, recorded.text
    return claim


def determination_body(claim_revision=1):
    return {
        "kind": "determination",
        "claim": {"id": "pickup", "revision": claim_revision},
        "verified": quantity("2001"),
        "rejected": quantity("100"),
        "disputed": quantity("250"),
        "rationale": "conflict retained",
    }


def exercise_verification(engine=None):
    client, legacy, token, engine, execution_path, plan_id, report_id = verification_fixture(engine)
    planned = {
        "kind": "exhibit",
        "report_id": plan_id,
        "synthetic_text": "fixture",
        "source": "test only",
    }
    assert legacy.put(f"{BASE}/planned/1", json=planned, headers=auth(token)).status_code == 404
    assert client.put(f"{BASE}/planned/1", json=planned, headers=auth(token)).status_code == 404
    claim = admitted_claim(client, token, report_id)

    rejected_exhibit = planned | {"report_id": report_id}
    assert (
        client.put(f"{BASE}/rejected/1", json=rejected_exhibit, headers=auth(token)).status_code
        == 201
    )
    admission = {
        "kind": "admission",
        "exhibit": {"id": "rejected", "revision": 1},
        "decision": "REJECTED",
        "reason": "fixture failed admission",
    }
    assert (
        client.put(f"{BASE}/rejected/1", json=admission, headers=auth(REVIEWER)).status_code == 201
    )
    refused_claim = claim | {"supporting": [{"id": "rejected", "revision": 1}]}
    assert (
        client.put(f"{BASE}/refused/1", json=refused_claim, headers=auth(token)).status_code == 422
    )

    exhibit_path = f"{BASE}/exhibit/weight/1"
    assert client.get(exhibit_path, headers=auth("foreign-token")).status_code == 404
    assert client.get(exhibit_path, headers=auth("metadata-reader")).status_code == 403
    disclosed = client.get(exhibit_path, headers=auth(REVIEWER))
    assert disclosed.json()["data"]["synthetic_text"] == "synthetic weight observation"

    body = determination_body()
    assert client.put(f"{BASE}/pickup/1", json=body, headers=auth(token)).status_code == 403
    missing_dispute = body | {"disputed": quantity("0")}
    assert (
        client.put(f"{BASE}/pickup/1", json=missing_dispute, headers=auth(REVIEWER)).status_code
        == 422
    )
    with localcontext() as context:
        context.prec = 2
        determined = client.put(f"{BASE}/pickup/1", json=body, headers=auth(REVIEWER))
    assert determined.status_code == 201, determined.text
    result = determined.json()["data"]["result"]
    assert result["outcome"] == "DISPUTED"
    assert Decimal(result["unresolved"]) == Decimal("0.649")
    replay = client.put(f"{BASE}/pickup/1", json=body, headers=auth(REVIEWER))
    assert replay.status_code == 200
    assert replay.json()["data"] == determined.json()["data"]

    reconciliation = {
        "kind": "reconciliation",
        "determination": {"id": "pickup", "revision": 1},
        "rationale": "exact remaining report slice",
    }
    reconciled = client.put(f"{BASE}/pickup/1", json=reconciliation, headers=auth(REVIEWER))
    assert reconciled.status_code == 201, reconciled.text
    assert Decimal(reconciled.json()["data"]["result"]["open_residual"]) == Decimal("1.899")

    claim_path = f"{BASE}/pickup/2"
    revised = client.put(
        claim_path,
        json=claim | {"rationale": "corrected claim wording", "contradicting": []},
        headers=auth(token),
    )
    assert revised.status_code == 201, revised.text
    assert revised.json()["data"]["previous_revision"] == 1
    assert (
        client.get(f"{BASE}/determination/pickup/1", headers=auth(REVIEWER)).json()["data"]["state"]
        == "HISTORICAL"
    )
    assert (
        client.put(f"{BASE}/pickup/2", json=reconciliation, headers=auth(REVIEWER)).status_code
        == 409
    )

    partial = client.put(
        f"{BASE}/pickup/2",
        json=determination_body(2) | {"disputed": quantity("0")},
        headers=auth(REVIEWER),
    )
    assert partial.status_code == 201, partial.text
    assert partial.json()["data"]["result"]["outcome"] == "PARTIAL"

    correction = legacy.post(
        f"{execution_path}/corrections",
        json={
            "original_operation_id": report_id,
            "occurred_at": datetime.now(UTC).isoformat(),
            "quantity_value": "3.900",
            "quantity_unit": "t",
            "unit_registry_version": "CRR-UNITS-0.1",
            "reason": "synthetic report correction",
        },
        headers=auth(token, "fixture-correction") | {"If-Match": '"version-3"'},
    )
    assert correction.status_code == 201, correction.text
    assert (
        client.get(f"{BASE}/claim/pickup/2", headers=auth(REVIEWER)).json()["data"]["state"]
        == "HISTORICAL"
    )
    assert (
        client.put(
            f"{BASE}/pickup/3", json=determination_body(2), headers=auth(REVIEWER)
        ).status_code
        == 409
    )
    corrected_report = correction.json()["data"]["operations"][-1]["id"]
    updated_exhibit = rejected_exhibit | {
        "report_id": corrected_report,
        "synthetic_text": "fixture corrected observation",
    }
    updated_admission = admission | {
        "exhibit": {"id": "weight", "revision": 2},
        "decision": "ADMITTED",
    }
    assert (
        client.put(f"{BASE}/weight/2", json=updated_exhibit, headers=auth(token)).status_code == 201
    )
    assert (
        client.put(f"{BASE}/weight/2", json=updated_admission, headers=auth(REVIEWER)).status_code
        == 201
    )
    corrected_claim = claim | {
        "report_id": corrected_report,
        "supporting": [{"id": "weight", "revision": 2}],
        "contradicting": [],
    }
    assert (
        client.put(f"{BASE}/pickup/3", json=corrected_claim, headers=auth(token)).status_code == 201
    )
    repaired = client.put(
        f"{BASE}/pickup/3",
        json=determination_body(3) | {"disputed": quantity("0")},
        headers=auth(REVIEWER),
    )
    assert repaired.status_code == 201, repaired.text
    assert repaired.json()["data"]["current"] is True
    assert Decimal(repaired.json()["data"]["result"]["reported"]) == Decimal("3.900")
    with engine.connect() as connection:
        assert connection.scalar(
            select(ResourceState.quantity_value).where(ResourceState.id == "rst_a")
        ) == Decimal("20.000")
        payloads = connection.scalars(
            select(OutboxEvent.payload).where(
                OutboxEvent.event_type.like("synthetic_verification.%")
            )
        ).all()
    assert len(payloads) == 15
    assert all("synthetic_text" not in payload for payload in payloads)


def test_synthetic_verification_contract_on_sqlite():
    exercise_verification()
