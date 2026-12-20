# MD020C Execution State

Resume here after a context boundary. Do not restart completed work.

## Current position
- Branch: eng/md020-integrated-product
- Commit at last checkpoint: see `git log -1`
- Working tree: commit checkpoints after each phase

## Completed phases / requirements
- Phase 1 (evidence reconciliation): baseline verified. All six historical
  checkpoints are linear ancestors of HEAD. Current authoritative regression:
  710 passed / 0 failed / 35 skipped (reconciles the superseded 667/706 claims).
  Deliverables: MD020C_BASELINE.md, MD020C_REQUIREMENT_MATRIX.csv.

## Evidence locations
- MD020C_BASELINE.md, MD020C_REQUIREMENT_MATRIX.csv
- p20_worker_experiments.json, p20_performance_results.json,
  browser_acceptance_results.json, lc02_inference_provenance.json,
  lc03_model_qualification.json, learning/policy_artifact_v1.json

## Outstanding defects
- None critical/high open. Remaining work is unfinished scope, not defects.

## Outstanding decisions
- B1-B6 (founder) remain BLOCKED_DECISION.
- Publication of commits after 78cc85d requires founder authorization.

## Exact next executable operation
Phase 2 integration trace: inspect `src/crr/api.py` mounted routers vs
`src/crr/workspace_api.py` section registry and the static routing UI
(`src/crr/static/routing/`) to find disconnected controls, then extend
`scripts/lc14_browser_test.py` for W2-W6 assertions.

## Update (Phase 3 economic verification)
- 95e038f: 300 seeded scenarios across 10 families vs independent Decimal oracle: 0 unexplained discrepancies; 282 beneficial, 9 retained-current, 9 abstained; zero-yield -> no unit cost; capacity boundary exact.
- Next: Phase 2 integration trace (static routing UI vs API) and W2-W6 browser assertions; Phase 4 A-G scientific; Phase 5 UX personas; Phase 7 fresh recovery bundle.

## Update (Phase 3 completed)
- 1000 scenarios (300 representative + 700 stress) across 10 families vs independent Decimal oracle: 0 unexplained discrepancies.
- Overall beneficial 529/1000 (52.9%); representative 97.7% (favourable margin structure); stress categories behave correctly: capacity 80/80 rejected, existing-arrangement 70/70 retained, missing-info 51 abstained, break-even 36 exact ties, combined-adverse 30/30 retained.
- Family coverage is a data label over one generic production engine; no family-specific industrial qualification exists (recorded honestly).
- Next: Phase 2 W2-W6 browser assertions; Phase 4 A-G; Phase 5 UX personas; Phase 7 recovery bundle.

## Update (regression + recovery)
- PG-enabled full regression: 743 passed / 0 failed / 2 skipped (476 s). The conformance PG test passes separately with CRR_DATABASE_URL (744 effective); only the Laya hardware-blocker path remains skipped by design.
- Recovery bundle H:\CRR-recovery\md020c\crr-md020c.bundle (SHA256 684DE9EF...) restored to an isolated dir: identity/tree/deps/DB/migrations/startup/assessment/persistence all PASS. Browser smoke + report generation not executed in the restored clone.
- Reports: MD020C_REGRESSION_REPORT.md, MD020C_RECOVERY_REPORT.md.
- Next: W2-W6 browser assertions; A-G scientific closure; 100 persona journeys; frontend performance; accelerator pack; final 25-question report.

## Update (frontend performance/accessibility)
- Measured 10 page/viewport/locale combinations: LCP max ~1.4s (<=2.5s), CLS 0 (<=0.1), horizontal overflow 0 after fixing mobile dashboard tables, console clean after adding a favicon route.
- Defects corrected: mobile dashboard 212px horizontal overflow (table display:block; overflow-x:auto); missing favicon 404.

## Update (C03-01 browser journey B/E)
- Extended lc14_browser_test.py: assessment -> saved run (redirect to /workspace/runs/{id}) -> reopen -> JSON/CSV report retrieval. 17/17 assertions PASS (browser_acceptance_results.json).
- Limitation recorded: saved runs live in app.state.workspace_runs (in-memory); they survive browser reload but NOT application restart. Journey E restart-durability is therefore PARTIAL.
- Next: W2-W6 C03-01 remaining assertions; C03-05 capability matrix; C03-04 scientific closure.

## Update (Priority 1 - durable persistence)
- c8bb8df: Workspace saved runs now persist in the DB (workspace_runs, migration x1c2d3e4f5a6) instead of app.state. Verified save -> reload -> restart -> reopen gives identical JSON/CSV/HTML; cross-tenant 404; concurrent saves distinct; 4 new tests + 30 workspace/migration tests pass.
- Head is now x1c2d3e4f5a6; the running dev app/DB must be migrated before browser re-verification.
- Next: restart app on migrated DB, re-run 17/17 browser test; then remaining W2-W6, personas, A-G, final report.

## Update (restart verification)
- Dev DB migrated w1b2c3d4e5f6 -> x1c2d3e4f5a6 (backup perf.env.db.bak; data intact: orgs 2, states 8, demands 11).
- Browser journey 17/17 PASS on the migrated DB.
- Genuine restart verification: run f08e2a2300fc4bbd saved, server process killed and restarted, run page 200, export.json SHA-256 IDENTICAL (2BB38D7D...3A3B26) before and after restart.

## Update (accessibility audit)
- scripts/md020c_accessibility.py: 23 checks over login/dashboard (EN, LTR) and Arabic (RTL). Semantic checks PASS (h1, lang, dir RTL, labelled inputs, named buttons/links). Keyboard tab order reaches the api_key input and submit button; focus indicator visible; reduced-motion renders. 22/23 PASS.
- Interaction latency (nav click) measured 213 ms then 401 ms under heavy unrelated machine load -> recorded as environment-limited, not a reliable INP figure, not a product defect.

## Update (browser W2/W3/auth)
- lc14_browser_test.py 22/22 PASS on the migrated DB: W2 demand-first assessment, W3 economic change -> different result while the earlier saved run stays immutable, and unauthenticated run access redirects to login.
- A reported immutability failure was traced to a test bug (APIResponse.text is a method); the HTTP reproduction confirmed exports are identical. No product defect.

## Update (100 persona attempts)
- scripts/md020c_personas.py: 100 attempts = 10 personas x 10 distinct tasks against the real app. 100/100 completed (15.9 s). Evidence: md020c_persona_attempts.csv, md020c_persona_summary.json. AUTOMATED qualification, NOT human research.
- Observed behaviour: dataset E (mixed-unit) returns 0 candidates with a top-level AVAILABILITY_UNKNOWN blocker and no fabricated economics - correct fail-closed; the initial 2 FAILs were test-side (candidate-only blocker counting).
- Next: scientific A-G closure; final regression; fresh recovery bundle; accelerator pack; final 25-question report.

## Update (final regression + recovery + acceptance)
- Full SQLite regression: 713 passed, 1 failed (test_demo_env: demo_run 500 - regression fixed by module-level workspace_runs import), 35 skipped. Post-fix: demo_run completes; 16 affected tests pass.
- Recovery bundle H:\CRR-recovery\md020c-final\crr-md020c-final.bundle SHA256 56FD3945... restored to an isolated dir with matching HEAD 6abd63f / tree 8fcaa812 (792 commits).
- MD020C_FINAL_ACCEPTANCE.md records the W1-W6 coverage map, the 25 questions and readiness verdicts.

## Update (final closure session)
- P0 baseline: HEAD 168aac5 (tree 5c696e99), clean, Python 3.12.16, 2.9 GB free RAM, H: 100 GB free, Docker daemon DOWN.
- P10: docs/launch/START_HERE.md delivered (12b3a07).
- P1 PostgreSQL-enabled regression: BLOCKED this session - Docker Desktop did not become ready within 90 s under current machine load. Qualification remains OPEN (last PG run: 743 passed / 2 skipped). No product defect implied.
- Next operation: when Docker is responsive, start crr-pg-verify and run `uv run --locked --extra dev pytest -q -rs` with CRR_TEST_POSTGRES_URL=postgresql+psycopg://crr:crr@127.0.0.1:5432/crr_test.
- Remaining: P4 scientific A-G closure; P7 demonstration rehearsals (9); P8-B pilot pack (drafted in accelerator package); P9 final recovery bundle regeneration.
