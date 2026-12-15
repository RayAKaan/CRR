#!/usr/bin/env python3
"""MD018 G05 journey — Genesis Generative Discovery Engine (Journey B).

Public HTTP only, stdlib client. Generative inference uses the allowlisted
SYNTHETIC adapter (real Laya remains hardware-blocked); every advisory is
synthetic-labeled and durably recorded. Deterministic statuses are never
reclassified by the generative layer.

Steps:
 1  intent + session with generative bounds
 2  inference budget (explicit tenant input)
 3  discovery run -> generative advisory summary present
 4  suggestions are advisory + synthetic + pinned revision, durable run ids
 5  deterministic statuses unchanged (SUPPORTED/REJECTED/UNRESOLVED only)
 6  G02 alternatives filtered to reviewed non-speculative knowledge
 7  session state persists generative block
 8  receipt carries advisory run ids (human-only approval)
 9  session WITHOUT generative bounds -> generative is None
10  fail-closed: no budget -> generative skipped, deterministic intact
11  unauthenticated run refused (401)
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
TAG = uuid.uuid4().hex[:8]
results: list[tuple[int, bool, str]] = []


def call(method: str, path: str, body: dict | None = None, key: str | None = KEY):
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {key or ''}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def step(n: int, name: str, ok: bool, detail: str = "") -> None:
    results.append((n, ok, name))
    print(f"  step {n:2d} [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    print(f"MD018 Journey B (G05) — base={BASE} tag={TAG}")
    intent_id = f"int_b_{TAG}"
    code, r = call("POST", "/v1/genesis/intents", {
        "id": intent_id, "objective_text": f"Discover value for synthetic HDPE offcut {TAG}",
        "currency": "SAR",
    })
    step(1, "intent created", code == 200, f"code={code}")

    code, r = call("POST", "/v1/intelligence/budgets", {"max_calls": 20, "label": f"b-{TAG}"})
    step(2, "inference budget created (explicit input)", code == 200, f"code={code}")

    ses = f"ses_b_{TAG}"
    code, r = call("POST", "/v1/genesis/sessions", {
        "id": ses, "intent_id": intent_id, "bounds": {"max_depth": 2, "generative": True},
    })
    code, run = call("POST", f"/v1/genesis/sessions/{ses}/run")
    data = run.get("data", {})
    gen = data.get("generative")
    step(3, "discovery run returns generative advisory summary",
         code == 200 and gen is not None and gen.get("enabled") is True,
         f"code={code} suggestions={len(gen.get('suggestions', [])) if gen else 0}")

    ok4 = bool(gen) and gen.get("suggestions") and all(
        s.get("advisory") and s.get("synthetic_labeled")
        and s.get("model_revision") == "crr-intelligence-g04-0.1"
        and s.get("run_id")
        for s in gen["suggestions"]
    )
    step(4, "suggestions advisory+synthetic+pinned+durable run ids", ok4,
         f"runs={len(gen.get('run_ids', [])) if gen else 0}")

    code, hyps = call("GET", f"/v1/genesis/sessions/{ses}/hypotheses")
    statuses = {h["status"] for h in hyps.get("data", [])}
    step(5, "deterministic statuses unchanged", statuses <= {"SUPPORTED", "REJECTED", "UNRESOLVED"},
         f"statuses={sorted(statuses)}")

    mats = (gen or {}).get("alternatives", {}).get("MATERIAL", [])
    excluded = ("RESEARCHED_UNQUALIFIED", "SUPERSEDED", "REJECTED", "UNDER_REVIEW")
    ok6 = all(m.get("state") not in excluded for m in mats)
    step(6, "G02 alternatives reviewed non-speculative only", ok6, f"materials={len(mats)}")

    code, s = call("GET", f"/v1/genesis/sessions/{ses}")
    st = s.get("data", {}).get("state", {}).get("generative")
    step(7, "generative state persisted on session", bool(st) and st.get("enabled") is True)

    prog = data.get("programme_id")
    code, rc = call("POST", f"/v1/genesis/programmes/{prog}/receipt", {
        "id": f"rec_b_{TAG}", "decision": "APPROVED", "rationale": "reviewed synthetic advisories",
    })
    prov = rc.get("data", {}).get("provenance", {})
    step(8, "receipt carries advisory run ids (human-only)",
         code == 200 and prov.get("advisory_run_ids") == (gen or {}).get("run_ids")
         and bool(prov.get("advisory_run_ids")),
         f"code={code}")

    ses2 = f"ses_b2_{TAG}"
    call(
        "POST", "/v1/genesis/sessions",
        {"id": ses2, "intent_id": intent_id, "bounds": {"max_depth": 2}},
    )
    code, run2 = call("POST", f"/v1/genesis/sessions/{ses2}/run")
    step(9, "no generative bounds -> generative None (explicit activation)",
         code == 200 and run2.get("data", {}).get("generative") is None, f"code={code}")

    ses3 = f"ses_b3_{TAG}"
    call("POST", "/v1/genesis/sessions", {
        "id": ses3, "intent_id": intent_id, "bounds": {"max_depth": 1, "generative": True},
    })
    # exhaust the budget: create a tiny one (supersedes) then run -> generative skipped
    call("POST", "/v1/intelligence/budgets", {"max_calls": 0 + 1, "label": f"tiny-{TAG}"})
    call("POST", "/v1/intelligence/advise/durable", {
        "task_id": "material-classification", "payload": {"state_text": "x"},
    })  # consume the 1 call
    code, run3 = call("POST", f"/v1/genesis/sessions/{ses3}/run")
    g3 = run3.get("data", {}).get("generative")
    step(10, "no budget -> generative skipped, deterministic intact",
         code == 200 and g3 is not None and g3.get("run_ids") == []
         and any("budget" in s for s in g3.get("skipped", [])), f"code={code}")

    code, r = call("POST", f"/v1/genesis/sessions/{ses}/run", key="wrong")
    step(11, "unauthenticated run refused (401)", code == 401, f"code={code}")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== MD018 JOURNEY B (G05): {passed}/{len(results)} PASS ===")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
