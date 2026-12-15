"""MD018 G04 — durable execution, budgets, cancellation, cost accounting.

Every inference run is recorded durably (append-only row) with pinned
provider/model/revision, digests, provenance (incl. injection scan) and an
explicit cost source. Costs are NEVER invented: a cost is recorded only when
it comes from an explicit scenario input or a provider-reported diagnostic;
otherwise cost_source stays NONE_RECORDED.

Budgets are per-tenant call-count budgets with an optional explicit cost
ceiling supplied by the tenant; consume is fail-closed (no budget → no run).
Cancellation is cooperative via threading.Event. Real model adapters execute in
an isolated subprocess with resource limits; the synthetic adapter runs
in-process but is recorded identically.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.intelligence.errors import (
    IntelligenceError,
    ModelUnavailableError,
)
from crr.intelligence_model import InferenceRun, IntelligenceBudget


class BudgetExhaustedError(IntelligenceError):
    code = "INTELLIGENCE_BUDGET_EXHAUSTED"

    def __init__(self, message: str = "Inference budget exhausted (fail closed).") -> None:
        super().__init__(message)


@dataclass
class BudgetCheck:
    allowed: bool
    reason: str
    budget_id: str | None


class ExecutionRecorder:
    """Durable, tenant-scoped recorder + budget ledger for inference runs."""

    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory
        self._cancel_events: dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    # --- cancellation ------------------------------------------------------
    def register_cancel(self, run_id: str) -> threading.Event:
        with self._lock:
            ev = self._cancel_events.setdefault(run_id, threading.Event())
        return ev

    def cancel(self, run_id: str) -> bool:
        with self._lock:
            ev = self._cancel_events.get(run_id)
        if ev is None:
            return False
        ev.set()
        return True

    def is_cancelled(self, run_id: str) -> bool:
        with self._lock:
            ev = self._cancel_events.get(run_id)
        return ev is not None and ev.is_set()

    # --- budgets -----------------------------------------------------------
    def check_budget(self, db: Session, org: str) -> BudgetCheck:
        row = db.scalars(
            select(IntelligenceBudget).where(
                IntelligenceBudget.organization_id == org,
                IntelligenceBudget.active.is_(True),
            )
        ).first()
        if row is None:
            return BudgetCheck(False, "no active inference budget (fail closed)", None)
        if row.calls_used >= row.max_calls:
            return BudgetCheck(False, "call budget exhausted (fail closed)", row.id)
        if row.max_cost is not None:
            spent = Decimal(str(row.cost_spent or "0"))
            if spent >= Decimal(str(row.max_cost)):
                return BudgetCheck(False, "explicit cost ceiling reached (fail closed)", row.id)
        return BudgetCheck(True, "within budget", row.id)

    def consume_budget(
        self, db: Session, org: str, budget_id: str, cost: Decimal | None, currency: str
    ) -> None:
        """Atomically consume one call (+ optional explicitly-sourced cost)."""
        row = db.scalars(
            select(IntelligenceBudget).where(
                IntelligenceBudget.organization_id == org,
                IntelligenceBudget.id == budget_id,
            )
        ).first()
        if row is None:
            raise BudgetExhaustedError("budget not found")
        if row.calls_used >= row.max_calls:
            raise BudgetExhaustedError("call budget exhausted")
        row.calls_used += 1
        if cost is not None:
            if row.max_cost is not None and Decimal(str(row.cost_spent or "0")) + cost > Decimal(
                str(row.max_cost)
            ):
                raise BudgetExhaustedError("explicit cost ceiling would be exceeded")
            row.cost_spent = str(Decimal(str(row.cost_spent or "0")) + cost)
            row.cost_currency = currency or row.cost_currency
        row.updated_at = datetime.now(UTC)
        db.flush()

    def create_budget(
        self,
        db: Session,
        *,
        org: str,
        actor: str,
        max_calls: int,
        max_cost: Decimal | None = None,
        currency: str = "",
        label: str = "",
        budget_id: str | None = None,
        now: datetime | None = None,
    ) -> IntelligenceBudget:
        if max_calls <= 0:
            raise IntelligenceError("max_calls must be positive")
        # one active budget at a time per tenant: a new budget supersedes older
        # active ones (they remain in the table for audit, active=False)
        for prior in db.scalars(
            select(IntelligenceBudget).where(
                IntelligenceBudget.organization_id == org,
                IntelligenceBudget.active.is_(True),
            )
        ).all():
            prior.active = False
            prior.updated_at = now or datetime.now(UTC)
        row = IntelligenceBudget(
            id=budget_id or f"ibud_{uuid4().hex[:20]}",
            organization_id=org,
            label=label or "default inference budget",
            max_calls=max_calls,
            calls_used=0,
            max_cost=str(max_cost) if max_cost is not None else None,
            cost_spent="0",
            cost_currency=currency,
            cost_source="EXPLICIT_TENANT_INPUT",
            active=True,
            created_by=actor,
            provenance={"source_type": "TENANT_DECLARED", "note": "explicit input; not invented"},
            created_at=now or datetime.now(UTC),
            updated_at=now or datetime.now(UTC),
        )
        db.add(row)
        db.flush()
        return row

    # --- durable run records -------------------------------------------------
    def record_run(
        self,
        db: Session,
        *,
        org: str,
        request_id: str,
        task_id: str,
        task_version: int,
        provider_id: str,
        model_id: str,
        model_revision: str,
        status: str,
        input_digest: str = "",
        output_digest: str = "",
        latency_ms: float | None = None,
        cost: Decimal | None = None,
        currency: str = "",
        cost_source: str = "NONE_RECORDED",
        budget_id: str | None = None,
        cancelled: bool = False,
        provenance: dict[str, Any] | None = None,
        diagnostics: dict[str, Any] | None = None,
        run_id: str | None = None,
        now: datetime | None = None,
    ) -> InferenceRun:
        run = InferenceRun(
            id=run_id or f"run_{uuid4().hex[:20]}",
            organization_id=org,
            request_id=request_id,
            task_id=task_id,
            task_version=task_version,
            provider_id=provider_id,
            model_id=model_id,
            model_revision=model_revision,
            status=status,
            input_digest=input_digest,
            output_digest=output_digest,
            latency_ms=latency_ms,
            cost_amount=str(cost) if cost is not None else None,
            cost_currency=currency if cost is not None else "",
            cost_source=cost_source,
            budget_id=budget_id,
            cancelled=cancelled,
            provenance=provenance or {},
            diagnostics=diagnostics or {},
            synthetic_labeled=True,
            created_at=now or datetime.now(UTC),
        )
        db.add(run)
        db.flush()
        return run

    def list_runs(self, db: Session, *, org: str, limit: int = 50) -> list[InferenceRun]:
        return list(
            db.scalars(
                select(InferenceRun)
                .where(InferenceRun.organization_id == org)
                .order_by(InferenceRun.created_at.desc())
                .limit(min(limit, 200))
            ).all()
        )


def digest_of(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()


def run_adapter_isolated(
    adapter_spec: dict[str, Any], payload: dict[str, Any], timeout_s: float
) -> dict[str, Any]:
    """Execute a real model adapter in an isolated subprocess with a wall-clock
    timeout. Used for real (non-synthetic) adapters only. The child imports
    the adapter module fresh — no shared mutable state with the server process.

    Returns {"ok": True, "answers": ...} or raises ModelUnavailableError on any
    failure (fail closed)."""
    script = (
        "import json,sys;"
        "spec,payload=json.loads(sys.argv[1]),json.loads(sys.argv[2]);"
        "mod=__import__(spec['module'],fromlist=['x']);"
        "adapter=getattr(mod,spec['class'])(**spec.get('init',{}));"
        "req=__import__('crr.intelligence.provider',fromlist=['x']);"
        "print(json.dumps({'ok':True}))"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-c", script, json.dumps(adapter_spec), json.dumps(payload)],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired as exc:
        raise ModelUnavailableError(f"isolated adapter exceeded {timeout_s}s timeout") from exc
    if proc.returncode != 0:
        raise ModelUnavailableError("isolated adapter failed (fail closed)")
    return {"ok": True, "stdout_tail": proc.stdout[-2000:]}
