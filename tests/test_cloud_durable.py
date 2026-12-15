"""R06 - durable Cloud job execution on PostgreSQL (claim, fencing, recovery)."""

import os
import threading
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, make_url
from sqlalchemy.orm import sessionmaker

from crr.cloud_durable import (
    StaleOwnershipError,
    cancel_job,
    claim_next_job,
    complete_job,
    dispatch,
    fail_job,
    recover_expired_leases,
    submit_job_durable,
)
from crr.database import make_engine
from crr.models import Base, Organization

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
EVSI_PAYLOAD = {
    "prior": {"good": "0.5", "bad": "0.5"},
    "payoffs": {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}},
    "observations": ["z1"],
    "likelihood": {"z1": {"good": "0.8", "bad": "0.3"}},
}


@pytest.fixture
def factory():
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
    admin = create_engine(url)
    schema = f"test_{uuid4().hex}"
    with admin.begin() as c:
        c.exec_driver_sql(f"CREATE SCHEMA {schema}")
    scoped = url.update_query_dict({"options": f"-c search_path={schema}"})
    engine = make_engine(scoped.render_as_string(hide_password=False))
    Base.metadata.create_all(engine)
    f = sessionmaker(bind=engine, expire_on_commit=False)
    with f.begin() as s:
        s.add(Organization(id="org_w", name="W", status="ACTIVE", created_at=NOW))
    try:
        yield f
    finally:
        engine.dispose()
        with admin.begin() as c:
            c.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        admin.dispose()


def _submit(factory, **kw):
    with factory.begin() as s:
        row = submit_job_durable(s, **kw)
        return row.id


def test_submit_idempotent(factory):
    a = _submit(
        factory,
        id="j1",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        now=NOW,
    )
    b = _submit(
        factory,
        id="j2",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        now=NOW,
    )
    assert a == b == "j1"  # replay returns the original


def test_two_workers_compete(factory):
    _submit(
        factory,
        id="j1",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        now=NOW,
    )
    results = []
    barrier = threading.Barrier(2)

    def worker(wid):
        with factory.begin() as s:
            barrier.wait()
            claimed = claim_next_job(s, worker_id=wid, supported_kinds=["EVSI"], now=NOW)
            results.append(None if claimed is None else claimed["id"])

    threads = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("j1") == 1  # exactly one claim wins
    assert results.count(None) == 1


def test_fencing_rejects_stale_result(factory):
    _submit(
        factory,
        id="j1",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        now=NOW,
    )
    with factory.begin() as s:
        c1 = claim_next_job(s, worker_id="w1", supported_kinds=["EVSI"], now=NOW)
    # lease expires -> recovered -> requeued
    with factory.begin() as s:
        recover_expired_leases(s, now=NOW + timedelta(seconds=120))
    with factory.begin() as s:
        c2 = claim_next_job(s, worker_id="w2", supported_kinds=["EVSI"], now=NOW)
    assert c2["fencing_token"] > c1["fencing_token"]
    # stale worker tries to publish
    with factory.begin() as s:
        with pytest.raises(StaleOwnershipError):
            complete_job(s, job_id="j1", fencing_token=c1["fencing_token"], result={"x": 1})
    # current owner can publish
    with factory.begin() as s:
        complete_job(s, job_id="j1", fencing_token=c2["fencing_token"], result={"ok": True})


def test_cancel_queued(factory):
    _submit(
        factory,
        id="j1",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        now=NOW,
    )
    with factory.begin() as s:
        assert cancel_job(s, job_id="j1") == "CANCELLED"
    with factory.begin() as s:
        assert claim_next_job(s, worker_id="w", supported_kinds=["EVSI"]) is None


def test_retry_exhaustion(factory):
    _submit(
        factory,
        id="j1",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        max_attempts=1,
        now=NOW,
    )
    with factory.begin() as s:
        c = claim_next_job(s, worker_id="w", supported_kinds=["EVSI"], now=NOW)
    with factory.begin() as s:
        status = fail_job(s, job_id="j1", fencing_token=c["fencing_token"], error="boom")
    assert status == "FAILED"


def test_actual_dispatch_result(factory):
    _submit(
        factory,
        id="j1",
        organization_id="org_w",
        kind="EVSI",
        payload=EVSI_PAYLOAD,
        idempotency_key="k1",
        now=NOW,
    )
    with factory.begin() as s:
        c = claim_next_job(s, worker_id="w", supported_kinds=["EVSI"], now=NOW)
    result = dispatch(c["kind"], c["payload"])
    # exact EVSI for the declared model: V_after(34) - V_current(30) = 4
    assert result["evsi"] == "4"
    with factory.begin() as s:
        complete_job(s, job_id="j1", fencing_token=c["fencing_token"], result=result)
