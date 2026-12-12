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
