"""Synthetic integration checks against isolated, migrated PostgreSQL schemas."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from threading import Barrier, Event
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select, text, update
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from test_catalogue_api import (
    BASE,
    BINDING,
    MATERIAL,
    QUALITY,
    catalogue_fixture,
    exercise_catalogue,
)
from test_offer_api import offer_payload
from test_opportunity_api import opportunity_payload
from test_reservation_api import (
    auth,
    create_full_transaction_reservations,
    create_scheduled_transaction,
    payload,
    reservation_fixture,
)
from test_verification_api import (
    BASE as VERIFICATION_BASE,
)
from test_verification_api import (
    REVIEWER,
    admitted_claim,
    determination_body,
    exercise_verification,
    verification_fixture,
)
from test_verification_api import (
    quantity as verification_quantity,
)

from crr import transaction_api
from crr.api import create_app
from crr.catalogue_model import CatalogueBinding, CatalogueDefinition
from crr.demand_model import Demand
from crr.direct_quantity import BASIS_KEY, PROFILE
from crr.execution_operation_model import ExecutionOperation
from crr.models import APIKey, IdempotencyRecord, OutboxEvent, Resource, ResourceState
from crr.reservation_model import Reservation
from crr.transaction_model import Transaction
from crr.verification_model import VerificationRecord

pytestmark = pytest.mark.postgres


@pytest.fixture
def postgres_engine(monkeypatch):
    value = os.getenv("CRR_TEST_POSTGRES_URL")
    if not value:
        pytest.skip("requires CRR_TEST_POSTGRES_URL for isolated PostgreSQL tests")
    url = make_url(value)
    if (
        url.drivername != "postgresql+psycopg"
        or url.host not in {"localhost", "127.0.0.1", "::1"}
        or not url.database
        or not url.database.endswith("_test")
        or url.query
    ):
        pytest.fail("use an unadorned loopback PostgreSQL URL with a database ending in _test")
    schema = f"test_{uuid4().hex}"
    admin = create_engine(url)
    with admin.begin() as connection:
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
    scoped = url.update_query_dict(
        {"options": f"-csearch_path={schema} -cstatement_timeout=15000 -clock_timeout=10000"}
    )
    engine = create_engine(scoped, isolation_level="READ COMMITTED")
    try:
        config = Config("alembic.ini")
        # Alembic's ConfigParser interpolates percent escapes in URL query parameters.
        monkeypatch.setenv(
            "CRR_DATABASE_URL", scoped.render_as_string(hide_password=False).replace("%", "%%")
        )
        command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        admin.dispose()


def _parallel(app, *requests):
    barrier = Barrier(len(requests), timeout=10)

    def call(request):
        method, path, body, headers = request
        with TestClient(app) as client:
            barrier.wait()
            return client.request(method, path, json=body, headers=headers)

    with ThreadPoolExecutor(max_workers=len(requests)) as pool:
        futures = [pool.submit(call, request) for request in requests]
        return [future.result(timeout=25) for future in futures]


def _counts(engine):
    with engine.connect() as connection:
        return tuple(
            connection.scalar(select(func.count()).select_from(model))
            for model in (Reservation, IdempotencyRecord, OutboxEvent, Transaction)
        )


def _hold(token, key, body):
    return ("POST", "/v1/reservations", body, auth(token, key))


def test_canonical_intake_preserves_exact_amount_and_identity_across_materials(postgres_engine):
    samples = {
        "natural_hdpe_offcuts": "1234567890123456789012345.1234567890123",
        "sorted_aluminum_scrap": "20.000",
        "baled_cardboard": "0.000",
    }
    client, token, engine = reservation_fixture(engine=postgres_engine)

    for label, quantity in samples.items():
        provenance = {"source_type": "SYNTHETIC"}
        resource = client.post(
            "/v1/resources",
            json={"id": label, "resource_type": label, "provenance": provenance},
            headers=auth(token, f"resource-{label}"),
        )
        assert resource.status_code == 201, resource.text
        body = {
            "id": f"state-{label}",
            "resource_id": label,
            "state_type": label,
            "location_id": "loc_a",
            "effective_at": "2026-10-17T12:00:00Z",
            "quantity": {"value": quantity, "unit": "kg", "unit_registry_version": "CRR-UNITS-0.1"},
            "provenance": provenance,
        }
        headers = auth(token, f"intake-{label}")
        created = client.post("/v1/resource-states", json=body, headers=headers)
        repeated = client.post("/v1/resource-states", json=body, headers=headers)
        assert (created.status_code, repeated.status_code) == (201, 200)
        assert repeated.json()["data"]["id"] == body["id"]
        assert Decimal(repeated.json()["data"]["quantity"]["value"]) == Decimal(quantity)

    with engine.connect() as connection:
        for label, quantity in samples.items():
            state = connection.execute(
                select(
                    ResourceState.quantity_value,
                    ResourceState.resource_version,
                    ResourceState.created_by,
                    ResourceState.organization_id,
                ).where(ResourceState.resource_id == label)
            ).one()
            assert state == (Decimal(quantity), 1, "act_buyer", "org_a")
            assert (
                connection.scalar(
                    select(func.count())
                    .select_from(OutboxEvent)
                    .where(
                        OutboxEvent.aggregate_id == label,
                        OutboxEvent.event_type == "resource.state.created",
                    )
                )
                == 1
            )


def test_competing_initial_states_commit_one_head_and_one_event(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    resource_id = "res_uninitialized"
    provenance = {"source_type": "SYNTHETIC"}
    created = client.post(
        "/v1/resources",
        json={"id": resource_id, "resource_type": "CARDBOARD", "provenance": provenance},
        headers=auth(token, "empty-resource"),
    )
    assert created.status_code == 201, created.text
    body = {
        "resource_id": resource_id,
        "state_type": "CARDBOARD",
        "location_id": "loc_a",
        "effective_at": "2026-10-17T12:00:00Z",
        "quantity": {"value": "120.000", "unit": "kg", "unit_registry_version": "CRR-UNITS-0.1"},
        "provenance": provenance,
    }
    before = _counts(engine)
    responses = _parallel(
        client.app,
        ("POST", "/v1/resource-states", body | {"id": "rst_first"}, auth(token, "first")),
        ("POST", "/v1/resource-states", body | {"id": "rst_second"}, auth(token, "second")),
    )
    assert sorted(result.status_code for result in responses) == [201, 409]
    winner = next(result.json()["data"]["id"] for result in responses if result.status_code == 201)
    with engine.connect() as connection:
        states = connection.execute(
            select(
                ResourceState.id, ResourceState.resource_version, ResourceState.quantity_value
            ).where(ResourceState.resource_id == resource_id)
        ).all()
        head_version = connection.scalar(select(Resource.version).where(Resource.id == resource_id))
    assert states == [(winner, 1, Decimal("120.000"))]
    assert head_version == 1
    assert _counts(engine) == tuple(a + b for a, b in zip(before, (0, 1, 1, 0), strict=True))


def test_competing_holds_preserve_exact_bound(postgres_engine):
    client, token, engine = reservation_fixture("8.000", engine=postgres_engine)
    before = _counts(engine)
    with engine.connect() as connection:
        assert connection.scalar(text("SHOW transaction_isolation")) == "read committed"
    responses = _parallel(
        client.app, _hold(token, "first", payload()), _hold(token, "second", payload())
    )
    assert sorted(r.status_code for r in responses) == [201, 422]
    with engine.connect() as connection:
        assert connection.scalar(select(Reservation.quantity_value)) == Decimal("6.000")
    assert _counts(engine) == tuple(a + b for a, b in zip(before, (1, 1, 1, 0), strict=True))


def test_hold_and_release_preserve_serialized_balance(postgres_engine):
    client, token, engine = reservation_fixture("10.000", engine=postgres_engine)
    existing = client.post("/v1/reservations", json=payload("8.000"), headers=auth(token, "old"))
    assert existing.status_code == 201, existing.text
    reservation_id = existing.json()["data"]["id"]

    hold, release = _parallel(
        client.app,
        _hold(token, "new", payload()),
        (
            "PATCH",
            f"/v1/reservations/{reservation_id}",
            {"status": "RELEASED"},
            auth(token, "release") | {"If-Match": '"version-1"'},
        ),
    )
    assert release.status_code == 200, release.text
    assert hold.status_code in {201, 422}, hold.text
    with engine.connect() as connection:
        assert (
            connection.scalar(select(Reservation.status).where(Reservation.id == reservation_id))
            == "RELEASED"
        )
        active = connection.scalars(
            select(Reservation.quantity_value).where(Reservation.status == "ACTIVE")
        ).all()
    assert active == ([Decimal("6.000")] if hold.status_code == 201 else [])


@pytest.mark.parametrize(("same_payload", "other_status"), [(True, 200), (False, 409)])
def test_competing_idempotency_key(postgres_engine, same_payload, other_status):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    before = _counts(engine)
    first = payload()
    second = first if same_payload else {**first, "quantity_value": "5.000"}
    responses = _parallel(client.app, _hold(token, "same", first), _hold(token, "same", second))
    assert sorted(r.status_code for r in responses) == sorted([201, other_status])
    if same_payload:
        assert responses[0].json()["data"]["id"] == responses[1].json()["data"]["id"]
    else:
        conflict = next(r for r in responses if r.status_code == 409)
        assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert _counts(engine) == tuple(a + b for a, b in zip(before, (1, 1, 1, 0), strict=True))


def test_transaction_coverage_has_one_winner(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    holds = create_full_transaction_reservations(client, token)
    before = _counts(engine)
    body = {"agreement_id": "agr_a", "reservation_ids": holds}
    responses = _parallel(
        client.app,
        ("POST", "/v1/transactions", body, auth(token, "transaction-1")),
        ("POST", "/v1/transactions", body, auth(token, "transaction-2")),
    )
    assert sorted(r.status_code for r in responses) == [201, 409]
    assert _counts(engine) == tuple(a + b for a, b in zip(before, (0, 1, 1, 1), strict=True))


@pytest.mark.parametrize("contested_model", [Resource, Reservation], ids=["resource", "hold"])
def test_transaction_rechecks_expiry_after_lock_contention(
    postgres_engine, monkeypatch, contested_model
):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    holds = create_full_transaction_reservations(client, token)
    before = _counts(engine)
    with engine.connect() as connection:
        last_expiry = connection.scalar(select(func.max(Reservation.expires_at)))

    clock = datetime.now(UTC)

    class TransactionClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)

    monkeypatch.setattr(transaction_api, "datetime", TransactionClock)
    lock_requested = Event()
    contested_id = "res_a" if contested_model is Resource else holds[0]

    def observe_lock(_connection, _cursor, statement, *_args):
        if f"FROM {contested_model.__tablename__}" in statement and "FOR UPDATE" in statement:
            lock_requested.set()

    request_body = {"agreement_id": "agr_a", "reservation_ids": holds}
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with engine.begin() as blocker:
                blocker.execute(
                    select(contested_model.id)
                    .where(contested_model.id == contested_id)
                    .with_for_update()
                )
                event.listen(engine, "before_cursor_execute", observe_lock)
                request = pool.submit(
                    client.post, "/v1/transactions", json=request_body, headers=auth(token, "late")
                )
                assert lock_requested.wait(timeout=5)
                clock = last_expiry
            response = request.result(timeout=15)
    finally:
        if event.contains(engine, "before_cursor_execute", observe_lock):
            event.remove(engine, "before_cursor_execute", observe_lock)

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "RESERVATION_SET_MISMATCH"
    assert _counts(engine) == before


def test_failed_commit_rolls_back_stock_receipt_and_outbox(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    factory = client.app.state.session_factory
    before = _counts(engine)

    def fail_after_flush(session):
        session.flush()
        raise SQLAlchemyError("synthetic failure")

    event.listen(factory, "before_commit", fail_after_flush)
    try:
        failed = client.post("/v1/reservations", json=payload(), headers=auth(token, "rollback"))
    finally:
        event.remove(factory, "before_commit", fail_after_flush)
    assert failed.status_code == 503
    assert _counts(engine) == before


def test_committed_response_can_be_recovered_without_second_mutation(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    body, headers = payload(), auth(token, "recover")
    created = client.post("/v1/reservations", json=body, headers=headers)
    assert created.status_code == 201
    after = _counts(engine)
    with TestClient(client.app) as retrier:
        replay = retrier.post("/v1/reservations", json=body, headers=headers)
    assert replay.status_code == 200
    assert replay.json()["data"]["id"] == created.json()["data"]["id"]
    assert _counts(engine) == after


def test_competing_successor_and_reservation_share_source_fence(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    body = {
        "kind": "CORRECTION",
        "reason": "synthetic concurrent successor",
        "occurred_at": datetime.now(UTC).isoformat(),
        "state_type": "ALUMINUM_INGOT",
        "quantity": {"value": "20.000", "unit": "t", "unit_registry_version": "CRR-UNITS-0.1"},
        "location_id": "loc_a",
        "provenance": {"source_type": "TEST"},
    }
    hold, successor = _parallel(
        client.app,
        _hold(token, "hold", payload()),
        (
            "POST",
            "/v1/resource-states/rst_a/transitions",
            body,
            auth(token, "successor") | {"If-Match": '"version-1"'},
        ),
    )
    assert (hold.status_code, successor.status_code) in {(201, 409), (409, 201)}, (
        hold.text,
        successor.text,
    )
    with engine.connect() as connection:
        assert connection.scalar(select(Resource.version).where(Resource.id == "res_a")) == (
            2 if successor.status_code == 201 else 1
        )


def test_revoked_actor_cannot_replay_committed_reservation(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    body, headers = payload(), auth(token, "restricted-replay")
    assert client.post("/v1/reservations", json=body, headers=headers).status_code == 201
    before = _counts(engine)
    with engine.begin() as connection:
        connection.execute(update(APIKey).where(APIKey.id == "key_buyer").values(revoked=True))

    replay = client.post("/v1/reservations", json=body, headers=headers)
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "INVALID_CREDENTIAL"
    assert "data" not in replay.json()
    assert _counts(engine) == before


def _restore_snapshot(engine):
    with engine.connect() as connection:
        return (
            connection.scalar(text("SELECT version_num FROM alembic_version")),
            connection.execute(
                select(Reservation.id, Reservation.quantity_value, Reservation.status)
            ).all(),
            connection.execute(select(IdempotencyRecord.__table__)).all(),
            connection.execute(select(OutboxEvent.__table__)).all(),
        )


def test_backup_restore_preserves_canonical_data_receipt_and_outbox(postgres_engine, tmp_path):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    assert (
        client.post("/v1/reservations", json=payload(), headers=auth(token, "dump")).status_code
        == 201
    )
    with engine.connect() as connection:
        schema = connection.scalar(text("SELECT current_schema()"))
    assert schema and schema.startswith("test_")
    expected = _restore_snapshot(engine)
    assert len(expected[1]) == len(expected[2]) == len(expected[3]) == 1

    url = engine.url
    admin = create_engine(url.difference_update_query(url.query), isolation_level="AUTOCOMMIT")
    database = f"restore_{uuid4().hex}_test"
    archive = tmp_path / "synthetic.dump"
    # Omit inherited libpq options that could redirect the drill to a different server.
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    env.update(
        PGHOST=url.host,
        PGPORT=str(url.port or 5432),
        PGUSER=url.username,
        PGPASSWORD=url.password or "",
    )
    try:
        # R01: route pg_dump/pg_restore through db_tools so the drill also works
        # when the PostgreSQL utilities are only available inside the Docker
        # container (Windows host without client binaries).
        import sys as _sys

        _sys.path.insert(
            0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
        )
        from db_tools import DatabaseTools

        docker_container = os.getenv("CRR_PG_CONTAINER")
        tools = DatabaseTools(
            mode="docker" if docker_container else "native",
            container=docker_container,
            bin_dir=os.getenv("CRR_PG_BIN"),
            host=url.host or "127.0.0.1",
            port=url.port or 5432,
            user=url.username or "crr",
            password=url.password,
        )
        conn = [
            "-h",
            url.host or "127.0.0.1",
            "-p",
            str(url.port or 5432),
            "-U",
            url.username or "crr",
        ]
        archive_arg = f"/tmp/{archive.name}" if docker_container else str(archive)
        tools.run(
            "pg_dump",
            [
                *conn,
                "--format=custom",
                "--no-owner",
                "--no-privileges",
                "--schema",
                schema,
                "--file",
                archive_arg,
                url.database,
            ],
            timeout=45,
        )
        with admin.connect() as connection:
            connection.exec_driver_sql(f"CREATE DATABASE {database}")
        try:
            tools.run(
                "pg_restore",
                [
                    *conn,
                    "--exit-on-error",
                    "--no-owner",
                    "--no-privileges",
                    "--dbname",
                    database,
                    archive_arg,
                ],
                timeout=45,
            )
            restored = create_engine(url.set(database=database))
            try:
                assert _restore_snapshot(restored) == expected
                assert _counts(restored) == _counts(engine)
            finally:
                restored.dispose()
        finally:
            with admin.connect() as connection:
                connection.exec_driver_sql(f"DROP DATABASE {database}")
    finally:
        admin.dispose()
        archive.unlink(missing_ok=True)


@pytest.mark.parametrize(
    "opportunity_unit", [None, "kg", "t"], ids=["legacy", "kg-first", "t-first"]
)
def test_direct_commercial_chain_preserves_accepted_quantity(postgres_engine, opportunity_unit):
    exercise_direct_commercial_chain(postgres_engine, opportunity_unit)


def exercise_direct_commercial_chain(engine, opportunity_unit):
    client, token, engine = reservation_fixture(engine=engine)
    profile = opportunity_unit is not None
    if profile:
        client.app.state.direct_quantity_development_tenant = "org_a"
    offer_unit = "kg" if opportunity_unit == "t" else "t"
    offer_value = ("20000" if offer_unit == "kg" else "20") if profile else "10.250"
    seller_token = "synthetic-chain-seller"
    with client.app.state.session_factory.begin() as session:
        buyer_key = session.get(APIKey, "key_buyer")
        buyer_key.scopes = [
            *buyer_key.scopes,
            "routes:compute",
            "opportunities:write",
            "offers:write",
            "agreements:write",
        ]
        session.add(
            APIKey(
                id="key_chain_seller",
                organization_id="org_a",
                actor_id="act_seller",
                secret_hash=sha256(seller_token.encode()).hexdigest(),
                scopes=["offers:write"],
                revoked=False,
                created_at=datetime.now(UTC),
            )
        )
        demand = session.get(Demand, "dem_a")
        demand.status = "ACTIVE"
        if profile:
            demand.unit = "kg"
            demand.quantity_min_value = Decimal("20000")
            demand.quantity_target_value = Decimal("20000")
            demand.quantity_max_value = Decimal("20000")
            demand.remaining_quantity_value = Decimal("20000")

    route = client.post(
        "/v1/routes/compute",
        headers=auth(token),
        json={
            "source_resource_state_id": "rst_a",
            "target_demand_id": "dem_a",
            "optimization": {
                "policy_id": "policy-duration",
                "policy_version": 1,
                "objective": "MIN_DURATION",
                "calculation_version": "1",
                "allow_negative": False,
            },
        },
    )
    assert route.status_code == 200, route.text
    data = route.json()["data"]
    (candidate,) = data["candidates"]
    assert candidate["status"] == "FEASIBLE"
    start = datetime.now(UTC) - timedelta(hours=1)
    end = start + timedelta(days=3)
    proposal = opportunity_payload(candidate, data["optimization"]["candidate_set_fingerprint"])
    proposal.update(
        id="opp_chain",
        source_resource_state_id="rst_a",
        target_demand_id="dem_a",
        valid_from=start.isoformat(),
        valid_until=end.isoformat(),
        currency="SAR",
    )
    if profile:
        proposal.update(
            quantity_profile=PROFILE,
            quantity_unit=opportunity_unit,
            quantity_value="20000" if opportunity_unit == "kg" else "20",
        )
        for index, bad_value in enumerate(("0", "20.000000000001", "9999999999999999999999999")):
            bad = client.post(
                "/v1/opportunities",
                json=proposal | {"quantity_unit": "t", "quantity_value": bad_value},
                headers=auth(token, f"chain-bad-{index}"),
            )
            assert bad.status_code == 422, bad.text
        client.app.state.direct_quantity_development_tenant = "other-org"
        disabled = client.post(
            "/v1/opportunities", json=proposal, headers=auth(token, "chain-disabled")
        )
        assert disabled.status_code == 403
        client.app.state.direct_quantity_development_tenant = "org_a"
        with engine.begin() as connection:
            connection.execute(
                update(Demand)
                .where(Demand.id == "dem_a")
                .values(quality_requirements={"grade": "A"})
            )
        unknown_quality = client.post(
            "/v1/opportunities", json=proposal, headers=auth(token, "chain-unknown-quality")
        )
        assert unknown_quality.status_code == 422
        with engine.begin() as connection:
            connection.execute(
                update(Demand).where(Demand.id == "dem_a").values(quality_requirements={})
            )
    opportunity = client.post("/v1/opportunities", json=proposal, headers=auth(token, "chain-opp"))
    assert opportunity.status_code == 201, opportunity.text

    offer_body = offer_payload() | {
        "id": "off_chain",
        "opportunity_id": "opp_chain",
        "proposer_actor_id": "act_seller",
        "recipient_actor_id": "act_buyer",
        "quantity_value": offer_value,
        "quantity_unit": offer_unit,
        "currency": "SAR",
        "valid_from": start.isoformat(),
        "valid_until": end.isoformat(),
        "timing_terms": {"delivery_by": (end - timedelta(days=1)).date().isoformat()},
    }
    offered = client.post("/v1/offers", json=offer_body, headers=auth(seller_token, "chain-offer"))
    assert offered.status_code == 201, offered.text
    accepted = client.patch(
        "/v1/offers/off_chain",
        json={"status": "ACCEPTED"},
        headers=auth(token, "chain-accept") | {"If-Match": offered.headers["ETag"]},
    )
    assert accepted.status_code == 200, accepted.text
    agreement = client.post(
        "/v1/agreements", json={"offer_id": "off_chain"}, headers=auth(token, "chain-agreement")
    )
    assert agreement.status_code == 201, agreement.text
    agreement_data = agreement.json()["data"]
    quantity = {"value": offer_value, "unit": offer_unit, "unit_registry_version": "CRR-UNITS-0.1"}
    assert agreement_data["terms"]["quantity"] == quantity

    if profile:
        snapshot = agreement_data["terms"][BASIS_KEY]
        assert snapshot["original"] == quantity
        assert snapshot["source"]["value"] == "20"
        assert snapshot["source"]["unit"] == "t"
        assert snapshot["demand"]["value"] == "20000"
        assert snapshot["demand"]["unit"] == "kg"
    hold_body = payload("20000" if profile else offer_value) | {
        "agreement_id": agreement_data["id"],
        "quantity_unit": "kg" if profile else "t",
    }
    if profile:
        with engine.begin() as connection:
            connection.execute(update(Demand).where(Demand.id == "dem_a").values(version=2))
        stale = client.post("/v1/reservations", json=hold_body, headers=auth(token, "chain-stale"))
        assert stale.status_code == 409
        with engine.begin() as connection:
            connection.execute(update(Demand).where(Demand.id == "dem_a").values(version=1))
    if profile and engine.dialect.name == "postgresql":
        responses = _parallel(
            client.app,
            _hold(token, "chain-hold", hold_body),
            _hold(
                token,
                "chain-hold-competing",
                hold_body | {"quantity_value": "20", "quantity_unit": "t"},
            ),
        )
        assert sorted(response.status_code for response in responses) == [201, 422]
        hold = next(response for response in responses if response.status_code == 201)
    else:
        hold = client.post("/v1/reservations", json=hold_body, headers=auth(token, "chain-hold"))
    assert hold.status_code == 201, hold.text
    source_quantity = quantity | {"value": "20", "unit": "t"} if profile else quantity
    assert hold.json()["data"]["quantity"] == source_quantity
    transaction_body = {
        "agreement_id": agreement_data["id"],
        "reservation_ids": [hold.json()["data"]["id"]],
    }
    headers = auth(token, "chain-transaction")
    before = _counts(engine)
    transaction = client.post("/v1/transactions", json=transaction_body, headers=headers)
    assert transaction.status_code == 201, transaction.text
    replay = client.post("/v1/transactions", json=transaction_body, headers=headers)
    assert replay.status_code == 200, replay.text
    assert replay.json()["data"] == transaction.json()["data"]
    assert replay.json()["data"]["quantity"] == quantity
    assert _counts(engine) == tuple(a + b for a, b in zip(before, (0, 1, 1, 1), strict=True))
    with engine.connect() as connection:
        persisted = connection.scalar(
            select(Transaction.quantity_value).where(Transaction.id == replay.json()["data"]["id"])
        )
    assert persisted == Decimal(offer_value)
    if profile:
        scheduled = client.patch(
            f"/v1/transactions/{replay.json()['data']['id']}",
            json={"status": "SCHEDULED", "scheduled_for": (start + timedelta(days=1)).isoformat()},
            headers=auth(token, "chain-schedule") | {"If-Match": '"version-1"'},
        )
        assert scheduled.status_code == 409
        assert scheduled.json()["error"]["code"] == "SYNTHETIC_PROFILE_ONLY"


def test_synthetic_transaction_to_plan_preserves_operation_boundary(postgres_engine):
    client, token, engine = reservation_fixture(engine=postgres_engine)
    transaction_id = create_scheduled_transaction(client, token, "synthetic")
    execution = client.post(
        "/v1/executions",
        json={"transaction_id": transaction_id},
        headers=auth(token, "synthetic-execution"),
    )
    assert execution.status_code == 201, execution.text
    assert execution.json()["data"]["status"] == "PLANNED"
    execution_id = execution.json()["data"]["id"]
    planned = client.post(
        f"/v1/executions/{execution_id}/operations/planned",
        json={
            "operation_type": "PICKUP",
            "planned_for": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        },
        headers=auth(token, "synthetic-plan") | {"If-Match": execution.headers["etag"]},
    )
    assert planned.status_code == 201, planned.text
    operation = planned.json()["data"]["operations"][0]
    assert operation["mode"] == "PLANNED"
    assert operation["occurred_at"] is None
    assert operation.get("quantity") is None


def test_catalogue_acceptance_on_migrated_postgres(postgres_engine):
    exercise_catalogue(postgres_engine)


def test_catalogue_conflicts_and_replay_are_atomic_on_postgres(postgres_engine):
    client, _, token, engine = catalogue_fixture(postgres_engine)
    headers = auth(token)
    alternative = MATERIAL | {"specification": MATERIAL["specification"] | {"form": "pellet"}}
    definition = f"{BASE}/definitions/hdpe/1"
    results = _parallel(
        client.app,
        ("PUT", definition, MATERIAL, headers),
        ("PUT", definition, alternative, headers),
    )
    assert sorted(r.status_code for r in results) == [201, 409]
    assert (
        client.put(f"{BASE}/definitions/grade/1", json=QUALITY, headers=headers).status_code == 201
    )

    binding = f"{BASE}/bindings/resource-state/rst_a/1"
    results = _parallel(
        client.app, ("PUT", binding, BINDING, headers), ("PUT", binding, BINDING, headers)
    )
    assert sorted(r.status_code for r in results) == [200, 201]
    assert results[0].json()["data"] == results[1].json()["data"]

    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(CatalogueDefinition)) == 2
        assert connection.scalar(select(func.count()).select_from(CatalogueBinding)) == 1
        events = connection.scalars(
            select(OutboxEvent.event_type).where(OutboxEvent.event_type.like("catalogue.%"))
        ).all()
    assert sorted(events) == [
        "catalogue.binding.recorded",
        "catalogue.definition.recorded",
        "catalogue.definition.recorded",
    ]


def test_catalogue_database_rejects_foreign_definition_binding(postgres_engine):
    client, _, token, engine = catalogue_fixture(postgres_engine)
    with TestClient(
        create_app(client.app.state.session_factory, catalogue_development_tenant="foreign")
    ) as foreign:
        assert (
            foreign.put(
                f"{BASE}/definitions/hdpe/1", json=MATERIAL, headers=auth("foreign-token")
            ).status_code
            == 201
        )
    binding = f"{BASE}/bindings/resource-state/rst_a/1"
    assert (
        client.put(binding, json={"material": BINDING["material"]}, headers=auth(token)).status_code
        == 404
    )
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(
            CatalogueBinding.__table__.insert().values(
                id="fixture_cross_tenant",
                organization_id="org_a",
                resource_state_id="rst_a",
                target_revision=1,
                material_id="hdpe",
                material_revision=1,
                created_by="act_buyer",
                created_at=datetime.now(UTC),
            )
        )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(CatalogueBinding)) == 0


def test_catalogue_migration_preserves_legacy_state_and_leaves_it_unclassified(postgres_engine):
    _, _, engine = reservation_fixture(engine=postgres_engine)
    config = Config("alembic.ini")
    command.downgrade(config, "n5c6d7e8f9a0")
    with engine.connect() as connection:
        assert connection.scalar(
            select(ResourceState.quantity_value).where(ResourceState.id == "rst_a")
        ) == Decimal("20.000")
    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert connection.scalar(
            select(ResourceState.quantity_value).where(ResourceState.id == "rst_a")
        ) == Decimal("20.000")
        assert connection.scalar(select(func.count()).select_from(CatalogueBinding)) == 0


def test_phase06_full_synthetic_verification_on_postgres(postgres_engine):
    exercise_verification(postgres_engine)


def test_phase06_competing_determinations_commit_one_revision(postgres_engine):
    client, _, token, engine, _, _, report_id = verification_fixture(postgres_engine)
    admitted_claim(client, token, report_id)
    headers = auth(REVIEWER)
    body = determination_body()
    alternate = body | {"verified": verification_quantity("2000")}
    decision = f"{VERIFICATION_BASE}/pickup/1"
    outcomes = _parallel(
        client.app, ("PUT", decision, body, headers), ("PUT", decision, alternate, headers)
    )
    assert sorted(r.status_code for r in outcomes) == [201, 409]
    correction = f"{VERIFICATION_BASE}/pickup/2"
    alternatives = _parallel(
        client.app,
        ("PUT", correction, body | {"rationale": "correction A"}, headers),
        ("PUT", correction, alternate | {"rationale": "correction B"}, headers),
    )
    assert sorted(r.status_code for r in alternatives) == [201, 409]
    historical = client.get(f"{VERIFICATION_BASE}/determination/pickup/1", headers=headers)
    assert historical.json()["data"]["state"] == "HISTORICAL"
    revision = client.get(f"{VERIFICATION_BASE}/determination/pickup/2", headers=headers)
    assert revision.json()["data"]["previous_revision"] == 1
    with engine.connect() as connection:
        assert (
            connection.scalar(
                select(func.count())
                .select_from(VerificationRecord)
                .where(VerificationRecord.kind == "determination")
            )
            == 2
        )
        assert (
            connection.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.event_type == "synthetic_verification.determination.recorded")
            )
            == 2
        )


def test_phase06_evidence_and_outbox_rollback_together(postgres_engine):
    client, _, token, engine, _, _, report_id = verification_fixture(postgres_engine)
    body = {
        "kind": "exhibit",
        "report_id": report_id,
        "synthetic_text": "fixture",
        "source": "test only",
    }
    factory = client.app.state.session_factory

    def abort_after_flush(session):
        session.flush()
        raise SQLAlchemyError("test rollback")

    event.listen(factory, "before_commit", abort_after_flush)
    try:
        rejected = client.put(f"{VERIFICATION_BASE}/rollback/1", json=body, headers=auth(token))
    finally:
        event.remove(factory, "before_commit", abort_after_flush)
    assert rejected.status_code == 503, rejected.text
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(VerificationRecord)) == 0
        assert (
            connection.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.event_type.like("synthetic_verification.%"))
            )
            == 0
        )


def test_phase06_migration_preserves_v1_reports_between_revisions(postgres_engine):
    _, _, _, engine, _, _, report_id = verification_fixture(postgres_engine)
    config = Config("alembic.ini")
    command.downgrade(config, "06ca7a10a9e1")
    with engine.connect() as connection:
        amount = connection.scalar(
            select(ExecutionOperation.quantity_value).where(ExecutionOperation.id == report_id)
        )
    assert amount == Decimal("4.000")
    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert (
            connection.scalar(
                select(ExecutionOperation.quantity_value).where(ExecutionOperation.id == report_id)
            )
            == amount
        )
        assert connection.scalar(select(func.count()).select_from(VerificationRecord)) == 0
