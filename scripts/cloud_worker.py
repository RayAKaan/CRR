"""R06 - durable Cloud worker process entry point.

Claims jobs from PostgreSQL with SKIP LOCKED claiming + fencing, executes them
through the fixed dispatch registry, and publishes results with ownership
checks. Run with --once for a single job or continuously by default.

Usage:
    python scripts/cloud_worker.py --once
    python scripts/cloud_worker.py --kinds EVSI,PORTFOLIO_OPTIMIZE
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import UTC, datetime
from uuid import uuid4

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from sqlalchemy.orm import Session

from crr.cloud_durable import (
    DISPATCH, StaleOwnershipError, claim_next_job, complete_job, dispatch,
    fail_job, recover_expired_leases,
)
from crr.database import SessionLocal


def run_once(worker_id: str, kinds: list[str], lease_seconds: int = 60) -> bool:
    """Claim and execute at most one job. Returns True if a job was processed."""
    with SessionLocal() as session:
        claimed = claim_next_job(
            session, worker_id=worker_id, supported_kinds=kinds,
            lease_seconds=lease_seconds,
        )
        session.commit()  # release the row lock before the long computation
    if claimed is None:
        return False
    try:
        result = dispatch(claimed["kind"], claimed["payload"])
    except Exception as exc:  # noqa: BLE001 - record and classify, never fabricate
        with SessionLocal() as session:
            fail_job(
                session, job_id=claimed["id"], fencing_token=claimed["fencing_token"],
                error=f"{type(exc).__name__}: {exc}", retryable=True,
            )
            session.commit()
        return True
    with SessionLocal() as session:
        try:
            complete_job(
                session, job_id=claimed["id"], fencing_token=claimed["fencing_token"],
                result=result,
            )
            session.commit()
        except StaleOwnershipError:
            session.rollback()  # a newer attempt owns the job; discard our result
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="process one job then exit")
    parser.add_argument("--worker-id", default=None)
    parser.add_argument("--kinds", default=",".join(sorted(DISPATCH)))
    parser.add_argument("--lease-seconds", type=int, default=60)
    parser.add_argument("--poll-seconds", type=float, default=2.0)
    args = parser.parse_args()

    worker_id = args.worker_id or f"worker-{uuid4().hex[:8]}"
    kinds = [k.strip() for k in args.kinds.split(",") if k.strip()]

    with SessionLocal() as session:
        actions = recover_expired_leases(session, now=datetime.now(UTC))
        session.commit()
    print(f"worker {worker_id} started; kinds={kinds}; recovered={actions}")

    while True:
        did = run_once(worker_id, kinds, args.lease_seconds)
        if args.once:
            print(f"worker {worker_id}: one-shot {'processed a job' if did else 'no job available'}")
            return 0
        if not did:
            time.sleep(args.poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
