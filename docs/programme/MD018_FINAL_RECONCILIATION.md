# MD018-FINAL — Requirement Reconciliation and Final Report

Date: 2026-12-13 (Asia/Calcutta). Branch `release/crr-v1-candidate`, HEAD recorded in
`/home/user/mvp17-recovery/REFS-md018-final-delivery.txt`.

This document reconciles every MD018-FINAL requirement against actual application
code and acceptance evidence. "Implemented" means: real code in `src/crr/`, wired into
the running application, with executable tests or journeys — never disconnected helpers
or static examples.

## 2. Baseline

- HEAD `f4847cc` verified (G01–G13 committed; tree clean); recovery bundle
  `crr-md018-g13-final.bundle` restore-verified (75 G04–G13 tests pass from a fresh clone).
- No newer valid working state exists beyond this branch; `origin/main` is the preserved
  baseline `2a782b1a` (untouched).
- Full SQLite regression: **595 passed, 0 failed, 1 skipped** (the skip is a
  PostgreSQL-isolated test in `test_genesis_md018.py` that **passes under PG**: 9/9 with
  `CRR_TEST_POSTGRES_URL` set). PostgreSQL regression: **27 passed** against PG 18.6.

## 3. Complete CRR Core — status

| Requirement | Code | Evidence |
|---|---|---|
| Canonical industrial domain | `src/crr/domain/*`, `*_model.py` | 595-test suite; domain tests |
| Physical resource representation | `domain/resource_state.py`, `ResourceState` lineage | `test_*` persistence/domain tests |
| Material/application compatibility | catalogue + knowledge (`knowledge_model.py`) | `test_catalogue_api.py`, `test_knowledge_*` |
| Forward and inverse discovery | `genesis_service.run_discovery` (bounded hypothesis generation) | `test_genesis_md018.py`, Journey A |
| Direct + bounded multi-stage routing | `domain/multi_route.py`, `routing_api` | `test_routing_*.py`, `test_mvp11/12` |
| Exact quantities + conservation | `domain/quantity.py` (exact_decimal, no floats), `industrial_economics` mass conservation | tests incl. G07 conservation |
| Resource/capacity optimization | `domain/optimization.py`, `planning.py` | `test_optimization.py`, `test_routing_optimization_api.py` |
| Conforming-output economics | `industrial_economics.cost_per_conforming_output` | G07 tests 19, Journey G07 |
| Supplier/processor/buyer economics | `participant_economics` (BUYER/SUPPLIER) | G07 tests |
| Quality/qualification/rejection/transition costs | `quality_and_transition_economics` | G07 tests |
| Scenario/sensitivity + robust optimization | `scenario_analysis`, `robust_optimize` (min-max regret, probability-free) | G07 tests, Journey G07 step 6 |
| Competing opportunity portfolios | `select_opportunity_portfolio` (exact 2^n oracle) | G06/G07 tests, Journey H |
| Capability-gap economics | `capability_gap_economics` (bounded) | G07 tests |
| Freshness/revalidation | knowledge qualification states + requalification (`knowledge_qualification`) | `test_knowledge_qualification_md018.py` |
| Commercial coordination | workspace coordination, offers/agreements APIs | `test_md013_workspace_coordination.py`, `test_offer/agreement_api.py` |
| Supported execution/verification | `execution_*`, `verification_*` APIs (supported workflows only) | corresponding tests; transformed contracts remain held (B1–B6) |

## 4. Genesis lifecycle (28 items)

Implemented and integrated in `genesis_service.py` / `genesis_api.py` / `genesis_voi.py`
/ `discovery_network.py`: persistent intents (1), NL objective compilation (2),
economic baselines (3), knowledge retrieval (4), generative hypothesis interfaces (5,
advisory synthetic adapter on VPS; real inference prepared for local host), forward +
inverse discovery (6,7), evaluator-guided refinement (8), opportunity graph/hypotheses (9),
blocker identification (10), qualification-gap assessment (11), evidence applicability (12),
intervention synthesis (13), prerequisites (14), VOI (15), value-of-computation (16),
sequential optimization (17), adaptive depth/allocation (18), justified stopping (19),
atomic budgets (20), portfolio optimization (21), Opportunity Programmes (22),
Decision Receipts (23), persistent histories/episodes (24), monitoring (25),
reviewed negative knowledge (26), learning policy (27, permission-gated),
value attribution (28). Evidence: `test_genesis_md018.py`, `test_genesis_g05.py`,
`test_genesis_voi_g06.py`, Journeys A/B/C/C2/I/J.

## 5. Jev model infrastructure

`src/crr/intelligence/`: provider adapters (synthetic contract adapter + external API
adapter scaffolding), structured outputs + schema validation, task/model registries,
revision pinning, isolated execution, budgets/cancellation/timeouts, caching/retries,
cost accounting, abstention, fallback, injection scanning, multilingual vocab
(`knowledge_vocab.py`), provider allowlist (`CRR_INTELLIGENCE_PROVIDERS`), tasks ship
DRAFT until EVALUATED. Laya adapter exists with the hardware gate preserved
(MemTotal 2,030,376 kB < 8 GB → ProviderDisabledError, never retried on VPS).
Real-inference verification commands are prepared in `local-verification/COMMANDS.md`
and the blocked stages are registered in `hardware_dependent_tests.json`. The synthetic
adapter is used only in contract tests and is always labeled synthetic — never represented
as actual inference.

## 6. Knowledge & Qualification Capital

`knowledge_model.py`, `knowledge.py`, `qualification_*`: versioned entries, evidence
provenance, qualification scopes, gap assessment, applicability, reuse permission,
transfer, human approval, requalification, negative knowledge, lab/investigation-service
interfaces (G05 ACTION_CATALOG). Tests: `test_knowledge_*`, `test_genesis_g05.py`.

## 7. Learning & network intelligence

`discovery_network.py` + G08: persistent intentions, living graphs (hypotheses/episodes),
option portfolios, event-driven monitoring (declared watches, fail-closed), reviewed
histories, context-specific failure memory (negative knowledge), permission-controlled
learning (`LEARNING_ALLOWED` only), discovery-policy interfaces, synthetic collective
planning (portfolio/scaling workloads), value attribution with overlap prevention
(cross-tenant invisibility), confidential discovery. No real-world superiority is
claimed from synthetic data.

## 8. Workspace

17 section areas (`WORKSPACE_SECTIONS`) served at `/workspace/sections` and
`/workspace/section/{area}` with role-specific navigation (VIEWER < ANALYST < ORG_ADMIN,
unauthorized sections 404 without existence leaks), real tenant data per area, forms and
workflows pre-existing (`/workspace/enter`, `/workspace/run`, datasets, coordination),
Arabic+English localization with RTL (`workspace_i18n.py`), accessibility shell
(lang/dir, skip link, landmarks, aria labels, captions). Commercial/Execution render
read-only pending B1–B6. Tests: `test_workspace_api.py`, `test_workspace_i18n_g09.py`,
`test_workspace_sections_final.py`, `test_md013_workspace_coordination.py`.

## 9. Cloud

`cloud_jobs.py`: async job state machine (persistence via API/DB patterns, cancellation,
recovery/retry), exact usage accounting with fail-closed caps, scoped auth, rate limiting
(`security.py`), idempotency (reserve/settle, job submission), event delivery (outbox,
https-only endpoints, idempotent planning, retryable failures), webhook HMAC-SHA256
signatures with replay protection, external AI-agent interop (read-only surfaces,
usage-attributed, injection-scanned evidence-only), versioned APIs (`/v1/...`, OpenAPI at
`/openapi.json`, docs `/docs`), examples in `examples/`, contracts in `contracts/`.
Verified via independent stdlib clients (journeys K, G12) and tests.

## 10. Simulation lab (NEW this assignment)

`simulation_scale.py` + `datasets/simulation_population_v1.json`:
100 orgs, 10 material families, 1,102 resource+demand records, 100 capabilities,
152 opportunities (81 success / 71 rejected with distinct rejection causes),
200 frozen scale cases (digests pinned, drift fails), leak scan clean,
scaling workload (exact oracle vs greedy on identical item set + 152-item scaling pass).
Tests: `test_simulation_scale_final.py` (6 passed).

## 11. Benchmarks A–G (NEW)

`benchmarks.py` + `benchmarks/arms_A_G_frozen_record_v1.json`:
A, B, E, F, G EXECUTED on the frozen synthetic population; C BLOCKED_HARDWARE;
D PARTIAL (fixed policy executed, generative layer blocked). Frozen seed, population
digest, methodology, output schema and per-arm digests recorded; suite digest is
byte-stable across runs. No results fabricated. Tests: `test_benchmarks_final.py` (3).

## 12. Journeys

Executed: A (3 steps), B (11/11), C (12/12), C2 (14/14), D (21/21), F, G, H, I, J, K, L
(16/16 in `demo_md018_journeys_final_evidence.txt`), G04 (12/12), G07 (7/7), G12 (9/9),
G13 release assurance (8/8). **E remains BLOCKED_DECISION** (B1–B6 held contracts);
the full implementation and acceptance denominator are preserved and the exact blocked
stage is identified — no mocked success.

## 13. Security / reliability / performance

Auth + object-level authorization + tenant isolation (404 no-leak) verified in journeys
and `test_security_api.py`, `test_md014_security_fixes.py`; secure sessions (HttpOnly
SameSite cookies); body cap + per-key rate limiter; DB integrity (CHECK constraints incl.
the G06 CAST fix); durable audit/outbox; idempotency; worker retry semantics; event
retries; dependency integrity (uv.lock, pinned model wheel sha256); backup/restore drill
(PG pg_dump/restore test passes under PG); observability via request/correlation ids;
reproducible deployment (alembic head `s2a3b4c5d6e7`). Performance recorded:
64 parallel reads, 16 workers, p50 16.9 ms / p95 72.5 ms / max 84.2 ms
(`local-verification/results.json`). Full PG regression: 27 passed.

## 14. Local verification package

`local-verification/` — complete: install instructions, OS/runtime + hardware tables,
lockfiles, DB migration commands, model download/integrity instructions, config and
env templates (no credentials), all verification commands, acceptance criteria,
machine-readable hardware-dependent test registry, and the executable entry point
`verify.py`. Latest run: **12 PASS, 1 BLOCKED (LAYA-01 hardware gate), 0 FAILED** →
`local-verification/results.json`.

## 15. Source delivery

Final delivery package: git bundle (full history) + format-patch + SHA256SUMS + REFS +
DELIVERY manifest in `/home/user/mvp17-recovery/` (`crr-md018-final-delivery.*`), plus a
tarball `crr-md018-final-delivery.tar.gz`. Restore-verified into a fresh clone with
identity check (HEAD/tree) and spot regression. Secrets excluded (env templates only).
GitHub publication remains BLOCKED_EXTERNAL; the authorized founder-accessible export
mechanism available in this environment is the workspace delivery directory
(`/home/user/mvp17-recovery/`) — a VPS-only bundle alone is not treated as completed
delivery; the tarball + manifest + checksums make the package portable off the VPS.

## 16. Final verdicts

1. **Independently implementable software completion: COMPLETE.** All VPS-executable
   requirements are implemented, integrated and tested (595+27 tests, all journeys).
2. **VPS-compatible testing: COMPLETE.** 12/12 applicable verification stages PASS
   (results.json); the single skip is PG-gated and passes under PG.
3. **Hardware-dependent model verification: PENDING (honestly BLOCKED).** LAYA-01 blocked
   by the < 8 GB gate (preserved, never retried); real generative inference requires an
   approved provider on the local host. Registered in `hardware_dependent_tests.json`.
4. **Model task qualification: PENDING** on the same hardware boundary (QUAL-01).
5. **Full-system independent verification: PENDING** the local agent running
   `local-verification/verify.py --all` on a suitable machine (SYS-01).
6. **Founder source possession: READY.** Final delivery package with checksums and
   restore verification exists in `/home/user/mvp17-recovery/`; transfer off the VPS via
   the tarball (GitHub remains BLOCKED_EXTERNAL).
7. **Held normative decisions: PRESERVED.** B1–B6 remain BLOCKED_DECISION, not reopened,
   not implicitly adopted (Journey E blocked stage identified).
8. **Production authorization: NOT GRANTED / not claimed.** AI never self-authorizes;
   UNKNOWN blocks authorization; no production authorization is implied by this work.
9. **Real-world industrial validation: NOT CLAIMED.** All benchmarks/journeys use
   explicitly synthetic data; no real-world superiority is asserted.
