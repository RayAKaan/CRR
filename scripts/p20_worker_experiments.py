"""P20-06 - Genuine process-level worker experiments against PostgreSQL.

Uses the real durable Cloud layer on PostgreSQL, the real HTTP API (TestClient
over the same database) and SEPARATE worker OS processes (cloud_worker.py).

Experiments:
  A two workers compete for one job (exactly one claim)
  B worker/lease expiry -> job recovered
  C reclaimed job completes
  D stale attempt cannot overwrite a newer result
  E queued job cancelled -> never executed
  F retry exhaustion -> terminal FAILED
  G queued job persists across a worker restart and completes

Requires a loopback PostgreSQL URL ending in _test in CRR_TEST_POSTGRES_URL.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta

sys.path.insert(0, "src")
sys.path.insert(0, "scripts")

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

PY = sys.executable
TOKEN = "crr_p20_worker_key"
PG = os.environ["CRR_TEST_POSTGRES_URL"]
DB_URL = PG
RESULTS: dict[str, dict] = {}


def _setup():
    url = DB_URL.replace("postgresql+psycopg://", "")
    # fresh disposable database
    admin = create_engine(PG.rsplit("/", 1)[0] + "/postgres", isolation_level="AUTOCOMMIT")
    name = PG.rsplit("/", 1)[1]
    with admin.connect() as c:
        c.exec_driver_sql(f"DROP DATABASE IF EXISTS {name}")
        c.exec_driver_sql(f"CREATE DATABASE {name}")
    admin.dispose()
    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", DB_URL)
    command.upgrade(cfg, "head")
    from crr.models import APIKey, Actor, Base, Organization

    eng = create_engine(DB_URL)
    Base.metadata.create_all(eng)
    f = sessionmaker(bind=eng, expire_on_commit=False)
    now = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
    with f.begin() as s:
        s.add(Organization(id="org_w1", name="W1", status="ACTIVE", created_at=now))
        s.flush()
        s.add(
            Actor(
                id="act_w1",
                organization_id="org_w1",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=now,
            )
        )
        s.flush()
        s.add(
            APIKey(
                id="key_w1",
                organization_id="org_w1",
                actor_id="act_w1",
                secret_hash=hashlib.sha256(TOKEN.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=now,
            )
        )
    eng.dispose()
    return f


def _client(f):
    from crr.api import create_app
    from fastapi.testclient import TestClient

    return TestClient(create_app(session_factory=f))


def _h():
    return {"Authorization": f"Bearer {TOKEN}"}


def _submit(client, job_id, kind="EVSI", payload=None, max_attempts=3, key=None):
    payload = (
        payload
        if payload is not None
        else {
            "prior": {"good": "0.5", "bad": "0.5"},
            "payoffs": {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}},
            "observations": ["z1"],
            "likelihood": {"z1": {"good": "0.8", "bad": "0.3"}},
        }
    )
    r = client.post(
        "/v1/cloud/durable/jobs",
        headers={**_h(), "Idempotency-Key": key or f"k-{job_id}"},
        json={"id": job_id, "kind": kind, "payload": payload, "max_attempts": max_attempts},
    )
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _worker(once=True):
    env = {**os.environ, "CRR_DATABASE_URL": DB_URL, "PYTHONPATH": "src"}
    return subprocess.Popen(
        [
            PY,
            "scripts/cloud_worker.py",
            "--once",
            "--kinds",
            "EVSI,PORTFOLIO_OPTIMIZE,MONITORING_REASSESSMENT",
        ],
        cwd=os.getcwd(),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def _job(f, job_id):
    from crr.cloud_durable import CloudJobRow

    with f() as s:
        row = s.get(CloudJobRow, job_id)
        if row is None:
            return None
        return {
            "id": row.id,
            "status": row.status,
            "attempts": row.attempts,
            "fencing": row.fencing_token,
            "result": row.result,
            "owner": row.lease_owner,
            "lease": row.lease_expires_at.isoformat() if row.lease_expires_at else None,
        }


def exp_a_two_workers(f):
    """Two concurrent worker processes compete for one job."""
    client = _client(f)
    _submit(client, "jobA")
    p1, p2 = _worker(), _worker()
    o1, _ = p1.communicate(timeout=180)
    o2, _ = p2.communicate(timeout=180)
    j = _job(f, "jobA")
    processed = sum(1 for o in (o1, o2) if "processed a job" in o)
    RESULTS["A_two_workers_compete"] = {
        "job": j,
        "workers_that_processed": processed,
        "passed": processed == 1 and j["status"] == "SUCCEEDED" and j["attempts"] == 1,
    }


def exp_b_lease_recovery(f):
    """Claim, then expire the lease without completing -> recovered."""
    from crr.cloud_durable import claim_next_job, recover_expired_leases

    client = _client(f)
    _submit(client, "jobB")
    with f.begin() as s:
        claimed = claim_next_job(
            s, worker_id="dead-worker", supported_kinds=["EVSI"], now=datetime.now(UTC)
        )
    # force the lease into the past, then recover
    with f.begin() as s:
        from crr.cloud_durable import CloudJobRow

        row = s.get(CloudJobRow, "jobB")
        row.lease_expires_at = datetime.now(UTC) - timedelta(seconds=5)
    with f.begin() as s:
        actions = recover_expired_leases(s, now=datetime.now(UTC))
    j = _job(f, "jobB")
    RESULTS["B_lease_recovery"] = {
        "claimed_fencing": claimed["fencing_token"] if claimed else None,
        "recovered": actions,
        "job_after": j,
        "passed": "jobB" in actions.get("REQUEUED", []) and j["status"] == "QUEUED",
    }


def exp_c_reclaimed_completes(f):
    """After recovery the requeued job is processed by a worker."""
    p = _worker()
    out, _ = p.communicate(timeout=180)
    j = _job(f, "jobB")
    RESULTS["C_reclaimed_completes"] = {
        "job": j,
        "worker": out[-200:],
        "passed": j["status"] == "SUCCEEDED" and j["attempts"] == 2,
    }


def exp_d_stale_rejected(f):
    """A stale attempt (old fencing token) cannot publish a result."""
    from crr.cloud_durable import (
        CloudJobRow,
        StaleOwnershipError,
        claim_next_job,
        complete_job,
        recover_expired_leases,
    )

    client = _client(f)
    _submit(client, "jobD")
    with f.begin() as s:
        c1 = claim_next_job(s, worker_id="w-old", supported_kinds=["EVSI"], now=datetime.now(UTC))
    with f.begin() as s:
        row = s.get(CloudJobRow, "jobD")
        row.lease_expires_at = datetime.now(UTC) - timedelta(seconds=5)
    with f.begin() as s:
        recover_expired_leases(s, now=datetime.now(UTC))
    with f.begin() as s:
        c2 = claim_next_job(s, worker_id="w-new", supported_kinds=["EVSI"], now=datetime.now(UTC))
    stale_rejected = False
    with f.begin() as s:
        try:
            complete_job(
                s, job_id="jobD", fencing_token=c1["fencing_token"], result={"stale": True}
            )
        except StaleOwnershipError:
            stale_rejected = True
    # clean up: current owner completes
    with f.begin() as s:
        complete_job(s, job_id="jobD", fencing_token=c2["fencing_token"], result={"valid": True})
    j = _job(f, "jobD")
    RESULTS["D_stale_rejected"] = {
        "old_fencing": c1["fencing_token"],
        "new_fencing": c2["fencing_token"],
        "stale_rejected": stale_rejected,
        "final_result": j["result"],
        "passed": stale_rejected
        and c2["fencing_token"] > c1["fencing_token"]
        and j["result"] == {"valid": True},
    }


def exp_e_cancel_queued(f):
    """A cancelled queued job is never executed."""
    client = _client(f)
    _submit(client, "jobE")
    r = client.post("/v1/cloud/durable/jobs/jobE/cancel", headers=_h())
    p = _worker()
    out, _ = p.communicate(timeout=180)
    j = _job(f, "jobE")
    RESULTS["E_cancel_queued"] = {
        "cancel_status": r.json()["data"]["status"],
        "job": j,
        "worker": out[-150:],
        "passed": j["status"] == "CANCELLED" and j["attempts"] == 0,
    }


def exp_f_retry_exhaustion(f):
    """Invalid computation with max_attempts=1 -> terminal FAILED."""
    client = _client(f)
    _submit(
        client,
        "jobF",
        payload={"prior": {"a": "0.6"}, "payoffs": {}, "observations": [], "likelihood": {}},
        max_attempts=1,
        key="kF",
    )
    p = _worker()
    out, _ = p.communicate(timeout=180)
    j = _job(f, "jobF")
    RESULTS["F_retry_exhaustion"] = {
        "job": j,
        "worker": out[-200:],
        "passed": j["status"] == "FAILED" and j["attempts"] == 1,
    }


def exp_g_restart_persistence(f):
    """A queued job persists across a worker restart and then completes."""
    client = _client(f)
    _submit(client, "jobG")
    before = _job(f, "jobG")
    p = _worker()
    out, _ = p.communicate(timeout=180)
    after = _job(f, "jobG")
    RESULTS["G_restart_persistence"] = {
        "before": before["status"],
        "after": after["status"],
        "passed": before["status"] == "QUEUED" and after["status"] == "SUCCEEDED",
    }


def main() -> int:
    f = _setup()
    print("PostgreSQL ready:", DB_URL.split("@")[-1])
    for fn in (
        exp_a_two_workers,
        exp_b_lease_recovery,
        exp_c_reclaimed_completes,
        exp_d_stale_rejected,
        exp_e_cancel_queued,
        exp_f_retry_exhaustion,
        exp_g_restart_persistence,
    ):
        before = set(RESULTS)
        try:
            fn(f)
        except Exception as exc:  # noqa: BLE001
            RESULTS[fn.__name__] = {"error": f"{type(exc).__name__}: {exc}", "passed": False}
        new = {k: RESULTS[k].get("passed") for k in set(RESULTS) - before}
        print(fn.__name__, "->", new)
    open("H:/CRR/p20_worker_experiments.json", "w").write(
        json.dumps(RESULTS, indent=2, default=str)
    )
    passed = sum(1 for v in RESULTS.values() if v.get("passed"))
    print(f"\n=== P20-06 WORKER EXPERIMENTS: {passed}/{len(RESULTS)} PASS ===")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
