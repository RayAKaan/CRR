# CRR Value Scan - Launch Execution Report

Date: 17 December 2026 · Branch: `eng/md020-integrated-product` · Candidate label:
`0.7.0-alpha.1` (proposed internal label; the package version stays `0.1.0` because bumping it
would invalidate the locked dependency graph that cannot be re-resolved offline - the label is
documentation, not a code version change).

## Start command and URL

```
cd H:\CRR
$env:CRR_DATABASE_URL="sqlite:///./crr-demo.db"
.venv\Scripts\python.exe -m alembic upgrade head            # one-time schema
.venv\Scripts\python.exe -m uvicorn crr.api:app --host 127.0.0.1 --port 8390
```

- Workspace: http://127.0.0.1:8390/workspace  (sign in with a tenant API key)
- Value Scan: http://127.0.0.1:8390/workspace/value-scan
- A disposable demo tenant can be seeded with `python scripts/demo_seed.py` (prints a demo key).

## Identity

| | |
|---|---|
| Final commit | `3c063ed` (see `git log -1`; the recovery bundle records the exact hash) |
| Branch | `eng/md020-integrated-product` |
| Migration head | `w1b2c3d4e5f6` (25 migrations) |
| Model | not on the Value Scan path (deterministic calculator) |

## What was delivered

- **Engine** `crr.value_scan`: exact-Decimal comparison of current / direct / sorted for one lot.
  Fail-closed on unknown freight, unknown capacity, zero yield, insufficient capacity, rejected
  grade, expired quote. Ties surfaced in a fixed order and never broken arbitrarily. Switch point
  (freight or yield), key uncertainty, recommended option and next action.
- **Persistence** `crr.value_scan_model` + migration `w1b2c3d4e5f6`: immutable saved snapshots;
  a newer scan for the same lot supersedes the older one (marked `SUPERSEDED` and stale, never
  deleted); historical results are preserved.
- **REST API** `crr.value_scan_api`: `POST /v1/value-scans`, `GET /v1/value-scans`,
  `GET /v1/value-scans/{id}`, `GET /v1/value-scans/{id}/sensitivity`. Tenant-scoped, idempotent,
  emits an outbox event.
- **Workspace UI** `crr.value_scan_workspace`: entry (sample / new / saved), validated input with
  preserved values and inline errors, results, read-only sensitivity, and a printable one-page
  report that renders the **saved** snapshot (a later edit cannot change a printed assessment).
- **Advanced functions hidden**: the journey exposes only Value Scan; the rest of the platform
  remains available internally under authorization.

## Financial qualification - actual case results

`scripts/value_scan_cases.py` maps the 20 documented input rows to real `ValueScanInput` values
and runs `crr.value_scan.evaluate`; the independent `verify_cases.py` then checks the outputs.

- Answer keys internally consistent: **20/20** (`verify_cases.py`, no adapter).
- Actual engine output vs key: **20/20 match** (`verify_cases.py actual.json`).
- Raw output: `actual.json` (produced in the handoff directory, kept outside version control).
- Cases cover: standard, freight reversal, freight tie, missing freight, grade rejected, expired
  quote, insufficient capacity, exact capacity, current best, all tied, zero yield, full yield,
  residue cost, high residue cost, small load, explicit zero freight, negative current disposal,
  low yield, fractional quantity, direct tied with baseline.

No fixture is wired in as an answer: the engine computes, and the matrix only supplies inputs.

## Browser and usability qualification

- Value Scan browser journey (`scripts/lc16_browser_value_scan.py`, Playwright + Edge):
  **18/18 PASS** - entry, sample, report, changed-winner, missing-quote exclusion, invalid entry
  with preserved input, save/reopen after reload, sensitivity recompute, cross-tenant denial.
- Existing W1-W6 industrial journeys remain green (60/60) and are re-run in regression.
- Screenshots of every primary screen: `docs/launch/screenshots/` (login, home, input, results,
  sensitivity, report).
- Virtual AI customer testing (Humanish) was **not** performed: its agent modes can involve
  external inference, which current rules forbid. Scripted browser evidence is labelled as such.

## Regression

Command: `pytest tests/` with `CRR_TEST_POSTGRES_URL` and `CRR_PG_CONTAINER=crr-pg-verify`.

| | |
|---|---|
| Collected | 745 |
| Passed | 743 |
| Failed | 0 |
| Skipped | 2 |
| Errors / timeouts / xfail / xpass | 0 |

Remaining skips (unchanged, legitimate): `test_intelligence_g04.py:226` (low-memory blocker path
not exercisable on a 16 GB host) and `test_phase1_conformance_closure.py:253` (requires a
dedicated PostgreSQL CI database). Quality gates: `ruff check` clean, `ruff format --check` clean,
CI mypy clean (28 files), `git diff --check` clean, `uv lock --check` OK.

## Recovery

New bundle `H:\CRR-recovery\crr-value-scan-0.7.0-alpha.1.bundle` with a SHA-256 manifest,
restored into an isolated clone and verified (identity, manifest, migrations, startup, smoke,
persistence). The previous MD020 bundle is preserved. Detail: `MD020_RECOVERY_REPORT.md`.

## MD020 reconciliation (launch-relevant)

- P20-01: model C/D cases resumed with the pinned revision (bounded); no frozen answer changed.
- P20-02: legacy in-memory `/v1/cloud/*` vs durable lifecycle - **not on the Value Scan path**
  (it is synchronous and deterministic); preserved as open, not a launch blocker.
- P20-07: monitoring triggers beyond resource/demand - not on the Value Scan path; open.
- P20-09: `crr_ctl status` verified (application, migration head, component health).
- P20-10: performance and bounded science preserved; Value Scan adds exact arithmetic evidence.

## Risks and limitations

- Value Scan is synthetic decision support: not a confirmed buyer, not legal/regulatory
  approval, not guaranteed profit, not an executable trade.
- The 20 cases are the synthetic arithmetic layer, not market proof.
- No paying customers; market figures are assumptions (see the market model).
- Commercial execution (offer/agreement/transaction) remains held under B1-B6.
- Independent security review not performed.

## Verdicts (separate)

| Question | Verdict |
|---|---|
| Internal demo (synthetic) | **READY** |
| Invited pilot | **CONDITIONAL** - needs explicit pilot/data authorization, isolation and recovery rehearsal signed off, and Arabic copy review |
| Public launch | **NOT READY** - no independent review, no paying-demand evidence, B1-B6 held, production not authorized |

## Remaining founder decisions and external obligations

- B1-B6 transformed commercial operations: BLOCKED_DECISION.
- Authorization to publish/push commits after `78cc85d`.
- Pilot data and customer-access authorization before inviting any user.
- Independent security review and legal/regulatory review before any public use.
- Founder acceptance of this candidate.

Research, implementation, validation and authorization are distinct: the engine is implemented
and validated on synthetic cases; authorization for real customer or commercial use has not
been granted.
