# MD020-C Final Acceptance Report

Candidate: `6abd63f` on `eng/md020-integrated-product`
Migration head: `x1c2d3e4f5a6` · Recovery bundle SHA-256: `56FD3945D3C04EACC7D333567C72D911F3F58D2EE78D361DEDD8B44C7AFC1CE1`

## Browser coverage map (W1–W6) vs the 22 lc14 assertions

| Journey | Browser assertions | Level of evidence |
|---|---|---|
| W1 discovery | landing load, login, dashboard tenant, sections 17, datasets, dataset-A UI load, assessment result, reload persistence, saved run reopen, JSON/CSV report | BROWSER-VERIFIED |
| W2 recipient / demand-first | demand-first assessment executes through the UI | BROWSER-VERIFIED |
| W3 economic change | changed economics produce a different result; earlier saved run stays byte-identical | BROWSER-VERIFIED |
| W4 monitoring / rediscovery | not browser-exposed (no intent/watch UI); verified at API level (`test_monitoring_trigger` 2 tests, durable reassessment dispatch) | API-VERIFIED (browser NOT_RUN) |
| W5 failure / recovery | unauthenticated access redirects to login; deterministic fallback under kill switch (test); worker recovery 7/7 (process-level PG) | PARTIAL in browser; verified in tests |
| W6 confidentiality | cross-tenant run access 404 (`test_workspace_runs_persistence`), cross-tenant durable-job isolation (`test_cloud_durable_api`), unauthenticated redirect | API-VERIFIED; browser cross-tenant limited by one demo key |
| Held commercial (B1–B6) | sections render the held notice; no transformed canonical operation enabled (`test_workspace_sections_final`) | ENFORCED |

## The 25 questions

1. **Final repository identity** - branch `eng/md020-integrated-product`, HEAD `6abd63f`, tree `8fcaa812`, clean tree; 792 commits.
2. **Previous evidence recovered** - checkpoints `78cc85d`, `85c2e18`, `1193a2b`, `3c063ed`, `a01ac06`, `38e21e8` are all linear ancestors.
3. **Contradictory claims resolved** - "667 passed" and "706 passing" are superseded; the current authoritative run is 713 passed (+1 since fixed) / 35 skipped on SQLite.
4. **Requirements currently verified** - package register in `MD020C_REQUIREMENT_MATRIX.csv`.
5. **Capabilities still illustrative** - the 10 material families run through one generic engine; family-specific industrial qualification is illustrative, not proven.
6. **Frontend genuinely connected to backend?** Yes for the tested flows (dataset load, assessment, saved run, report export); documented gaps exist (in-memory legacy Cloud; monitoring has no browser UI).
7. **Every applicable browser journey pass?** All 22 assertions pass; W4/W6 have NOT_RUN browser items (API-verified instead).
8. **Realistic scenarios executed** - 1,000 synthetic economic scenarios.
9. **Industrial families covered** - 10 (as data labels over one engine).
10. **Economically beneficial alternatives identified** - 529 of 1,000.
11. **Cases retaining the existing arrangement** - 166 (retained incl. ties).
12. **Routes correctly rejected** - 117 (capacity/expired) plus negative-value retention.
13. **Unexplained economic discrepancies** - 0.
14. **Scientific evaluations incomplete** - A–G model arms (C pilot 5/5; D partial; E/F/G not full generative).
15. **Usability problems corrected** - mobile table overflow, favicon 404, date-fragile offer fixture, worker-kind registry.
16. **Performance limits remaining** - interaction latency 213–401 ms under heavy machine load (not a reliable INP).
17. **Security concerns remaining** - no independent penetration test; tenant isolation and scope escalation have internal regression coverage only.
18. **Final regression results** - SQLite: 713 passed, 1 failed (demo_run 500, since fixed), 35 skipped. PostgreSQL-enabled earlier: 743 passed / 2 skipped (before this session's additions).
19. **Recovery successfully demonstrated?** Yes - bundle restored into an isolated directory with matching HEAD/tree (this session).
20. **Reliable three-minute demonstration?** Feasible for W1/W2/W3 flows; W4/W6 are not browser-demonstrable yet.
21. **Founder decisions required** - B1–B6; publication authorization for commits after `78cc85d`; model-qualification admission policy.
22. **Independent professional review required** - security, Saudi legal/regulatory, scientific validation.
23. **Before first customer pilot** - durable run store in production DB (done), real customer discovery, human usability study, legal review.
24. **Before commercial launch** - task-qualified models, independent security audit, regulatory clearance, commercial authorization.
25. **Final recommendation** - **Conditional**: solid engineering with verified economics, persistence and process-level workers; not yet ready for scientific or commercial acceptance.

## Readiness verdicts

| Category | Verdict |
|---|---|
| Core engineering | CONDITIONAL |
| Economic calculation | PASS |
| Browser integration | CONDITIONAL |
| Scientific evaluation | PARTIAL |
| Internal demonstration | READY |
| Accelerator demonstration | NOT READY (materials not prepared this session) |
| Simulated customer qualification | COMPLETE (100/100 automated; not human research) |
| Industrial pilot | CONDITIONAL |
| Public beta | NOT READY |
| Commercial operation | NOT AUTHORIZED |
| Independent validation | NOT PERFORMED |
| Founder acceptance | NOT GRANTED |

## Remaining limitations
Scientific A–G closure, W4/W6 browser UI, accelerator materials, Saudi regulatory review, independent validation. All tracked in `MD020C_EXECUTION_STATE.md`.

## Authorization state
Production authorization NOT GRANTED · founder acceptance NOT GRANTED (founder's decision) · publication after `78cc85d` unauthorized · B1–B6 BLOCKED_DECISION · MD021 not initiated.

## Session update (final outstanding work)
- Full SQLite regression after a20896b: 714 passed, 0 failed, 35 skipped. Zero outstanding failures.
- Recovery environment (H:\CRR-recovery\md020c-final\verify, HEAD 6abd63f): bundle includes a20896b; uv sync OK; tests/test_workspace_runs_persistence.py 4/4 (migrations, persistence across restart, identical reports, tenant isolation); application starts and /health = ok.
- Browser W4-W6 reconciliation: W4 monitoring has no browser UI (API-verified, test_monitoring_trigger); W6 cross-tenant denial verified at HTTP level (single demo key limits browser cross-tenant); W5 fallback/recovery verified in tests + 7/7 process-level worker experiments. No UI was invented to satisfy a classification.
- Accelerator package and Saudi regulatory register prepared: docs/launch/MD020C_ACCELERATOR_PACKAGE.md, MD020C_SAUDI_REGULATORY_REGISTER.md (programme dates researched 2026-12-16; legal items flagged for qualified review).
- Scientific A-G model arms remain PARTIAL (C pilot 5/5 with Qwen2.5-1.5B; D partial; E/F/G not full generative) - genuine resource limitation.
- PostgreSQL-enabled regression not re-run this session (Docker daemon unavailable at run time); prior PG run: 743 passed / 2 skipped.
