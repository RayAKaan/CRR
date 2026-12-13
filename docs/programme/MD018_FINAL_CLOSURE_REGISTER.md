# MD018-FINAL-CLOSURE — Completion Register

Branch `release/crr-v1-candidate`. Baseline before closure work: `99037cc`
(77 unpublished commits over `origin/main` `2a782b1a`). Directive persisted
verbatim as `6a53fc9` (`docs/programme/MD018_FINAL_CLOSURE_DIRECTIVE.md`).
This register records each execution block FC00–FC11 with its commit(s), tests
and honest status. Gates A–J and the 70.11 verdicts are reported separately in
`MD018_FINAL_CLOSURE_REPORT.md` — never merged into one verdict.

## FC00 — Baseline / reconciliation
- Re-verified HEAD `99037cc`, tree `37a4a587...`, clean tree, 77 commits ahead
  of origin/main; `local-verification/` + `MD018_FINAL_RECONCILIATION.md`
  present; delivery package in `/home/user/mvp17-recovery` with matching REFS.
- Directive committed verbatim: `6a53fc9`.

## FC01 — Jev providers + runtime adapters
- Commit `2955f33`: protocol-faithful adapters behind the explicit allowlist —
  `adapters/http_generative.py` (external HTTP chat-completions: https-only or
  flagged loopback, env-var key, retry/failure classification, usage
  UNKNOWN-never-zero, CRR-side vs remote-termination semantics distinguished),
  `adapters/local_inference.py` (local worker subprocess: argv-only command,
  bounded concurrency, deadline via SIGTERM with confirmed-only-on-exit
  reporting, crash restart with limit, fixture worker `__main__`),
  `adapters/embedding.py` (POST /v1/embeddings, dimension + batch checks).
  Registry extended with the three new known keys; unapproved keys rejected.
- Tests: `tests/test_provider_adapters_fc01.py` (11 passed) — loopback fixture
  server + fixture worker subprocess only; no model weights; fixtures labeled.
- Laya load remains BLOCKED on < 8 GB VPS (gate preserved, never retried).

## FC02 — Genesis discovery lifecycle: 8 user modes + resumable state
- Commit `d9aac65`: `DiscoverySession.mode` (EXPLORE/EXPLOIT/INVESTIGATE/
  COMPARE/PLAN/SIMULATE/REVIEW/LEARN; unknown rejected 422), persistent
  ACTIVE↔PAUSED→COMPLETED/STOPPED state machine with pause/resume/stop
  endpoints; STOP requires an explicit economic justification; REVIEW is
  read-only; LEARN fails closed without permission; SIMULATE/COMPARE carry the
  SYNTHETIC label (never EVSI). Migration `u9v0w1x2y3z4` adds the column.
- Tests: `tests/test_genesis_modes_fc02.py` (6 passed).

## FC03 — Economic investigation orchestration
- Commit `5292d2b`: `orchestrate_investigation()` + POST
  `/v1/genesis/sessions/{id}/investigate` — Genesis itself calls exact-Fraction
  Bayes EVSI per action, the bounded sequential policy, the exact portfolio
  optimizer, the economically-justified STOP rule and the atomic budget
  lifecycle (idempotent reserve on proceed; explicit justified STOP, no spend,
  otherwise). Idempotency-Key required; distributions must sum to exactly 1.
- Tests: `tests/test_genesis_investigate_fc03.py` (4 passed) incl. call spies
  proving each subsystem is actually invoked and a hand-computed EVSI check.

## FC04 — Core / knowledge / Qualification Capital integration
- Commit `10e9741`: integration proof — discovery runs attach persisted
  qualification-gap assessments computed from knowledge+evidence; unqualified
  entries never authoritative; exact-decimal processor cost-per-conforming-
  output with conservation and participant/gap economics with honesty bounds.
- Tests: `tests/test_fc04_fc05_integration.py` (3 passed, shared with FC05).

## FC05 — Learning pipeline
- Same commit `10e9741`: run persists a permission-gated learning episode
  with justified stopping, attributable rejection causes (negative knowledge),
  cross-tenant sharing off, and distinct-stage value attribution.
- Existing `test_discovery_network_g08.py`, `test_genesis_g05.py` remain green
  (also exercised by stage LEARN-01).

## FC06 — Workspace: working controls on all 17 sections
- Commit `8581129`: every non-held section renders real forms posting to
  server-side authorized actions (Genesis sessions in 8 modes, intents,
  resource states, demands, capabilities, budgets+reservations, declared
  monitoring watches, qualification drafts, human decision receipts,
  synthetic knowledge entries, value CSV export, OpenAPI check, key
  revocation). Role checks enforced per POST (navigation is not authz); held
  B1–B6 sections keep the explicit BLOCKED_DECISION notice.
- Tests: `tests/test_workspace_controls_fc06.py` (7 passed).
- Browser tests: stage BROWSER-01 BLOCKED unless a BROWSER dependency
  (playwright) is registered — registered in
  `local-verification/hardware_dependent_tests.json`, never silently omitted.

## FC07 — Cloud durable execution + interop
- Commit `c806450`: mounted `/v1/cloud/*` API — idempotent job submit,
  scope-checked claim (HUMAN_REQUIRED never auto-claimed), legal
  transitions, worker recovery matrix (`recover_interrupted_jobs`: stale
  RUNNING requeued or failed, terminal untouched), usage accounting
  (UNKNOWN never zero, caps fail closed), full webhook outbox (https-only,
  idempotent planning, retryable failures), agent interop (authorized,
  injection-scanned, usage-attributed), and synthetic labeled
  ERP/MES/QMS/LIMS fixtures at `/v1/interop/fixtures/*`.
- Tests: `tests/test_cloud_fc07.py` (6 passed).

## FC08 — Simulation + benchmarks through application services
- Commit `3ef65b9`: `/v1/simulation/*` and `/v1/benchmarks/*` endpoints run
  the frozen suite (200 cases), leak scan, scaling workload and arms A–G
  through the service layer, scope-gated and synthetic-labeled. Arms without
  generative inference carry BLOCKED / PARTIAL-deterministic-variant
  classifications — never full-arm labels. `/v1/benchmarks/repeat` proves
  byte-stable digests across consecutive runs.
- Tests: `tests/test_simulation_api_fc08.py` (4 passed).

## FC09 — System assurance: full PG regression in bounded batches
- `local-verification/verify.py` REGRESSION-PG now runs **every** test file
  (76) in bounded chunks under `CRR_TEST_POSTGRES_URL`, recording the full
  per-file inventory — no denominator reduction. Latest full run recorded in
  `local-verification/results.json` (see FC10).
- Full PG regression via the unified runner: **82 test files in 7 bounded
  chunks, 663 passed, 0 failed, 0 skipped**, full per-file inventory in
  `local-verification/results.json` (stage REGRESSION-PG). SQLite regression:
  81 files, 636 passed, 0 failed, 1 skipped (the skip is the PG-gated test,
  which passes under PG — 0 skipped there).

## FC10 — Local verification package: unified resumable runner
- `verify.py` extended: stages PREREQ, INSTALL, MIGRATE-SQLITE,
  REGRESSION-SQLITE, REGRESSION-PG (full inventory), FROZEN-CASES, BENCHMARKS,
  BENCH-01, ASSURANCE, JOURNEYS, PERF, BACKUP-RESTORE, LAYA-01, GEN-01,
  EMBED-01, SWAP-01, QUAL-01, CAL-01, LEARN-01, BROWSER-01, SYS-01 — every
  required stage explicitly statused PASS/BLOCKED/FAILED, never silently
  omitted; `--resume` carries prior PASS stages; the runner refuses exit-0
  when any required stage is omitted (exit 2). GEN-01 is BLOCKED unless a
  real (non-synthetic, non-fallback) provider is allowlisted — contract tests
  are never reported as real inference. Latest full clean-tree run:
  **19 PASS, 3 BLOCKED (LAYA-01 hardware gate, GEN-01 no real provider,
  BROWSER-01 no registered BROWSER dependency), 0 FAILED, 0 OMITTED** →
  `local-verification/results.json`.

## FC11 — Reproducible release candidate + source delivery
- HEAD at closure completion (see REFS in the refreshed delivery package);
  delivery package refreshed in `/home/user/mvp17-recovery/`
  (`crr-md018-closure-delivery.*`: git bundle + format-patch + tarball +
  SHA256SUMS + REFS + DELIVERY manifest), restore-verified. Final report with
  per-gate (A–J) and per-70.11 verdicts: `MD018_FINAL_CLOSURE_REPORT.md`.

## Standing constraints honored (unchanged)
B1–B6 BLOCKED_DECISION (never reopened/adopted); GitHub BLOCKED_EXTERNAL;
Laya never retried on < 8 GB; synthetic stays synthetic; no unauthorized
providers/spend/data; Decimal/Fraction exact arithmetic; UNKNOWN/mandatory-
failed block authorization; fail-closed; navigation ≠ authz; AI advisory
only; distinct gates/verdicts; no fabricated results; MD019 not initiated.
