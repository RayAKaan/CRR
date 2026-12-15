#!/usr/bin/env python3
"""MD018 Journey C demo — economically directed investigation, consumed through
the public HTTP API only (stdlib urllib, zero CRR imports).

Journey: create a standing industrial intent -> open a discovery session ->
run the deterministic discovery loop (Core evaluation, classified hypotheses,
coverage disclosure) -> open an investigation budget -> plan actions with
caller-declared scenario bounds (EVSI-style conservative lower bound, no
invented probabilities) -> reserve budget atomically (idempotent key) ->
settle (consume) -> human decision receipt -> verify persisted state.

Every step asserts meaningful persisted state. Exit 0 only if all steps pass.
Env: CRR_BASE_URL (default http://127.0.0.1:8390), CRR_API_KEY.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid
from decimal import Decimal

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390").rstrip("/")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
TAG = uuid.uuid4().hex[:8]

FAILED = []


def call(
    method: str, path: str, body: dict | None = None, key: str | None = None
) -> tuple[int, dict]:
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {KEY}",
            "Content-Type": "application/json",
            **({"Idempotency-Key": key} if key else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            return exc.code, json.loads(raw)
        except Exception:
            return exc.code, {"raw": raw}


def step(n: int, name: str, ok: bool, detail: str) -> None:
    print(f"  step {n:2d} [{'PASS' if ok else 'FAIL'}] {name} — {detail}")
    if not ok:
        FAILED.append(name)


def main() -> int:
    print(f"MD018 Genesis Journey C demo — base={BASE} tag={TAG}")

    # 1. standing industrial intent (Package 08)
    code, r = call(
        "POST",
        "/v1/genesis/intents",
        {
            "id": f"int_{TAG}",
            "objective_text": (
                "Discover supported uses for demo HDPE offcut; decide what is worth investigating"
            ),
            "economic_perspective": "SUPPLIER",
            "currency": "SAR",
            "time_horizon_days": 60,
            "investigation_budget": {"total_amount": "500"},
        },
    )
    step(
        1,
        "create industrial intent",
        code == 200 and r["data"]["status"] == "ACTIVE",
        f"intent {r['data']['id'] if code == 200 else r}",
    )

    # 2. discovery session from the intent
    code, r = call(
        "POST",
        "/v1/genesis/sessions",
        {
            "id": f"ses_{TAG}",
            "intent_id": f"int_{TAG}",
            "bounds": {"max_depth": 2, "max_hypotheses": 100},
        },
        key=f"ses-{TAG}",
    )
    step(
        2,
        "open resumable discovery session",
        code == 200
        and r.get("data", {}).get("objective", {}).get("compiler") == "CRR_OBJECTIVE_COMPILER_V1",
        f"session {f'ses_{TAG}'}",
    )

    # 3. run the deterministic discovery loop
    code, r = call("POST", f"/v1/genesis/sessions/ses_{TAG}/run")
    d = r.get("data", {})
    step(
        3,
        "run discovery loop (Core evaluation + classification)",
        code == 200 and d.get("supported", 0) >= 1 and "disclosure" in d.get("coverage", {}),
        f"supported={d.get('supported')} rejected={d.get('rejected')} "
        f"unresolved={d.get('unresolved')}",
    )
    prog = d.get("programme_id", "")

    # 4. hypotheses persisted and classified
    code, r = call("GET", f"/v1/genesis/sessions/ses_{TAG}/hypotheses")
    hyps = r.get("data", [])
    kinds = {h["hypothesis_kind"] for h in hyps}
    step(
        4,
        "hypotheses persisted with SUPPORTED/REJECTED classes",
        code == 200 and any(h["status"] == "SUPPORTED" for h in hyps),
        f"{len(hyps)} hypotheses kinds={sorted(kinds)}",
    )

    # 5. open investigation budget
    code, r = call(
        "POST",
        "/v1/genesis/budgets",
        {"id": f"bud_{TAG}", "currency": "SAR", "total_amount": "500", "session_id": f"ses_{TAG}"},
    )
    step(
        5,
        "open investigation budget",
        code == 200 and r["data"]["remaining_amount"] == "500",
        f"remaining={r.get('data', {}).get('remaining_amount')}",
    )

    # 6. plan investigations with declared scenario bounds (no invented probabilities)
    code, r = call(
        "POST",
        f"/v1/genesis/sessions/ses_{TAG}/plan",
        {
            "actions": ["RETRIEVAL", "EXPERT_REVIEW", "LAB_QUALIFICATION_PROPOSAL"],
            "budget_id": f"bud_{TAG}",
            "scenarios": [
                {
                    "label": "optimistic",
                    "decision_value_after": "1000",
                    "decision_value_before": "800",
                },
                {
                    "label": "pessimistic",
                    "decision_value_after": "810",
                    "decision_value_before": "800",
                },
            ],
        },
    )
    planned = r.get("data", {}).get("planned", [])
    top = planned[0] if planned else {}
    step(
        6,
        "rank actions by declared net-value lower bound",
        code == 200
        and top.get("action_type") == "RETRIEVAL"
        and Decimal(top.get("net_value_lower_bound", "-999")) == Decimal("5"),
        f"top={top.get('action_type')} net_lb={top.get('net_value_lower_bound')}",
    )

    # 7. abstention without declared bounds
    code, r = call("POST", f"/v1/genesis/sessions/ses_{TAG}/plan", {"actions": ["RETRIEVAL"]})
    abst = r.get("data", {}).get("planned", [])
    step(
        7,
        "policy abstains (STOP) without declared bounds",
        code == 200 and abst and abst[-1]["action_type"] == "STOP",
        abst[-1]["rationale"][:80] if abst else "none",
    )

    # 8. atomic idempotent budget reservation for the top action
    idem = f"res-{TAG}"
    code, r = call("POST", f"/v1/genesis/budgets/bud_{TAG}/reserve", {"amount": "5"}, key=idem)
    ok1 = code == 200 and r.get("data", {}).get("status") == "RESERVED"
    code2, r2 = call("POST", f"/v1/genesis/budgets/bud_{TAG}/reserve", {"amount": "5"}, key=idem)
    step(
        8,
        "reserve budget atomically; duplicate key replays",
        ok1 and code2 == 200 and r2.get("data", {}).get("id") == r.get("data", {}).get("id"),
        f"reservation {r.get('data', {}).get('id')}",
    )

    # 9. over-budget reservation fails closed
    code, r = call(
        "POST", f"/v1/genesis/budgets/bud_{TAG}/reserve", {"amount": "600"}, key=f"res2-{TAG}"
    )
    step(
        9,
        "over-budget reservation rejected (fail-closed)",
        code == 409 and r["error"]["code"] == "BUDGET_EXCEEDED",
        f"http={code} code={r.get('error', {}).get('code')}",
    )

    # 10. settle (consume) the reservation
    code, r = call("POST", "/v1/genesis/budgets/settle", {"idempotency_key": idem, "consume": True})
    code_b, rb = call("GET", f"/v1/genesis/budgets/bud_{TAG}")
    step(
        10,
        "settle reservation as consumed; budget ledger exact",
        code == 200
        and rb["data"]["consumed_amount"] == "5"
        and rb["data"]["remaining_amount"] == "495",
        f"consumed={rb.get('data', {}).get('consumed_amount')} "
        f"remaining={rb.get('data', {}).get('remaining_amount')}",
    )

    # 11. human decision receipt on the programme
    code, r = call(
        "POST",
        f"/v1/genesis/programmes/{prog}/receipt",
        {
            "id": f"rec_{TAG}",
            "decision": "APPROVED",
            "rationale": (
                "Top-ranked supported hypotheses rest on Core evaluation; "
                "the investigation plan is economically ordered."
            ),
        },
    )
    step(
        11,
        "human decision receipt (Genesis never self-approves)",
        code == 200 and r.get("data", {}).get("approver_actor_id"),
        f"decision={r.get('data', {}).get('decision')} "
        f"by {r.get('data', {}).get('approver_actor_id')}",
    )

    # 12. verify persisted programme + episode + value ledger
    code, rp = call("GET", f"/v1/genesis/programmes/{prog}")
    code_e, re_ = call("GET", f"/v1/genesis/episodes/{d.get('episode_id', '')}")
    code_v, rv = call("GET", "/v1/genesis/value")
    step(
        12,
        "programme DECIDED; episode + value ledger persisted",
        rp.get("data", {}).get("status") == "DECIDED"
        and re_.get("data", {}).get("outcome", {}).get("supported", 0) >= 1
        and any(
            v.get("opportunity_ref", {}).get("session_id") == f"ses_{TAG}"
            for v in rv.get("data", [])
        ),
        f"programme={rp.get('data', {}).get('status')} "
        f"episode.supported={re_.get('data', {}).get('outcome', {}).get('supported')} "
        f"value_records={len(rv.get('data', []))}",
    )

    print(f"\n=== MD018 GENESIS JOURNEY C: {12 - len(FAILED)}/12 PASS, {len(FAILED)} FAIL ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
