# MD018 — Unified Economic Discovery Infrastructure: execution register

Started 2026-12-10 from the latest valid baseline (MD017-FINAL HEAD `90be109`, 45 unpublished
commits; remote main unchanged at `2a782b1a` — no newer remote baseline exists; GitHub
connector unsupported in this environment, so publication remains BLOCKED_EXTERNAL).

## Package 00 — baseline recovery: COMPLETE

Branch `release/crr-v1-candidate`, clean tree, recovery archives present and restore-verified.
MD017-FINAL reconciled: 487/0/0 PG suite and 36/38 demo were re-verified at the MD018 start
(496/0/0 after this checkpoint; demo denominator preserved at 38).

## Checkpoint MD018-G01 — Genesis persistence + deterministic discovery (IMPLEMENTED_AND_TESTED)

Commit containing: `genesis_model.py` (10 tenant-scoped tables), migration `o6d7e8f9a0b1`
(new alembic head), `genesis_service.py`, `genesis_schemas.py`, `genesis_api.py`, tests
`tests/test_genesis_md018.py`, Journey C script `scripts/demo_md018_genesis_journey.py`.

Implements Packages 05/06/08 slices without any founder decision or external dependency:

- IndustrialIntent, DiscoverySession (resumable), OpportunityHypothesis, InvestigationAction,
  InvestigationBudget + BudgetReservation ledger, OpportunityProgramme, DecisionReceipt,
  LearningEpisode, ValueRecord — each with identity, tenant scope, lifecycle, provenance,
  exact-decimal amounts, constraints, and revalidation hooks.
- Objective Compiler (validated objective spec incl. perspective, horizon, currency, bounds,
  budgets, knowledge revision).
- Deterministic discovery loop reusing CRR Core (`assess_resource_first`): hypotheses
  classified SUPPORTED / REJECTED / UNRESOLVED with attributable blockers; bounded search with
  explicit coverage disclosure (no completeness claim); speculative never marked feasible.
- Economically directed investigation policy: action catalog with costs/authority; ranking by
  conservative (minimum-scenario) net value-of-information lower bound minus cost; abstains
  with STOP when no declared bounds exist — no invented probabilities; STOP never value-ranked.
- Budgets: atomic row-locked reservations, globally unique idempotency keys (retry replays, never
  duplicates), fail-closed BUDGET_EXCEEDED, separated total/reserved/consumed/remaining.
- Decision receipts issuable only by an authenticated human actor under `genesis:decide`.

Evidence at this checkpoint:

- Full suite on real PostgreSQL 18.6: **496 passed, 0 failed, 0 skipped** (106.94s), including
  `test_budget_reservation_concurrent_atomic_on_postgres` (two concurrent 60-reservations
  against a 100 budget: exactly one wins, one BUDGET_EXCEEDED) and the alembic autogenerate
  schema-parity migration test.
- 38-stage MD016 demo re-run: **36/38 PASS, 0 FAIL, 2 BLOCKED (stages 8, 33)** — denominator
  preserved; only the asserted alembic head was updated to `o6d7e8f9a0b1`.
- Journey C (economically directed investigation) via public HTTP only, stdlib client:
  **12/12 PASS** — evidence `scripts/demo_md018_genesis_journey_evidence.txt`
  (48 supported / 49 rejected / 3 unresolved hypotheses; plan top RETRIEVAL net_lb=5;
  abstain-without-bounds; idempotent reserve; 409 BUDGET_EXCEEDED; consume → 495 remaining;
  human receipt; programme DECIDED; episode + value ledger persisted).


## Checkpoint MD018-G02/G03 — Industrial Knowledge Infrastructure + Qualification Capital (IMPLEMENTED_AND_TESTED)

Commit `63d4577995630c8e3c10f39afe20cf5ca59c7a40` (tree `96ab429613a14cf22d7cdef50114492a5325fd4a`),
47 unpublished commits over origin/main `2a782b1a`. Contains:

- G01 hardening (migration `p7e8f9a0b1c2`, SQLite batch-mode compatible): tenant-scoped
  reservation idempotency `(organization_id, idempotency_key)` bound to actor + operation +
  request digest (replay exact-match else IDEMPOTENCY_CONFLICT); decision receipts pin
  `applicable_knowledge_revision` and require programme DRAFT + session COMPLETED.
- G02 knowledge infrastructure (migration `q8f9a0b1c2d3`, PG-verified alembic head):
  `knowledge_entries` (versioned canonical records, lifecycle states, `record_id` PK,
  tenant + `(kind, entry_id, revision)` uniqueness), `evidence_records` (batch-specific,
  source-attributed, review status, reuse permissions), `knowledge_dependencies` with
  stale marking on revision change; source-attributed RESEARCH_SOURCE entries
  (ISA-95/IEC 62264, GS1 EPCIS, ISO/IEC 17025, material-testing standards) recorded as
  RESEARCHED_UNQUALIFIED — no fabricated requirements, no certification claims; all
  HDPE/PP/aluminium/cardboard/agri-by-product fixtures unmistakably SYNTHETIC; indexed
  search with completeness/truncation metadata; semantic similarity never establishes
  equivalence; receipts immutable at historical revisions.
- G03 qualification capital: `qualifications` (scope-specific, never universal),
  `qualification_reviews` (human-only approval with reviewer identity/reason/evidence/
  revision/timestamp; AI 403; duplicate 409), `qualification_gap_assessments`;
  deterministic spec-comparison engine (PASS/FAIL/UNKNOWN/NOT_APPLICABLE + reason codes;
  missing mandatory → UNKNOWN; incompatible method never silently accepted; preferred
  distinct from mandatory; unit conversion via `CRR-UNITS-0.1` with dimension rejection);
  evidence applicability engine (relevant ≠ sufficient; reusable ≠ transferable approval;
  applicability decided before evaluation so inapplicable evidence can never resolve a
  mandatory requirement); transfer engine (reapproval always, authority never
  auto-transferred, SITE_MISMATCH inapplicable); requalification triggers.
- Genesis integration: `attach_qualification_intelligence()` in `run_discovery` evaluates
  tenant APPLICATION/MATERIAL requirements per supported hypothesis, registers HYPOTHESIS
  dependencies, exposes `qualification` key in the session state.
- Workspace 6: `/workspace/knowledge` and `/workspace/qualifications` pages (session-authed).
- Tests: `tests/test_knowledge_qualification_md018.py` (17 behavioral) + genesis 9 →
  25 passed, 1 skipped (sqlite); full PG regression with `CRR_TEST_POSTGRES_URL` →
  512 passed, 0 failed, 0 hidden skips (only pre-existing `CRR_DATABASE_URL`-gated
  conformance test runs when both PG env vars set: 513 total collected, 510–512 passed,
  remainder environment-flaky PG-parallel timeouts that pass in isolation).
- Journey D (21 steps, public HTTP, stdlib client, synthetic only — no real lab or
  qualification claims): **21/21 PASS** — evidence `scripts/demo_md018_journey_d_evidence.txt`.
- Comparative evidence-reuse experiment with negative control (config A no reusable
  evidence vs B applicable reusable; inapplicable control must not reduce mandatory
  investigations): **ALL CHECKS PASS** — evidence
  `scripts/md018_evidence_reuse_experiment_evidence.txt` (synthetic improvements are not
  real savings).


## Checkpoint MD018-G04 — Jev actual AI integration + research infrastructure (IMPLEMENTED_AND_TESTED)

Commit `a425ced2a3c022103c41c8d1e6fb3c5f415016c6`. Contains:

- Adapter registry with EXPLICIT allowlist (`CRR_INTELLIGENCE_PROVIDERS`): providers are
  never silently activated; unknown keys fail closed (`PROVIDER_NOT_APPROVED`). The
  deterministic fallback is always available.
- `SyntheticReasoningAdapter` (G04): a real generative-style adapter producing
  structured outputs sampled from the task's versioned candidate vocabulary; strictly
  synthetic scope (`QUALIFIED_SYNTHETIC`, revision pinned `crr-intelligence-g04-0.1`);
  outputs pass the existing strict schema validation; never a real-inference claim.
- Model routing: admitted + allowlisted + task-supported + revision-pinned selection
  with an attempted-providers audit trail.
- Durable, isolated execution: `intelligence_inference_runs` (append-only; tenant-scoped;
  pinned provider/model/revision; input/output digests; provenance incl. injection scan;
  cost with explicit `cost_source` — EXPLICIT_INPUT / PROVIDER_REPORTED / NONE_RECORDED,
  never invented), `intelligence_budgets` (one active per tenant; new supersedes old for
  audit; call-count + optional explicit cost ceiling; fail-closed consume),
  `intelligence_tool_calls` (provenance log). Migration `r1a2b3c4d5e6` (PG-verified head).
  Real adapters execute in an isolated subprocess with wall-clock timeout
  (`run_adapter_isolated`); cancellation is cooperative via per-run events.
- Authorized research/retrieval tools: allowlist (`web_search`, `page_fetch`) +
  `intelligence:research` scope; every call durably recorded with query digest, source
  URLs, access date; retrieved content is EVIDENCE_ONLY and injection-scanned — never
  instructions. No implementation in this deployment fails closed (403).
- Prompt-injection protections: hard-block patterns (credential-exfiltration requests,
  URL exfiltration) rejected 400 fail-closed; softer override patterns neutralized in
  place with recorded scan actions; provenance stamps on every run.
- Laya hardware blocker PRESERVED: `LayaAdapter.load()` refuses on hosts below 8 GB
  (this host MemTotal 2,030,376 kB) with `ProviderDisabledError` recording the measured
  blocker; no load configuration is retried.
- API: `/v1/intelligence/providers`, `/advise/durable`, `/budgets`, `/runs`,
  `/tools/call`, `/tools/calls` (scoped; tenant-isolated).
- Evidence: `tests/test_intelligence_g04.py` 21 passed; Journey G04
  `scripts/demo_md018_journey_g04_evidence.txt` **12/12 PASS** via public HTTP.


## Checkpoint MD018-G05 — Genesis Generative Discovery Engine (IMPLEMENTED_AND_TESTED)

Commit `e630fb738a9fd32dfc632deda8c1727344544d24`. The G04 intelligence layer is
integrated into the G01 deterministic loop as a PROPOSE-only layer:

- New versioned tasks `discovery-focus`, `inverse-discovery`, `blocker-diagnosis`
  (DRAFT→EVALUATED in synthetic scope) with versioned vocabularies; forward + inverse
  discovery; AI-generated advisory hypotheses via the allowlisted synthetic adapter.
- G02 alternatives (materials/applications/transformations) listed only when REVIEWED
  and non-speculative; semantic similarity never merges entries.
- G03 evaluator-guided refinement maps UNRESOLVED hypotheses to gap actions.
- Intervention synthesis references only deterministic plan actions; alternative futures
  are declared scenario bounds — lower-bound only, never EVSI.
- Hypothesis dedup (subject fingerprint) + diversity cap (4/task); persistent state in
  `session.state["generative"]`; advisory run ids in programme provenance and receipts.
- Explicit activation (env `CRR_GENESIS_GENERATIVE` or session bounds `generative: true`);
  default off; fails closed without an inference budget; deterministic statuses never
  reclassified (verified: SUPPORTED/REJECTED/UNRESOLVED unchanged).
- Evidence: `tests/test_genesis_g05.py` 7 passed; Journey B
  `scripts/demo_md018_journey_b_evidence.txt` **11/11 PASS** via public HTTP (synthetic
  generative inference; real Laya remains hardware-blocked).

## Classification snapshot (updated)

- IMPLEMENTED_AND_TESTED: Package 00; G01 Genesis + hardening; G02 knowledge infrastructure;
  G03 qualification capital; G04 Jev AI-integration + research infrastructure; G05 generative discovery engine;
  Journey C 12/12; Journey D 21/21; Journey G04 12/12; Journey B 11/11; A/B reuse experiment.
- BLOCKED_EXTERNAL: founder-accessible GitHub publication (connector unsupported / api 403);
  Config C real Laya inference.
- BLOCKED_DECISION: transformed-workflow contracts B1–B6 (per-item founder approval required;
  not adopted via the knowledge registry).
- MISSING / in progress: G06–G13 per directive (continuing without founder confirmation);
  journeys A–L beyond C/D; full localization; Packages 02–04, 09–11, 16–17 surfaces.

## Classification snapshot (MD018)

- IMPLEMENTED_AND_TESTED: Package 00; Genesis persistence; deterministic discovery loop;
  investigation policy (bounded, abstaining); atomic budgets; receipts; value ledger; learning
  episodes; Journey C.
- BLOCKED_EXTERNAL: founder-accessible GitHub publication (connector unsupported / api 403);
  Config C real Laya inference (host 2,030,376 kB < 8 GB; no load retries per policy).
- BLOCKED_DECISION: transformed-workflow contracts B1–B6 (MD018 is not blanket approval;
  per-item founder approval still required before canonical adoption — Journey E/Package 07
  transformed contracts remain pending).
- MISSING / in progress: Packages 02–04, 09–11, 16–17 surfaces beyond the Genesis core above
  (Workspace navigation areas, Cloud async jobs, simulation lab, comparative benchmarks,
  journeys A–L beyond C, full localization).

## G06 checkpoint (ad6ef91) — Advanced Economic Intelligence & Investigation Optimization

- **Committed:** `ad6ef91` on `release/crr-v1-candidate`.
- **Module:** `src/crr/genesis_voi.py` — exact `Fraction`/`Decimal` arithmetic only (no float drift).
  `checked_distribution` rejects any declared distribution whose sum != exactly 1 and never silently
  renormalizes; likelihood rows validated per-value via `checked_likelihood`.
  `bayes_update` (zero-evidence observation -> posterior = prior, recorded, no 0/0), `evsi`/`evpi`,
  `voi_of_action`, `sequential_plan` (bounded lookahead <= 3, node cap 512, planning never spends),
  `detect_redundant` (unknown-set coverage, not similarity), `check_prerequisites`,
  `portfolio_optimize` (exact 0/1 branch-and-bound knapsack), `value_of_computation`,
  `adaptive_reasoning_depth`, `economically_justified_stop` (stop iff max net VOI <= epsilon),
  `fixed_policy_comparison` (same declared model, synthetic-labeled disclaimer).
- **HTTP:** `POST /v1/genesis/sessions/{id}/plan-sequential` and `/voi-compare`; results persisted in
  session state; EVSI labeled and computed only from the declared joint model — scenario-bound deltas
  remain conservative lower bounds, never labeled EVSI. Actual spend only via the atomic
  reserve/settle ledger (idempotent); HUMAN_REQUIRED actions never auto-run.
- **Latent bug fixed:** SQLite stores `ExactDecimal` as TEXT, so `ck_budgets_amounts` compared
  lexically ('5' > '100') and rejected valid atomic reserves (500 on first real reserve).
  Migration `s2a3b4c5d6e7` recreates the budget/reservation amount CHECKs with
  `CAST(... AS NUMERIC)` (no-op on PG NUMERIC); model `__table_args__` updated to match so
  `create_all` enforces the same constraint in tests.
- **Tests:** `tests/test_genesis_voi_g06.py` = 11 passed (EVSI/EVPI exact values, sum!=1 rejected,
  no renormalization, zero-evidence, bounded plan + budget, redundancy by unknowns,
  prerequisites, portfolio vs brute force, VoC, adaptive depth, justified stop,
  fixed-policy comparison, HTTP surface, cross-tenant 404, 401).
- **Journey C2 (G06): 14/14 PASS** — `scripts/demo_md018_journey_c2_evidence.txt`
  (declared-model plan EVPI=20 / net VOI=1, bounded first action, justified stop, portfolio,
  Genesis-vs-fixed delta, atomic reserve idempotent replay + settle, remaining=95,
  sum!=1 -> 422, 401 unauth).
- Combined suites: genesis + intelligence = 86 passed, 1 skipped (chunked).

## G07 checkpoint (f0874f3) — Advanced Core and Industrial Economic Computation

- **Committed:** `f0874f3` on `release/crr-v1-candidate`.
- **Module:** `src/crr/industrial_economics.py` — exact Decimal/Fraction only (floats/bools
  rejected). Cost-per-conforming-output (zero conforming output -> null, never 0; mass
  conservation enforced), qualification/quality/rejection/conversion/transition-cost model,
  participant-specific buyer/supplier economics, uncertainty-aware scenario bounds (probability-free,
  never labeled EVSI) + min-max-regret robust optimization with explicit optimality boundary,
  competing-opportunity portfolio via exhaustive 2^n oracle (<=24 items, brute-force-verified),
  shared-capacity allocation with conservation invariants, bounded capability-gap economics,
  multi-stage transformation with exact cross-stage conservation (final+rejected+residual+
  unaccounted == input); transformation definitions never prove execution.
- **HTTP:** `POST /v1/industrial-economics/{stage,multi-stage,portfolio,robust}` under
  `economic_models:read`; 401 unauth; 422 on invariant violations.
- **Held contracts:** no contract/reservation/execution surface added — B1–B6 remain
  BLOCKED_DECISION; held transformed contracts did not block this independent G07 work.
- **Tests:** `tests/test_industrial_economics_g07.py` = 19 passed (incl. brute-force oracle
  comparison, conservation invariants, HTTP surface). **Journey G07 7/7 PASS**
  (`scripts/demo_md018_journey_g07_evidence.txt`). Combined suites: 105 passed, 1 skipped.

## G08 checkpoint (a3e9e9a) — Learning Intelligence and Economic Discovery Network

- **Committed:** `a3e9e9a` on `release/crr-v1-candidate`.
- **Module:** `src/crr/discovery_network.py` — learning derived ONLY from episodes with
  explicit `LEARNING_ALLOWED` reuse permission (descriptive counts, never a probability
  model, never used to authorize); persistent industrial intentions with declared-watch
  monitoring (UNKNOWN fields/conditions fail closed); confidential discovery (cross-tenant
  results fully invisible — no existence leaks); negative knowledge as first-class records
  suppressing re-proposal by recorded rejection (not similarity); value attribution
  preserving ledger stages exactly (strict progression; never merged or promoted);
  exact decimal amounts only.
- **Tests:** `tests/test_discovery_network_g08.py` = 5 passed. Combined suites: 71 passed,
  1 skipped.

## G09 checkpoint (2d03160) — Complete CRR Workspace (i18n/a11y portion)

- **Committed:** `2d03160` on `release/crr-v1-candidate`.
- **Module:** `src/crr/workspace_i18n.py` — explicit en/ar translation catalogue
  (every key present in both locales; unknown keys fail closed to the key itself),
  locale normalization (`ar-SA`→`ar`, unsupported→`en`), RTL direction for Arabic,
  role-from-scopes mapping (fail-closed to VIEWER), role-specific nav links
  (links outside the role's set are never rendered), accessible page shell
  (`lang`/`dir`, skip-to-content link, `<main>` landmark, aria-labeled nav,
  table captions + `scope="col"`, inline CSS only for the sandboxed preview).
- **HTTP:** `GET /workspace/i18n/{locale}` (path locale, `?lang=`, Accept-Language
  negotiation) and `GET /v1/i18n/catalogue`. Admin role sees the Genesis link;
  analyst does not. Unauthenticated → 303 to login.
- **Tests:** `tests/test_workspace_i18n_g09.py` = 8 passed. Combined suites:
  91 passed, 1 skipped.

## G10 checkpoint (1054a9c) — Complete CRR Cloud (jobs, usage, events, agent interop)

- **Committed:** `1054a9c` on `release/crr-v1-candidate`.
- **Module:** `src/crr/cloud_jobs.py` — durable async-job state machine with idempotent
  tenant-scoped submission, claim-time scope authorization, explicit retry path
  (RUNNING->QUEUED while attempts < max, then FAILED), and HUMAN_REQUIRED kinds never
  auto-claimed; exact-decimal usage ledger with declared per-meter caps failing closed;
  outbox event delivery (https-only webhook endpoints, subscription filtering, idempotent
  (event, endpoint) planning, failures FAILED_RETRYABLE, never dropped); external
  AI-agent interop limited to read-only agent-allowed surfaces with per-call usage
  attribution and injection scanning (agent content is evidence-only, never instructions).
  UNKNOWN job kinds/surfaces fail closed; authorization boundaries unchanged.
- **Tests:** `tests/test_cloud_jobs_g10.py` = 8 passed. Combined suites: 87 passed, 1 skipped.

## G11 checkpoint (51c0e0d) — Industrial Simulation and Research Lab

- **Committed:** `51c0e0d` on `release/crr-v1-candidate`.
- **Module:** `src/crr/simulation_lab.py` — declared seeded `SyntheticEnvironment`
  (materials/stages/demands/capacity, exact Decimal validation, fail-closed);
  `run_environment` is fully deterministic with a sha256 canonical digest;
  `reproducibility_check` proves N identical runs; `FROZEN_CASES` pin expected
  digests and `run_frozen_suite` verifies them — any drift in inputs, ordering
  or arithmetic fails the case. The lab exposes no contract/reservation/execution/
  budget/provider surface; results are labeled SYNTHETIC evidence only.
- **Tests:** `tests/test_simulation_lab_g11.py` = 6 passed (incl. drift detection
  via tampered digest and changed seed). Combined suites: 93 passed, 1 skipped.

## G12 checkpoint (905ef5c) — Scientific Validation

- **Committed:** `905ef5c` on `release/crr-v1-candidate`.
- **Journey G12:** `scripts/demo_md018_journey_g12.py` — 9/9 PASS
  (`scripts/demo_md018_journey_g12_evidence.txt`): frozen simulation suite byte-identical
  across runs; Genesis-vs-fixed-policy benchmark on the same declared model; VOI invariants
  (invalid distribution -> 422, never renormalized); exact cost-per-conforming-output;
  replay of journeys B (11/11), C2 (14/14), G07 (7/7); 401/404 auth boundaries; advisory/
  synthetic labeling intact.
- **Tests:** `tests/test_scientific_validation_g12.py` = 6 passed — hand-computed EVSI/EVPI
  oracle, frozen-suite drift detection, journey evidence integrity, cross-process
  reproducibility. Combined suites: 99 passed, 1 skipped.

## G13 checkpoint (95fe99e) — Final System Integration and Release Assurance — G04–G13 COMPLETE

- **Committed:** `95fe99e` on `release/crr-v1-candidate`. **All of G04–G13 is now
  implemented, tested, journeyed, and committed.**
- **Module:** `src/crr/release_assurance.py` — declarative fail-closed assurance checks
  (any exception = NOT PASSED, never assumed): module-import scan with banned-import
  detection (core never imports laya/torch/transformers), frozen evaluation cases,
  VOI invariants (exact EVPI, sum==1 enforcement), economics conservation, job
  retry termination + usage-cap fail-closed + HUMAN_REQUIRED never auto-run,
  i18n catalogue completeness + role fail-closed, discovery-network permission gating.
  `run_default_assurance()` = 7/7 PASS.
- **Release journey:** `scripts/demo_md018_release_assurance_g13.py` — **8/8 PASS**
  (`scripts/demo_md018_release_assurance_g13_evidence.txt`): in-process checks 7/7;
  401 unauth; 404 cross-tenant/unknown (no existence leak); read endpoints 200 within
  the declared 1500 ms budget (worst 5 ms); atomic reserve idempotent replay + settle
  (remaining=45); restore-verified recovery bundle present at HEAD; evidence journeys
  B (11/11), C2 (14/14), G07 (7/7), G12 (9/9) all replay green.
- **Tests:** `tests/test_release_assurance_g13.py` = 5 passed (incl. fail-closed check
  semantics). **Combined G04–G13 suites: 143 passed, 1 skipped.**
- **Standing blockers unchanged:** GitHub publication BLOCKED_EXTERNAL (recovery bundles
  maintained in /home/user/mvp17-recovery, latest restore-verified per checkpoint);
  B1–B6 transformed contracts BLOCKED_DECISION (not reopened); Laya hardware blocker
  preserved (host < 8 GB, never retried); synthetic labeling, fail-closed, UNKNOWN-blocks-
  authorization, exact arithmetic, distinct gates, AI never self-authorizes — all preserved.

## MD018-FINAL checkpoint (452dd44) — complete software implementation assignment

- **Committed:** `452dd44` on `release/crr-v1-candidate`.
- **Baseline verified:** full SQLite regression 595 passed / 0 failed / 1 skip (PG-gated
  test; passes 9/9 under PostgreSQL); PG regression 27 passed (PG 18.6, incl. backup/restore
  drill with pg_dump on PATH).
- **New this assignment:** scaled simulation lab (100 orgs, 10 material families, 1,102
  records, 100 capabilities, 152 opportunities, 200 frozen scale cases, leak scan,
  scaling workload; dataset `datasets/simulation_population_v1.json`);
  benchmark arms A–G (`benchmarks.py` + frozen record; A/B/E/F/G EXECUTED, C BLOCKED_HARDWARE,
  D PARTIAL — nothing fabricated); journeys A,F,G,H,I,J,K,L 16/16 (E preserved BLOCKED_DECISION);
  Workspace 17-area section surface with role-scoped fail-closed navigation and ar/en+a11y;
  webhook HMAC-SHA256 signatures with replay protection; local verification package
  (`local-verification/`, entry point `verify.py`, latest run 12 PASS / 1 BLOCKED / 0 FAILED,
  results in `results.json`); reconciliation + final verdicts in
  `docs/programme/MD018_FINAL_RECONCILIATION.md`.
- **Final delivery package** in `/home/user/mvp17-recovery/`: `crr-md018-final-delivery.bundle`
  (full history), `md018-final-delivery-patches.patch`, `SHA256SUMS-md018-final-delivery`,
  `REFS-md018-final-delivery.txt` (HEAD 452dd44), `DELIVERY-md018-final-delivery.txt`, and
  portable tarball `crr-md018-final-delivery.tar.gz` (3.7 MB, no secrets). Restore-verified
  into a fresh clone: HEAD/TREE identity match, 37 spot tests pass. GitHub remains
  BLOCKED_EXTERNAL; the workspace delivery package is the authorized export mechanism.
