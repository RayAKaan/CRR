# MD020C Baseline (Phase 1 evidence reconciliation)

## Repository identity
- Branch: `eng/md020-integrated-product`
- HEAD: `38e21e8bbfcfa34e2720545612399b20a4bea859`
- Working tree: clean at reconciliation time
- Last authorized publication: `78cc85d` (branch pushed; later commits are local pending authorization)

## Ancestry (verified)
All reported checkpoints are linear ancestors of HEAD (single history, no
conflicting branches):

| Commit | Reported achievement | Ancestor of HEAD | Current interpretation |
|---|---|---|---|
| `78cc85d` | published engineering checkpoint | yes | historical published state |
| `85c2e18` | worker verification + incremental closure | yes | superseded by later work |
| `1193a2b` | engineering closure, "706 passing tests" | yes | historical count; superseded |
| `3c063ed` | Value Scan implementation | yes | superseded by frontend integration |
| `a01ac06` | launch documentation | yes | historical docs |
| `38e21e8` | routing UI + subsequent work | HEAD | current authoritative state |

## Current authoritative regression (this session)
- Command: `uv run --locked --extra dev pytest -q -p no:cacheprovider`
- Result: **710 passed, 0 failed, 35 skipped** (467.6 s)
- Reconciles: the earlier "667 passed" and "706" figures are superseded by suite
  growth; the current authoritative unique-test counts are 710 passed / 35 skipped.

## The 35 skips (inherited, classified)
- PostgreSQL-gated tests (require `CRR_TEST_POSTGRES_URL`): `test_postgres_foundation` suite (26), durable Cloud PG tests (6), Genesis PG concurrency (1), Phase-1 conformance PG (1).
- Laya hardware-blocker path: 1 (not exercisable on a >= 8 GB host by design).
All are environment-gated, not silently excluded; the PG-backed ones pass when
run against the Docker PostgreSQL 16 environment.

## Superseded implementations
- Duplicate API router mounts (removed in `9434c4a`).
- In-memory-only Cloud surface (durable PostgreSQL surface added in `cloud_durable.py` / `v1/cloud/durable/*`).
- `demo_md016_38.py` host-only PostgreSQL calls (routed through `db_tools`).

## Requirement classification (package level)
See `MD020C_REQUIREMENT_MATRIX.csv`. Requirement-level detail continues in
`docs/programme/MD020_EXECUTION_STATE.md`.

## Evidence locations
- `local-verification/results.json`, `benchmarks/arms_A_G_frozen_record_v1.json`
- `p20_worker_experiments.json`, `p20_performance_results.json`
- `browser_acceptance_results.json`, `lc02_inference_provenance.json`, `lc03_model_qualification.json`
- `learning/policy_artifact_v1.json`
- `docs/programme/MD0{19,20}_*.md`
