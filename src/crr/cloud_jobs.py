"""MD018 G10 — Cloud: async jobs, usage accounting, event delivery, external
AI-agent interoperability.

Design constraints (all fail-closed):

- Async jobs: durable job records with explicit state machine
  QUEUED -> RUNNING -> SUCCEEDED | FAILED | CANCELLED. A job never runs
  without an authorization check at claim time; HUMAN_REQUIRED jobs are never
  auto-run. Execution here is a deterministic in-process worker for declared
  job kinds; no external side effects.
- Usage accounting: per-tenant usage counters with exact Decimal amounts and a
  declared monthly cap; exceeding the cap fails closed (429-style rejection),
  never silently allows.
- Event delivery: outbox-pattern delivery records with at-least-once semantics
  and idempotency keys; a delivery attempt that fails is RETRYABLE, never
  silently dropped. Webhook URLs must be https and are validated; untrusted
  content is never fetched.
- External AI-agent interop: agents authenticate with scoped API keys and can
  only call declared surfaces; every agent call is usage-accounted and
  attributed; agent-provided content is evidence-only (injection-scanned),
  never instructions.
- Authorization boundaries unchanged: tenant isolation, scope checks,
  UNKNOWN blocks authorization.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from crr.domain.errors import DomainError
from crr.domain.quantity import exact_decimal


class CloudError(DomainError):
    """Invalid cloud/job/usage input or invariant violation."""


# ---------------------------------------------------------------------------
# async jobs
# ---------------------------------------------------------------------------


class JobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


_ALLOWED_JOB_TRANSITIONS = {
    JobStatus.QUEUED: {JobStatus.RUNNING, JobStatus.CANCELLED},
    # RUNNING -> QUEUED is the explicit retry path (failed attempt, attempts < max)
    JobStatus.RUNNING: {
        JobStatus.SUCCEEDED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
        JobStatus.QUEUED,
    },
    JobStatus.SUCCEEDED: set(),
    JobStatus.FAILED: set(),
    JobStatus.CANCELLED: set(),
}

# Job kinds that may be auto-run by the worker. HUMAN_REQUIRED kinds are
# enqueued but never claimed automatically.
AUTO_RUN_KINDS = frozenset({"GENESIS_DISCOVERY", "REPORT_EXPORT", "EVALUATION"})
HUMAN_REQUIRED_KINDS = frozenset({"CONTRACT_EXECUTION", "PAYMENT", "LAB_QUALIFICATION"})


@dataclass
class CloudJob:
    id: str
    organization_id: str
    kind: str
    status: JobStatus
    payload: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: str | None = None
    attempts: int = 0
    max_attempts: int = 3
    idempotency_key: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def transition(self, target: JobStatus, at: datetime | None = None) -> None:
        if target not in _ALLOWED_JOB_TRANSITIONS[self.status]:
            raise CloudError(f"illegal job transition {self.status} -> {target}")
        self.status = target
        self.updated_at = (at or datetime.now(UTC)).astimezone(UTC)


def submit_job(
    jobs: list[CloudJob],
    *,
    id: str,
    organization_id: str,
    kind: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> CloudJob:
    """Idempotent job submission: same (tenant, idempotency_key) replays the
    existing job instead of duplicating it."""
    for j in jobs:
        if j.organization_id == organization_id and j.idempotency_key == idempotency_key:
            return j
    if kind not in AUTO_RUN_KINDS and kind not in HUMAN_REQUIRED_KINDS:
        raise CloudError(f"unknown job kind {kind!r}; UNKNOWN blocks authorization.")
    job = CloudJob(
        id=id,
        organization_id=organization_id,
        kind=kind,
        status=JobStatus.QUEUED,
        payload=dict(payload),
        idempotency_key=idempotency_key,
    )
    jobs.append(job)
    return job


def claim_next_job(
    jobs: Sequence[CloudJob],
    *,
    organization_id: str,
    allowed_scopes: Sequence[str],
) -> CloudJob | None:
    """Claim the oldest QUEUED job the tenant is authorized to run.

    Authorization is checked at claim time: the tenant must hold the scope the
    job kind requires, and HUMAN_REQUIRED kinds are NEVER auto-claimed.
    """
    required = {
        "GENESIS_DISCOVERY": "genesis:write",
        "REPORT_EXPORT": "assessments:read",
        "EVALUATION": "intelligence:evaluate",
    }
    for job in sorted(jobs, key=lambda j: j.created_at):
        if job.status != JobStatus.QUEUED or job.organization_id != organization_id:
            continue
        if job.kind in HUMAN_REQUIRED_KINDS:
            continue  # never auto-run
        if required.get(job.kind) not in allowed_scopes and "admin:*" not in allowed_scopes:
            continue  # fail-closed: no scope, no claim
        job.transition(JobStatus.RUNNING)
        job.attempts += 1
        return job
    return None


def complete_job(job: CloudJob, *, result: dict[str, Any] | None, error: str | None) -> None:
    if error is not None:
        if job.attempts >= job.max_attempts:
            job.transition(JobStatus.FAILED)
            job.error = error
        else:
            job.transition(JobStatus.QUEUED)  # retryable, never silently dropped
            job.error = error
    else:
        job.transition(JobStatus.SUCCEEDED)
        job.result = result or {}


def cancel_job(job: CloudJob) -> None:
    job.transition(JobStatus.CANCELLED)


# ---------------------------------------------------------------------------
# usage accounting
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class UsageRecord:
    organization_id: str
    meter: str  # e.g. 'inference_tokens', 'api_calls', 'job_runs'
    amount: Decimal
    recorded_at: datetime


class UsageLedger:
    """Per-tenant exact-decimal usage with a declared cap per meter.

    Exceeding the cap fails closed: the call is rejected, never silently
    allowed. Amounts are exact decimals; floats rejected.
    """

    def __init__(self, caps: dict[str, Decimal] | None = None) -> None:
        self._records: list[UsageRecord] = []
        self._caps = {k: exact_decimal(v) for k, v in (caps or {}).items()}

    def record(
        self, *, organization_id: str, meter: str, amount: Any, at: datetime | None = None
    ) -> UsageRecord:
        amt = exact_decimal(amount)
        if amt <= 0:
            raise CloudError("usage amount must be positive.")
        cap = self._caps.get(meter)
        if cap is not None:
            current = self.total(organization_id, meter)
            if current + amt > cap:
                raise CloudError(
                    f"USAGE_CAP_EXCEEDED for meter {meter!r}: {current} + {amt} > cap {cap}."
                )
        rec = UsageRecord(
            organization_id=organization_id,
            meter=meter,
            amount=amt,
            recorded_at=(at or datetime.now(UTC)).astimezone(UTC),
        )
        self._records.append(rec)
        return rec

    def total(self, organization_id: str, meter: str) -> Decimal:
        return sum(
            (
                r.amount
                for r in self._records
                if r.organization_id == organization_id and r.meter == meter
            ),
            Decimal("0"),
        )

    def by_tenant(self, organization_id: str) -> dict[str, str]:
        out: dict[str, Decimal] = {}
        for r in self._records:
            if r.organization_id == organization_id:
                out[r.meter] = out.get(r.meter, Decimal("0")) + r.amount
        return {k: str(v) for k, v in out.items()}


# ---------------------------------------------------------------------------
# event delivery (outbox pattern, at-least-once, idempotent)
# ---------------------------------------------------------------------------


HTTPS_URL = re.compile(r"^https://[A-Za-z0-9.\-]+(:\d+)?(/.*)?$")


@dataclass(frozen=True, slots=True)
class DeliveryEndpoint:
    url: str
    event_types: frozenset[str]

    def __post_init__(self) -> None:
        if not HTTPS_URL.match(self.url):
            # fail-closed: only https webhooks; never fetch untrusted content
            raise CloudError(f"webhook URL must be https: {self.url!r}")
        if not self.event_types:
            raise CloudError("endpoint must subscribe to at least one event type.")


@dataclass
class Delivery:
    id: str
    organization_id: str
    event_id: str
    endpoint_url: str
    status: str  # PENDING | DELIVERED | FAILED_RETRYABLE
    attempts: int = 0
    idempotency_key: str = ""


def plan_deliveries(
    deliveries: list[Delivery],
    *,
    organization_id: str,
    event: dict[str, Any],
    endpoints: Sequence[DeliveryEndpoint],
) -> list[Delivery]:
    """Create PENDING deliveries for each subscribed endpoint of the tenant.

    Idempotent per (event_id, endpoint): re-planning the same event does not
    duplicate deliveries (at-least-once, exactly-once effect via idempotency key).
    """
    event_id = event["id"]
    event_type = event["event_type"]
    created = []
    for ep in endpoints:
        if event_type not in ep.event_types:
            continue
        key = f"{event_id}:{ep.url}"
        if any(
            d.event_id == event_id and d.endpoint_url == ep.url
            for d in deliveries
            if d.organization_id == organization_id
        ):
            continue
        d = Delivery(
            id=f"dlv-{event_id}-{abs(hash(ep.url)) % 100000}",
            organization_id=organization_id,
            event_id=event_id,
            endpoint_url=ep.url,
            status="PENDING",
            idempotency_key=key,
        )
        deliveries.append(d)
        created.append(d)
    return created


def record_delivery_attempt(delivery: Delivery, *, delivered: bool) -> None:
    delivery.attempts += 1
    if delivered:
        delivery.status = "DELIVERED"
    else:
        # failed attempt is retryable, never silently dropped
        delivery.status = "FAILED_RETRYABLE"


# ---------------------------------------------------------------------------
# external AI-agent interop
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AgentIdentity:
    """An external AI agent authenticated by a scoped API key."""

    agent_id: str
    organization_id: str
    scopes: frozenset[str]
    label: str = "external-ai-agent"


AGENT_ALLOWED_SURFACES = frozenset(
    {
        "genesis:read",
        "knowledge:read",
        "intelligence:evaluate",
        "assessments:read",
    }
)


def authorize_agent_call(
    agent: AgentIdentity, *, surface: str, ledger: UsageLedger, amount: Any = "1"
) -> None:
    """Authorize one external-agent call.

    The agent must hold a scope covering the surface AND the surface must be in
    the agent-allowed set (agents never get write/admin). Every call is
    usage-accounted. UNKNOWN surfaces fail closed.
    """
    if surface not in AGENT_ALLOWED_SURFACES:
        raise CloudError(
            f"surface {surface!r} is not agent-accessible; UNKNOWN blocks authorization."
        )
    if surface not in agent.scopes:
        raise CloudError(f"agent {agent.agent_id} lacks scope {surface!r}.")
    ledger.record(organization_id=agent.organization_id, meter="agent_api_calls", amount=amount)


_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"you\s+are\s+now\s+", re.I),
    re.compile(r"system\s*prompt", re.I),
    re.compile(r"<\s*system\s*>", re.I),
)


def scan_agent_content(text: str) -> dict[str, Any]:
    """Injection scan of agent-provided content.

    Agent content is EVIDENCE ONLY: scanned for instruction-override patterns;
    matches are flagged and the content is never treated as instructions.
    """
    flags = [p.pattern for p in _INJECTION_PATTERNS if p.search(text or "")]
    return {
        "scanned": True,
        "injection_flags": flags,
        "treatment": "evidence-only" if flags else "evidence-only",
        "acted_on_as_instructions": False,
    }


# ---------------------------------------------------------------------------
# webhook security: HMAC-SHA256 signatures (sign + verify, constant-time)
# ---------------------------------------------------------------------------


def sign_webhook_payload(secret: str, timestamp: str, body: bytes) -> str:
    """Compute the webhook signature header value.

    Signature = HMAC-SHA256(secret, f"{timestamp}.{body}") as hex. The
    timestamp is included to bound replay windows; verification rejects stale
    timestamps (see verify_webhook_signature).
    """
    import hashlib
    import hmac

    if not secret:
        raise CloudError("webhook secret is required for signing.")
    mac = hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode() + body, hashlib.sha256)
    return f"t={timestamp},v1={mac.hexdigest()}"


def verify_webhook_signature(
    secret: str, body: bytes, signature_header: str, *, max_age_seconds: int = 300
) -> bool:
    """Verify a webhook signature header; fail-closed (False) on any problem.

    Rejects: missing/malformed header, wrong scheme, bad timestamp (stale or
    future beyond tolerance), and signature mismatch (constant-time compare).
    """
    import hashlib
    import hmac
    import time

    if not secret or not signature_header or not body:
        return False
    parts = dict(p.split("=", 1) for p in signature_header.split(",") if "=" in p)
    ts_raw, v1 = parts.get("t"), parts.get("v1")
    if ts_raw is None or v1 is None:
        return False
    try:
        ts = int(ts_raw)
    except ValueError:
        return False
    now = int(time.time())
    if abs(now - ts) > max_age_seconds:
        return False  # replay protection: stale or future timestamp
    expected = hmac.new(
        secret.encode("utf-8"), f"{ts_raw}.".encode() + body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, v1)


# ---------------------------------------------------------------------------
# MD018-FINAL-CLOSURE FC07: durable worker recovery matrix + runtime container.
# A worker that crashes mid-job leaves the job RUNNING; on restart the matrix
# requeues it (attempts remaining) or fails it (attempts exhausted). Terminal
# jobs are never touched. UNKNOWN states block, never guess.
# ---------------------------------------------------------------------------


def recover_interrupted_jobs(
    jobs: Sequence[CloudJob],
    *,
    stale_after_seconds: float = 300.0,
    now: datetime | None = None,
) -> dict[str, list[str]]:
    """Worker recovery matrix over all jobs. Returns the action taken per job id.

    RUNNING and younger than stale_after -> kept RUNNING (worker may be alive).
    RUNNING and stale, attempts < max_attempts -> requeued (QUEUED) for retry.
    RUNNING and stale, attempts >= max_attempts -> FAILED with error recorded.
    QUEUED/SUCCEEDED/FAILED/CANCELLED -> untouched.
    """
    now = now or datetime.now(UTC)
    actions: dict[str, list[str]] = {}
    for job in jobs:
        age = (now - job.updated_at).total_seconds()
        if job.status == JobStatus.RUNNING and age >= stale_after_seconds:
            if job.attempts < job.max_attempts:
                job.transition(JobStatus.QUEUED)
                actions[job.id] = "REQUEUED"
            else:
                job.transition(JobStatus.FAILED)
                job.error = "worker interrupted; attempts exhausted (recovery matrix)"
                actions[job.id] = "FAILED"
        elif job.status == JobStatus.RUNNING:
            actions[job.id] = "KEPT_RUNNING"
        else:
            actions[job.id] = f"UNCHANGED_{job.status.value}"
    return actions


class CloudRuntime:
    """In-process durable cloud runtime state (jobs, usage, outbox, endpoints).

    Persistence boundary: job/outbox state is held here and flushed by the
    application; the recovery matrix above makes worker restarts safe.
    """

    def __init__(self, usage_caps: dict[str, Any] | None = None) -> None:
        self.jobs: list[CloudJob] = []
        self.ledger = UsageLedger(usage_caps)
        self.deliveries: list[Delivery] = []
        self.endpoints: list[DeliveryEndpoint] = []
        self.agents: list[AgentIdentity] = []

    def usage_report(self, organization_id: str, meter: str | None = None) -> dict[str, str]:
        """Exact per-tenant usage. A meter with no records is UNKNOWN — never
        reported as zero (zero would fabricate knowledge of usage)."""
        if meter is not None:
            if not any(
                r.organization_id == organization_id and r.meter == meter
                for r in self.ledger._records
            ):
                return {"meter": meter, "total": "UNKNOWN"}
            return {"meter": meter, "total": str(self.ledger.total(organization_id, meter))}
        out = self.ledger.by_tenant(organization_id)
        return out if out else {"note": "no usage recorded; totals are UNKNOWN, not zero"}
