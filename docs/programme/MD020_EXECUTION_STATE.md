# MD020 Execution State

Resume from this file after any context boundary. Do not regenerate the plan.

## Active package
P20-01/P20-02 read: next concrete operation is to reconcile inherited MD019
registers and begin P20-02 integration-defect inspection.

## Baseline
- Branch: eng/md020-integrated-product (from origin/main a03544a3).
- Previous verified history: PR #57 merged; all 88 inherited + OpenCode commits
  reachable from main.

## Completed requirements
- P20-00: origin/main verified (a03544a), branch created, directive + registers
  persisted.
- Prior sessions (now inherited): 38/38 acceptance; actual Laya + generative
  inference; specialist + generative model replacement; durable PG Cloud jobs +
  API; learning policy artifact + shadow endpoint; sequential reference
  experiment; integrated restoration; crr_ctl operating interface; monitoring
  trigger for resource changes; CI green.

## Pending implementation (prioritized)
1. P20-02: inspect production paths for integration defects; document service
   authority boundaries + component matrix.
2. P20-03/P20-04: Workspace journeys W1–W6 via Playwright + Edge with persisted
   outcome verification.
3. P20-06: process-level worker experiments; external HTTP client; default
   worker job types reconcile.
4. P20-07: extend triggers to demand/capability/price/qualification/evidence/
   knowledge changes via outbox.
5. P20-09: crr_ctl intelligence/model-health startup + component health.
6. P20-10: performance scaling 10→100k; complete A–G scientific evaluation with
   pinned revisions and resumable checkpoints.
7. P20-11: full quality gates + integrated verification + recovery bundle.

## Exact next operation
Run the full local quality gates on the current tree to confirm a clean starting
point, then inspect `src/crr/api.py` router wiring against the Workspace section
registry for disconnected controls (P20-02).

## Genuine blockers
- B1–B6: BLOCKED_DECISION (Journey E).
- None external for the next packages.

## Evidence locations
- docs/programme/MD019_FINAL_EXECUTION.md (prior checkpoint register)
- docs/programme/MD020_ACCEPTANCE_REGISTER.md
- learning/policy_artifact_v1.json, lc02_inference_provenance.json,
  lc03_model_qualification.json, browser_acceptance_results.json,
  benchmarks/results/r08_generative_progress.json

## Update (P20-02 progress)
- Active package: P20-02 (integrated product architecture).
- Completed: duplicate router mounts removed from api.py (48 duplicate operation IDs -> 0; 157 paths unchanged; commit 9434c4a).
- Full regression after change: 667 passed, 0 failed, 35 skipped.
- Next operation: inspect competing Cloud job stores (legacy in-memory /v1/cloud/* vs durable /v1/cloud/durable/*) and establish one authoritative persistent lifecycle where overlapping, then continue P20-03 Workspace journeys.

## Update (Cloud authority closure)
- P20-02: duplicate router mounts removed (9434c4a); Cloud tenant-leak in claim_next_job fixed, API-key scope-escalation guard added, operation-ID uniqueness regression added (1bdf121).
- Tests: 26 affected tests pass; ruff clean.
- Pending: process-level worker experiments (needs Docker PostgreSQL), Workspace W1-W6, scientific evaluation, performance scaling, deployment integration.
- Next operation: restart Docker PostgreSQL and run scripts/cloud_worker.py multi-process experiments (two workers compete, kill/lease recovery, stale rejection, restart persistence).

## Update (environment-constrained checkpoint)
- W1 browser flow extension added to scripts/lc14_browser_test.py (dataset load via UI, real assessment run, reload persistence) - NOT YET RUN: the local machine is under heavy load from unrelated processes and SQLite seeding hangs on the first migration (observed >10 min vs ~90 s previously).
- Cloud authority closure committed at 1bdf121; checkpoint doc at 4125dbf.
- Next operation when the environment is responsive: re-seed a demo SQLite DB (`CRR_DATABASE_URL=sqlite:///H:/CRR/br.env.db python scripts/demo_seed.py`), start `uvicorn crr.api:app --port 8390`, run `python scripts/lc14_browser_test.py`, then continue W2-W6.

## Update (this session)
- Migration hang investigated: scripts/probe_migration_timing.py shows all 24 migrations take 30.4s on a fresh SQLite DB - the earlier hang was resource pressure, not a migration defect. Demo DB re-seeded successfully once memory recovered.
- P20-04: W1 browser journey verified 12/12 PASS (UI dataset load, real assessment, reload persistence) - commit bf5bae9.
- P20-10: deterministic performance scaling 10..100000 records executed, 0 errors - commit 814d9fc.
- Pending: P20-06 process-level worker experiments (Docker daemon was down), W2-W6, scientific A-G evaluation, P20-11 final acceptance.

## Update (P20-06 + acceptance)
- P20-06: process-level worker experiments 7/7 PASS against PostgreSQL (commit 2ca98bf); evidence p20_worker_experiments.json.
- Defect fixed: date-fragile offer fixture (hardcoded valid_until 2026-12-15); now relative and bounded within the opportunity window (1ced7c3). crr_ctl worker kinds now include MONITORING_REASSESSMENT.
- MD020_FINAL_REPORT.md records the incremental acceptance matrix (A-R sections) with honest PARTIAL statuses.
- Next operations: W2-W6 browser assertions; scientific A-G evaluation with pinned revision; final full regression; regenerate recovery bundle; MD020_FINAL_REPORT final pass.

## Update (continuation session: W2-W6 + science)
- P20-04: W2-W6 browser journeys executed with Playwright+Edge: lc15_browser_w2_w6.py -> 48/48 checks PASS (w2w6_browser_acceptance_results.json). W1 remains 12/12. W3 commercial execution stays BLOCKED_DECISION (B1-B6) - the held/read-only surface and denial are asserted, no held semantics adopted.
- Defects found+fixed in the journey harness (not product): duplicate form field names needed form-scoped selectors; HTML5 required `unit` field was unfilled.
- P20-10: model identity pinned: Qwen/Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775 (cached, offline), transformers 5.27.0, torch 2.15.0+cpu, CPU fp16, 16 GB RAM. Loopback inference server (scripts/inference_server.py @127.0.0.1:8765) executes the generative arms. Arm C/D now run real inference with resumable per-case checkpoints (benchmarks/results/p20_generative_progress.json). Deterministic arms A,B,E,F,G EXECUTED (benchmarks/results/p20_scientific_A_G.json). Population digest 94278b7a… matches the frozen record.
- P20-07: demand PATCH now schedules DEMAND_REVISION reassessment via the same secondary-transaction pattern as resource changes.
- Baseline regression on this host: 673 non-PG passed + 25 PG passed, 1 PG test fails only because pg_dump is absent from the Windows PATH (environment, not product), 9 skipped.

## Resume note (after 85c2e18)
- Repository advanced with authorized frontend integration commits (a01ac06..93e3e29): supplied CRR Routing UI served at /, SPA no-store caching, semantic route-state tokens; plus a WIP preservation commit for uncommitted static/handoff artifacts.
- Next operation: complete W2-W6 browser assertions, scientific A-G evaluation, final regression, fresh recovery bundle.
- No founder decision outstanding beyond B1-B6.
