# MD019-FINAL-EXECUTION — Targeted Final Engineering Closure

Supplements MD019 and MD019-FINAL-CLOSURE; does not replace them. Work packages
R00–R11. Standing constraints: B1–B6 BLOCKED_DECISION, no GitHub publication,
no unauthorized providers/expenditure, synthetic environments only, AI advisory,
UNKNOWN/FAIL block authorization, exact arithmetic, learning permission
mandatory, no fabricated results, production authorization NOT GRANTED,
founder acceptance is the founder's decision.

## Checkpoint register (R00)

| Req | Existing code | Missing behavior | Next action | Status |
|---|---|---|---|---|
| R00 acceptance register | this file | reconciliation vs prior registers | keep updated each commit | IMPLEMENTED |
| R01 Docker DB tooling | scripts/db_tools.py (new), tests/test_db_tools.py (8 passed), scripts/r01_backup_restore.py | runner integration | wire demo_md016_38 + verify.py to db_tools | IMPLEMENTED_AND_TESTED (abstraction + actual Docker backup/restore: 1=1 rows, head u9v0w1x2y3z4); runner integration PENDING |
| R01 PG full inventory | tests/test_postgres_foundation.py | full PG-compatible regression in bounded batches | run with CRR_TEST_POSTGRES_URL | PARTIALLY_IMPLEMENTED (DB-specific suites pass) |
| R02 model replacement | laya adap^ter, inference server | second compatible checkpoint | obtain second pinned model | BLOCKED_EXTERNAL (no second checkpoint locally) |
| R02 qualification | lc03_model_qualification.json | reasoning-quality metrics beyond JSON/schema | expand dev eval set | PARTIALLY_IMPLEMENTED |
| R03 Genesis integrated | discovery_coordinator.py, genesis_api.py | persistent state machine + reference case | implement exact reference case (R03 §8.6) | PARTIALLY_IMPLEMENTED |
| R03 exact reference case | genesis_voi.py | persisted two-branch execution | implement positive/negative branches | MISSING |
| R04 learning policy | discovery_network.py (permission-gated) | dataset, training, artifact, shadow eval | train lightweight linear action-value policy | MISSING |
| R05 monitoring/network | discovery_network.py | change-driven reassessment wiring | durable reassessment jobs | PARTIALLY_IMPLEMENTED |
| R06 durable Cloud worker | cloud_jobs.py, cloud_api.py | actual worker process + fencing | implement worker with SKIP LOCKED claim | PARTIALLY_IMPLEMENTED |
| R07 Workspace journeys | workspace_api.py + Playwright/Edge 9/9 | W1/W2/W3 integrated journeys | extend lc14_browser_test.py | PARTIALLY_IMPLEMENTED |
| R08 benchmark arms C/D | benchmarks.py | real generative C, full D | integrate inference server into arms | PARTIALLY_IMPLEMENTED |
| R09 Core/security/concurrency/restore/perf | full test suite; PG Docker | relationship-preserving restore on integrated DB; 100k perf | extend backup drill | PARTIALLY_IMPLEMENTED |
| R10 38-stage + journeys | scripts/demo_md016_38.py | run on Docker-backed tooling | after R01 runner integration | MISSING (host tooling) |
| R11 integrated deployment | individual scripts | one coherent CLI (start/stop/status/verify/init/backup/restore) | implement crrctl-style entry | MISSING |

## Established evidence (prior sessions, re-verified)
- SQLite regression: 636 passed / 0 failed / 3 skipped (PG-gated, Laya blocker path non-exercisable on 16 GB host, PG-CI conformance).
- PostgreSQL 16 in Docker; pg_dump/pg_restore 16.16; backup→docker cp→restore verified with matching migration head u9v0w1x2y3z4 and row counts.
- Laya 0.6.0 real inference on 16 GB host; adapter output equals direct SDK.
- Qwen2.5-0.5B-Instruct via HTTPGenerativeProvider; median generation 4109 ms (3 uncached runs).
- multilingual-e5-small embeddings (384-d) via EmbeddingProvider.
- Journeys: B 11/11, C2 14/14, G07 7/7, G12 9/9, A/F/G/H/I/J/K/L 16/16; E BLOCKED_DECISION.
- Browser: Playwright + Edge 9/9.
- Benchmarks: A,B,E,F,G EXECUTED; C BLOCKED; D PARTIAL; digest byte-stable.

## Session limit
This directive's full scope (R00–R11) exceeds one session. This checkpoint is
resumable: last completed action, pending work and exact next steps are above.
Report status: PARTIAL.

## Resume update
- R03 exact reference experiment: COMPLETE (`scripts/r03_reference_experiment.py`) - oracle 8000/6400/8150/1350, posteriors 19/25 and 1/15, persisted branches consumed 2100 (ADOPT) and 100 (STOP), balances 7900/9900.
- R04 learning policy: COMPLETE (`src/crr/learning_policy.py`, `scripts/r04_train_policy.py`, `learning/policy_artifact_v1.json`) - 200 groups, held-out learned regret 7.91 vs fixed 31.21 vs lowest-cost 5.84 vs oracle 0; artifact RESEARCH_ONLY; shadow endpoint `/v1/genesis/sessions/{id}/policy-shadow` integrated and tested.
- R01 abstraction + actual Docker backup/restore: COMPLETE. Runner integration into demo_md016_38/verify.py: PENDING.
- Next: R01 runner integration; R08 arms C/D; R06 worker; R07 journeys W1-W3; R05 monitoring; R09 integrated restore + scaling; R10 38-stage via db_tools; R11 deployment CLI.

## Checkpoint (post-R06)
- R01: test_postgres_foundation backup/restore via db_tools -> 26 passed, 0 failed.
- R08: JSON-mode prompt bug fixed; Qwen2.5-1.5B-Instruct (rev 989aa79) established as actual model replacement; arm C pilot 5/5 correct, 0 errors. Resumable progress at benchmarks/results/r08_generative_progress.json (5 of 484 cases, arm C).
- R06: durable Cloud jobs implemented (cloud_durable.py, migration v0a1b2c3d4e5, cloud_worker.py); 6 PG tests pass (claim/fencing/cancel/retry/dispatch). Migration head now v0a1b2c3d4e5.
- Next: R08 continue frozen batches (CRR_BENCH_GENERATIVE_URL=http://127.0.0.1:8765, CRR_BENCH_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct); R07 browser journeys W1-W3; R05 monitoring; R09 integrated restore+scaling; R10 38-stage via db_tools; R11 deployment CLI.

## Checkpoint (post-R11)
- R06: durable Cloud API surface (/v1/cloud/durable/*) integrated; 5 API tests + 6 PG tests pass.
- R11: crr_ctl.py operating interface complete (init/start/status/verify/backup/restore/stop); start->UP->stop lifecycle verified; backup 175947 bytes; disposable restore verified; non-disposable target refused.
- R01: test_postgres_foundation 26/26 via db_tools.
- R08: JSON-mode fixed; Qwen2.5-1.5B established; arm C pilot 5/5 (progress resumable).
- Remaining: R08 frozen batches; R07 browser journeys W1-W3; R05 monitoring reassessment; R09 integrated restore/scaling; R10 38-stage db_tools + journeys; R02 specialist Laya replacement stage.

## Checkpoint (R10 + recovery)
- R10: 38-stage demo now runs on Docker db_tools; stage 8 executes actual Laya. Result 37/38 PASS, 0 FAIL, 1 BLOCKED (stage 33 specialist replacement). Commit 8613cd4.
- Recovery bundle: H:\CRR-recovery\crr-md019-final.bundle (all refs, 733 commits), SHA256 AA8B92BE1A91E32B8D1F31682B961AC406B60ABD728FA66277410F318A56C88E, restore-verified (HEAD 8613cd4 / tree d920dc7a match).
- Next: stage 33 specialist Laya replacement (needs a second pinned checkpoint download); R07 browser journeys W1-W3; R08 frozen batches; R09 integrated restore/scaling.

## Checkpoint (R09/R10 closure)
- R10: 38/38 PASS, 0 FAIL, 0 BLOCKED (stage 8 actual Laya; stage 33 actual specialist replacement English->multilingual->restored; stage 37 Docker restore). Commit 8601a73.
- R09: integrated restoration verified - 12 non-empty tables via app paths, restored MD5 digests match exactly, continuation workflow (durable job claim+execute evsi=-1/2) on the restored DB. Commit 7ab1526.
- Remaining: R07 browser journeys W1-W3; R08 frozen benchmark batches (resumable); R05 trigger integration through normal app changes; final full regression + acceptance doc.

## Checkpoint (post-R05 trigger, post-publication)
- Published to RayAKaan/CRR: branch eng/opencode-lc00-lc04-baseline at 18cdd98 (founder-authorized); later commits remain local pending separate authorization.
- R05 trigger integration complete: resource transition schedules deduplicated durable reassessment (commit be0e32f); 8 monitoring tests pass.
- Full SQLite regression: 667 passed, 0 failed, 9 skipped (all PG-gated or hardware-path skips).
- Remaining: R07 browser journeys W1-W3; R08 frozen benchmark batches (resumable).
