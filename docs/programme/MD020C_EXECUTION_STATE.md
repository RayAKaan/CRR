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
