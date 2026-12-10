# CRR — MASTER DIRECTIVE 011: ADVANCED COMPUTATIONAL RESOURCE INTELLIGENCE COMPLETION AND ENGINEERING ACCEPTANCE PACKAGE

**Date:** 2026-12-10 (Asia/Calcutta) · **Branch:** `feat/mvp-11-advanced-computation` · **Tip:** `3797e134dc6277cfa3206faaa2ce79a6b1f47d2c` · **Tree:** `0dcd3e6ad75c7f3f364366de59d0a2e355aeb5c3` · **Base main:** `2a782b1ac4b81b076b277e165e7bbfd5af172ba8`

---

## 1. Purpose and scope
Extension of CRR from direct/single-transformation assessment (MD010, verified tip `c4313b8…`) to bounded depth-2 transformation routing, PROCESSOR economic perspective, read-only bounded optimization, and extended counterfactual/scenario computation — all synthetic/disposable (GOV-011-SF-01), all read-only, nothing authorized.

## 2. Governance
MD011-A `GOV-011-SF-01` honored: synthetic fixtures only; no real-world data, credentials, or commercial claims; package expires at founder disposition.

## 3. Starting point verification (CP00–CP01)
Branch created from the exact verified MD010 commit `c4313b8dfbe532556dfb629db593bfcbef97b845` (recovered from git, not invented); working tree clean; ancestry main ⊂ HEAD verified.

## 4. PostgreSQL disposition (CP02)
`psql` 17.12 client present; `/usr/lib/postgresql/17/bin/` contains only 19 client tools — no `postgres`/`initdb`/`pg_ctl`, no docker. The single bounded provisioning attempt is exhausted; PG assurance remains externally blocked. The 27 `CRR_TEST_POSTGRES_URL`-gated tests stay skipped; no further attempts made.

## 5. Baseline gate on the MD011 branch (CP03–CP08)
Before changes: 364 passed / 27 skipped, ruff clean, mypy CI scope clean. After changes: **379 passed / 27 skipped / 0 failed**; ruff check clean; ruff format 128 files OK; mypy (28-file CI scope) clean; alembic upgrade+check clean; demo journey 12/12.

## 6. Depth policy (MD011-B)
`MAX_ROUTE_DEPTH = 2`; `AssessmentLimits.max_depth` default **1** (accepted baseline preserved), cap 2 (deeper → 422 at the API). No unrestricted graph traversal, no multi-input-multi-output.

## 7. Cycle policy
Conservative and disclosed: no repeated transformation id; no intermediate state equal to the source state; no final output state equal to the source state (A→B→A). Rejections carry code `CYCLE_EXCLUDED`; provenance states these are **policy exclusions, not physical impossibility proofs**.

## 8. Depth-2 route evaluator
`src/crr/domain/multi_route.py::evaluate_depth_two_route` — reuses the same deterministic constraint semantics as the single-hop router (tenant boundaries, ACTIVE statuses, bidirectional capability↔transformation registration, location, state specs, time windows, capability/transformation/minimum-batch capacity, chained yield_min guarantee vs demand_min). Route id `route_{src}_{t1}_{t2}_{demand}`; legs carry the intermediate state type; `provenance.route_depth = 2`.

## 9. Intermediate-state validity (CP09)
An intermediate state is valid only where the first transformation's **output specifications** state_type satisfies the second's **input specifications** state_type (`intermediate_state_type`); material-label similarity alone is never sufficient.

## 10. Search efficiency
Depth-2 generation iterates the existing `_transformations_by_input_state` index per intermediate state — no re-scan of all transformations per candidate.

## 11. Disclosed limitation: single-site chaining
Both legs must run at the source/first-step location; multi-site transport legs between steps are **not modeled** and are disclosed in provenance (`limitation`).

## 12. Exact arithmetic
All chained yield math uses `Fraction` over exact `Decimal` inputs: `guaranteed_output` = input × Π yield_min; `required_input_for` = target / Π yield_target. No floats anywhere in authoritative paths.

## 13. CP51 reference oracle (hand-derived)
100 t × 0.8 × 0.75 → **80 t intermediate / 60 t guaranteed final**; required input for 80 t output = 400/3 t; for 30 t output → **50 t in, 40 t mid**. Implemented as exact assertions in `tests/test_mvp11_advanced_oracle.py`.

## 14. PROCESSOR perspective (MD011-C)
`EconomicPerspectiveChoice.PROCESSOR`: contribution = declared output price − declared input acquisition − processing − transport − fixed. Per-unit and total are exact. No profit, tax, or by-product inference.

## 15. Acquisition cost is declared-only
`economics.acquisition_cost_per_unit` is the only entry path; when absent, PROCESSOR economics are `UNKNOWN` with `missing` naming the field — never inferred, never ranked (regression-tested).

## 16. CP52 reference oracle (hand-derived)
100 t in; acquisition 500/t + processing 100/t (step 1) + 150/t × 80 t (step 2) + transport 6,000 fixed ⇒ **78,000 SAR cost for 60 t out = 1,300 SAR/t** (asserted as contribution −78,000 / −1,300 per unit at 0 SAR/t output price, with components itemized).

## 17. PARTIAL/UNKNOWN discipline preserved
Applicable-but-unsupplied cost components yield `PARTIAL` (never a complete ranking, never zero-filled) for every perspective; `UNKNOWN` blocks ranking/authority as before.

## 18. Read-only optimization (MD011-D)
`src/crr/domain/planning.py::optimize` — derived planning artifacts only. Declared model: linear per-unit economics, one optional shared-capacity constraint, optional source-availability constraint. Exact `Fraction` greedy (provably optimal under a single binding constraint) + exact post-validation asserts (nonnegativity, route maxima, both constraints).

## 19. Solver discipline
No LP solver or new dependency added; exact Fraction/enumeration preferred per standing constraint. Lockfile untouched.

## 20. Optimality honesty
Status is `OPTIMAL_WITHIN_DECLARED_MODEL` only when the shared capacity binds and the source constraint does not; otherwise `FEASIBLE_PLAN_NOT_PROVEN` / `INFEASIBLE` / `TRUNCATED_CANDIDATES` / `EMPTY`. Solver output is never authoritative; post-validation is deterministic and exact.

## 21. CP53 reference oracle (hand-derived)
Shared capacity 60 t; route A 40 t @ 300 + route B 40 t @ 200 per output unit ⇒ **plan A = 40, B = 20, total contribution 16,000**, capacity binding, source not binding. Asserted both at domain level and end-to-end over the API.

## 22. Server-side bounds
Depth ≤ 2 (422 beyond); optimization candidates ≤ 24 (`MAX_OPTIMIZATION_CANDIDATES`, enforced with DomainError; API truncates deterministically and discloses); existing demand/source/capability/transformation/route/body bounds unchanged.

## 23. CP30: completeness separation
`POST /v1/assessments/optimize` reports `assessment_completeness` (search: truncated flag, evaluated routes, records available vs scanned, max_depth) **separately** from `candidates_truncated` (optimization). No exhaustive-search claim is made when limits truncate.

## 24. Non-mutation (negative tests)
Optimizer and scenario/compare endpoints asserted read-only: reservation count and resource-state quantity identical before/after; no canonical mutation; `provenance.non_mutating = true`.

## 25. Extended counterfactuals (MD011-E)
`HypotheticalOverrides` extended with `demand_target_overrides` (bounded within [min,max]), `output_price_per_unit`, `acquisition_cost_per_unit`, `processing_cost_per_unit`, `additional_capacity` (per capability), `disable_transformation_ids`. All applied to **in-memory copies only**, marked in per-object provenance (`hypothetical_*` keys), response marked `hypothetical` / `hypothetical_only`; never verified evidence.

## 26. Scenario compare endpoint
`POST /v1/assessments/scenario/compare` runs baseline and scenario with identical inputs and returns both full results plus `comparison.top_ranked_per_demand` deltas (computational, not physical outcomes).

## 27. Validation gaps
Empty hypothetical → 422 `EMPTY_HYPOTHETICAL`; transport/acquisition override without economics → 422 `ECONOMICS_REQUIRED`; demand-target override outside [min,max] → DomainError; unknown shared capability → 404; capacity override above declared capacity → 422; wrong scope → 401/403. All tested.

## 28. Contract preservation
`assessment-0.1` response contract preserved — additive only: `limits.max_depth`, `completeness.limits.max_depth`, `economics.perspective=PROCESSOR`, new optional override fields, two new endpoints. `base_api_paths.json` additivity test passes (no endpoint/method removed or changed).

## 29. New modules
`src/crr/domain/multi_route.py` (depth-2 routing), `src/crr/domain/planning.py` (bounded optimizer). No microservices, no graph DB, no distributed solver, no duplicate engine, no speculative caching.

## 30. Tests added
15 MD011 oracle tests (`tests/test_mvp11_advanced_oracle.py`): CP51 ×3, CP52 ×2, CP53 ×2, depth bounds, cycle policy, PROCESSOR declaration discipline, API optimize/compare, non-mutation negatives, validation gaps.

## 31. Full suite result
**379 passed / 27 skipped (PG-gated) / 0 failed.**

## 32. Lint and types
`ruff check` clean; `ruff format --check` 128 files OK; `mypy` CI scope (28 files) — no issues.

## 33. Migrations
`alembic upgrade head` + `alembic check` clean (no schema change was needed; MD011 is computationally additive).

## 34. Demo
`scripts/demo_run.py` journey completes 12/12 on the synthetic seed.

## 35. Benchmarks
Existing MD010 benchmark remains valid (depth-1 path unchanged in complexity class); depth-2 adds a bounded per-candidate expansion over the input-state index, capped by `max_evaluated_routes`. A dedicated MD011 benchmark run is recorded as a remaining item (CP60) rather than claimed here.

## 36. Publication status (MD011-F)
GitHub `/user` still returns 401 — no real auth available. Per the granted decision, disposition is **local commit + verified recovery package**; no CI-passed or published claim is made.

## 37. Recovery package
`/home/user/mvp11-recovery/`: bundle (all heads incl. tip `3797e13…`), 19 patches (0001–0019 over main `2a782b1…`), `SHA256SUMS` **21/21 OK**, README with recorded tip/tree and restore/PR/rollback instructions. Disposable-clone import verified: checkout of the bundle reproduces tip `3797e134dc6277cfa3206faaa2ce79a6b1f47d2c` and tree `0dcd3e6ad75c7f3f364366de59d0a2e355aeb5c3` exactly.

## 38. Prior recovery package
`/home/user/mvp10-recovery/` remains intact and verified (MD010 tip `c4313b8…`, tree `3ee29f4e…`) — rollback target.

## 39. Deny-by-default and human authority
Unchanged: all new endpoints require scope `assessments:compute`; consequential transitions remain human-authorized; this package requests no transition.

## 40. Mandatory UNKNOWN blocks
UNKNOWN economics still block ranking/authority; PROCESSOR without declared acquisition is UNKNOWN; PG-gated assurance remains UNKNOWN/skipped. No ranking or authority is derived from any UNKNOWN.

## 41. Counterfactuals are hypothetical-only
Scenario outputs are labeled hypothetical, non-mutating, and non-authoritative; they never enter canonical state or become verified knowledge.

## 42. Optimization never authorizes
The optimizer output is a derived recommendation; it creates no reservation, no agreement, no execution, and commits no capacity. Negative tests enforce this.

## 43. Knowledge admission unchanged
MD008-G / MD009 remain NOT ADMITTED; `KNOWLEDGE_REVISION = synthetic-fixtures-2026-12-10-r1`; responses carry `knowledge_revision` provenance as before.

## 44. §12 exclusions honored
No physical operations, no knowledge admission, no production, no cross-tenant discovery; tenant-boundary tests continue to pass.

## 45. §71–§73
Not waiting on Gmail/outreach; commercial handoff update (MD010 `COMMERCIAL_HANDOFF.md` + MD011 delta) recorded as a remaining documentation item, not claimed as external validation; no external AI involved (Jev remains future work).

## 46. MD012 boundary
Work stopped at the MD011 acceptance boundary; MD012 not started.

## 47. MD010 acceptance disposition (carried)
Founder intent conditional on verified commit — `c4313b8…` verified; acceptance excludes independent/commercial validation, PG assurance, publication, production, regulatory approval, operational authority. MD011 inherits the same exclusions.

## 48. Files changed
`src/crr/domain/multi_route.py` (new), `src/crr/domain/planning.py` (new), `src/crr/domain/assessment.py`, `src/crr/assessment_api.py`, `src/crr/assessment_schemas.py`, `tests/test_mvp11_advanced_oracle.py` (new), `docs/CRR_API_CONTRACT.md`, `docs/programme/DECISIONS.md`, `docs/programme/STATUS.md`.

## 49. Commit
`3797e13` on `feat/mvp-11-advanced-computation`, one commit over verified MD010 tip `c4313b8…`; working tree clean at commit time.

## 50. Quantitative summary (§89)

| Metric | Value |
|---|---|
| Tests passed / skipped (PG-gated) / failed | **379 / 27 / 0** |
| MD011 oracle tests added | 15 (CP51 ×3, CP52 ×2, CP53 ×2, policy/validation/non-mutation ×8) |
| Ruff check / format | clean / 128 files OK |
| Mypy CI scope | 28 files, no issues |
| Alembic upgrade + check | clean |
| Demo journey | 12/12 |
| Route depth cap | 2 (default 1; >2 → 422) |
| Optimization candidate bound | 24, disclosed on truncation |
| Recovery package integrity | SHA256 21/21 OK; disposable import tip/tree match |
| New endpoints | 2 (`/v1/assessments/scenario/compare`, `/v1/assessments/optimize`) |
| New dependencies | 0 |
| Publication | none (401); local + verified recovery package per MD011-F |
| Physical/commercial/operational authorization granted | **0** |

**Disposition:** MD011 engineering implementation complete and committed locally with a verified recovery package; development acceptance only — not production, validation, publication, regulatory approval, or operational authority.
