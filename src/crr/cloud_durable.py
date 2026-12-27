"""R06 - PostgreSQL-backed durable Cloud job execution with ownership fencing.

The in-memory CloudRuntime remains for lightweight API tests, but real durable
execution uses the `cloud_jobs` table:

- transactional claiming with SELECT ... FOR UPDATE SKIP LOCKED;
- a monotonically increasing fencing token per claim so a stale worker can never
  publish a result over a newer attempt;
- lease expiry + heartbeat + recovery (requeue if attempts remain, else FAILED);
- bounded retries, cancellation, and terminal states;
- dispatch is a fixed registry of application-service operations (never
  arbitrary commands from the payload).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    select,
    update,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from crr.domain.errors import DomainError
from crr.models import AwareDateTime, Base

TERMINAL = ("SUCCEEDED", "FAILED", "CANCELLED")


class DurableJobError(DomainError):
    """Invalid durable job operation."""


class StaleOwnershipError(DurableJobError):
    """The worker no longer owns the current attempt (fencing rejected)."""


class CloudJobRow(Base):
    __tablename__ = "cloud_jobs"
    __table_args__ = (
        UniqueConstraint("organization_id", "idempotency_key", name="uq_cloud_jobs_idem"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        CheckConstraint("attempts >= 0", name="ck_cloud_jobs_attempts"),
        CheckConstraint("fencing_token >= 0", name="ck_cloud_jobs_fencing"),
        CheckConstraint(
            "status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED')",
            name="ck_cloud_jobs_status",
        ),
        Index("ix_cloud_jobs_claim", "status", "kind", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="QUEUED")
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    lease_owner: Mapped[str | None] = mapped_column(String(120), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(AwareDateTime(), nullable=True)
    fencing_token: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime(), nullable=False)


# ---------------------------------------------------------------------------
# dispatch registry: fixed application-service operations (no arbitrary code)
# ---------------------------------------------------------------------------


def _dispatch_portfolio(payload: dict[str, Any]) -> dict[str, Any]:
    from crr.industrial_economics import OpportunityItem, select_opportunity_portfolio

    items = [
        OpportunityItem(id=i["id"], value=i["value"], capacity_required=i["capacity_required"])
        for i in payload["items"]
    ]
    return select_opportunity_portfolio(items=items, capacity=payload["capacity"])


def _dispatch_evsi(payload: dict[str, Any]) -> dict[str, Any]:
    from crr.genesis_voi import checked_distribution, checked_likelihood, evsi, parse_payoffs

    prior = checked_distribution(payload["prior"], "prior")
    payoffs = parse_payoffs(payload["payoffs"])
    likelihood = {
        z: checked_likelihood(row, f"likelihood.{z}") for z, row in payload["likelihood"].items()
    }
    value, _ = evsi(prior, payoffs, payload["observations"], likelihood)
    return {"evsi": str(value)}


def _dispatch_monitoring(payload: dict[str, Any]) -> dict[str, Any]:
    from crr.monitoring_reassessment import reassess

    return reassess(payload)


DISPATCH: dict[str, Any] = {
    "PORTFOLIO_OPTIMIZE": _dispatch_portfolio,
    "EVSI": _dispatch_evsi,
    "MONITORING_REASSESSMENT": _dispatch_monitoring,
}


def dispatch(kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    fn = DISPATCH.get(kind)
    if fn is None:
        raise DurableJobError(f"unknown job kind {kind!r}; the registry is fixed.")
    return fn(payload or {})


# ---------------------------------------------------------------------------
# operations
# ---------------------------------------------------------------------------


def submit_job_durable(
    session: Session,
    *,
    id: str,
    organization_id: str,
    kind: str,
    payload: dict[str, Any],
    idempotency_key: str,
    max_attempts: int = 3,
    now: datetime | None = None,
) -> CloudJobRow:
    """Idempotent durable submission: same (tenant, key) replays the existing row."""
    now = now or datetime.now(UTC)
    existing = session.scalar(
        select(CloudJobRow).where(
            CloudJobRow.organization_id == organization_id,
            CloudJobRow.idempotency_key == idempotency_key,
        )
    )
    if existing is not None:
        return existing
    if kind not in DISPATCH:
        raise DurableJobError(f"unknown job kind {kind!r}; UNKNOWN blocks submission.")
    row = CloudJobRow(
        id=id,
        organization_id=organization_id,
        kind=kind,
        status="QUEUED",
        payload=payload,
        result=None,
        error=None,
        attempts=0,
        max_attempts=max_attempts,
        lease_owner=None,
        lease_expires_at=None,
        fencing_token=0,
        idempotency_key=idempotency_key,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.flush()
    return row


def claim_next_job(
    session: Session,
    *,
    worker_id: str,
    supported_kinds: list[str],
    organization_id: str | None = None,
    lease_seconds: int = 60,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    """Atomically claim the oldest QUEUED job (SKIP LOCKED) and fence it.

    The claim happens in the caller's transaction; the caller must commit before
    executing the (long) computation so the lock is not held during execution.
    """
    now = now or datetime.now(UTC)
    if not supported_kinds:
        return None
    stmt = select(CloudJobRow).where(
        CloudJobRow.status == "QUEUED", CloudJobRow.kind.in_(supported_kinds)
    )
    if organization_id is not None:
        stmt = stmt.where(CloudJobRow.organization_id == organization_id)
    row = session.execute(
        stmt.order_by(CloudJobRow.created_at).with_for_update(skip_locked=True).limit(1)
    ).scalar_one_or_none()
    if row is None:
        return None
    row.status = "RUNNING"
    row.lease_owner = worker_id
    row.lease_expires_at = now + timedelta(seconds=lease_seconds)
    row.attempts += 1
    row.fencing_token += 1
    row.updated_at = now
    session.flush()
    return {
        "id": row.id,
        "organization_id": row.organization_id,
        "kind": row.kind,
        "payload": row.payload,
        "attempts": row.attempts,
        "fencing_token": row.fencing_token,
        "lease_owner": worker_id,
    }


def heartbeat(
    session: Session,
    *,
    job_id: str,
    fencing_token: int,
    lease_seconds: int = 60,
    now: datetime | None = None,
) -> None:
    now = now or datetime.now(UTC)
    res = session.execute(
        update(CloudJobRow)
        .where(
            CloudJobRow.id == job_id,
            CloudJobRow.fencing_token == fencing_token,
            CloudJobRow.status == "RUNNING",
        )
        .values(lease_expires_at=now + timedelta(seconds=lease_seconds), updated_at=now)
    )
    if res.rowcount != 1:
        raise StaleOwnershipError(f"heartbeat rejected: not the current owner of {job_id!r}")


def complete_job(
    session: Session,
    *,
    job_id: str,
    fencing_token: int,
    result: dict[str, Any],
    now: datetime | None = None,
) -> None:
    now = now or datetime.now(UTC)
    res = session.execute(
        update(CloudJobRow)
        .where(
            CloudJobRow.id == job_id,
            CloudJobRow.fencing_token == fencing_token,
            CloudJobRow.status == "RUNNING",
        )
        .values(
            status="SUCCEEDED",
            result=result,
            lease_owner=None,
            lease_expires_at=None,
            updated_at=now,
        )
    )
    if res.rowcount != 1:
        raise StaleOwnershipError(
            f"result rejected: worker no longer owns {job_id!r} (stale fencing token)"
        )


def fail_job(
    session: Session,
    *,
    job_id: str,
    fencing_token: int,
    error: str,
    retryable: bool = True,
    now: datetime | None = None,
) -> str:
    """Fail an owned attempt: requeue if retryable and attempts remain, else FAILED."""
    now = now or datetime.now(UTC)
    row = session.execute(
        select(CloudJobRow).where(CloudJobRow.id == job_id).with_for_update()
    ).scalar_one_or_none()
    if row is None:
        raise DurableJobError("job not found")
    if row.fencing_token != fencing_token or row.status != "RUNNING":
        raise StaleOwnershipError(f"failure rejected: not the current owner of {job_id!r}")
    row.error = error
    row.lease_owner = None
    row.lease_expires_at = None
    row.updated_at = now
    if retryable and row.attempts < row.max_attempts:
        row.status = "QUEUED"
    else:
        row.status = "FAILED"
    session.flush()
    return row.status


def cancel_job(session: Session, *, job_id: str, now: datetime | None = None) -> str:
    """Cancel a QUEUED job (RUNNING jobs are cancelled cooperatively elsewhere)."""
    now = now or datetime.now(UTC)
    row = session.execute(
        select(CloudJobRow).where(CloudJobRow.id == job_id).with_for_update()
    ).scalar_one_or_none()
    if row is None:
        raise DurableJobError("job not found")
    if row.status == "QUEUED":
        row.status = "CANCELLED"
        row.updated_at = now
    elif row.status in TERMINAL:
        pass  # already terminal
    else:
        raise DurableJobError("RUNNING job cancellation is cooperative via heartbeat")
    session.flush()
    return row.status


def recover_expired_leases(
    session: Session,
    *,
    now: datetime | None = None,
) -> dict[str, list[str]]:
    """Recover RUNNING jobs whose lease expired: requeue if attempts remain, else FAILED."""
    now = now or datetime.now(UTC)
    rows = (
        session.execute(
            select(CloudJobRow)
            .where(CloudJobRow.status == "RUNNING", CloudJobRow.lease_expires_at < now)
            .with_for_update(skip_locked=True)
        )
        .scalars()
        .all()
    )
    actions: dict[str, list[str]] = {"REQUEUED": [], "FAILED": []}
    for row in rows:
        row.lease_owner = None
        row.lease_expires_at = None
        row.updated_at = now
        if row.attempts < row.max_attempts:
            row.status = "QUEUED"
            actions["REQUEUED"].append(row.id)
        else:
            row.status = "FAILED"
            row.error = "worker interrupted; attempts exhausted (lease recovery)"
            actions["FAILED"].append(row.id)
    session.flush()
    return actions
