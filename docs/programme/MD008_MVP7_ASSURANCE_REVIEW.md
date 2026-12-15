# MD008 — Focused MVP-7 Computational Assurance Review (§9.1–9.10)

**Reviewed lineage:** `feat/mvp-08-product-proof` @ **0d32cf2** (MVP-7 content as delivered at
`2c38c53` on `feat/mvp-07-opportunity-engine`, plus the MD008-E confirmed-defect corrections at
`cccd515` and the benchmark re-run at `0d32cf2`). Base `main` = `2a782b1` (unchanged, latest main CI
run 48382027552 success). This review is **read-only with respect to MVP-7 semantics**: only
confirmed defects were changed, each with regression tests.

Classification vocabulary: **confirmed defect** (fixed in MD008-E), **correct** (verified, no
change), **documented limitation** (correct behavior, disclosed), **spec conflict**, **out of scope**.

## 9.1 Economics completeness and ranking semantics — CONFIRMED DEFECT → FIXED (cccd515)

- Defect: an omitted-but-applicable cost component (transport, fixed costs) was disclosed in
  `not_included` yet the candidate still received `COMPARABLE` and could be **ranked** — an
  incomplete cost set could receive a favorable rank.
- Fix: new `EconomicsStatus.PARTIAL`; omitted applicable components → `PARTIAL` with a disclosed
  partial total and `per_output_unit`, but `rank = null` and exclusion from `ranking.ordered`.
  Justified omissions are now explicit request flags (`transport_applicable`,
  `fixed_costs_applicable`, default `true`); a supplied transport cost combined with
  `transport_applicable: false` is rejected fail-closed.
- Regression tests: `test_missing_transport_is_disclosed_not_zero` (updated),
  `test_declared_not_applicable_omission_stays_comparable_and_ranked`,
  `test_supplied_transport_with_not_applicable_flag_is_rejected`,
  `test_partial_economics_discloses_partial_total_and_stays_unranked`,
  `test_assessment_economics_applicability_flags_are_plumbed_through`.

## 9.2 Perspectives — CORRECT

BUYER total = material + processing + transport + fixed (delivered cost); SUPPLIER total =
material − (processing + transport + fixed) (net recovery). Ranking by `per_output_unit` over the
demand's `quantity_target`, buyer ascending / supplier descending, deterministic tie-break by
candidate id. Ranking never overrides a physical rejection. No change.

## 9.3 Transformation economics — CORRECT (documented limitation)

Required input = `quantity_target / yield_target` computed as an exact `Fraction`; a
non-terminating division yields `UNKNOWN` (fail-closed), never a rounded float. Processing cost
is read per input unit. Verified by
`test_economics_direct_cheaper_than_transformed_and_yield_matters`.

## 9.4 Material knowledge vs state-label evidence — CONFIRMED DEFECT → FIXED (cccd515)

- Defect: `mandatory_unknowns` (missing required quality evidence) were computed for `DIRECT`
  routes only; `TRANSFORMATION` routes could be ranked with the same evidence gap.
- Fix: `_mandatory_unknowns(source, demand)` now applies to every route kind.
- Regression test: `test_transformation_route_mandatory_unknowns_block_ranking`.
- Documented limitation: material compatibility is still decided by `state_type` labels, not by
  a material knowledge graph; the knowledge layer is MD008-G and is **not active**.

## 9.5 Availability semantics — CORRECT (fail-closed)

Availability = current state quantity − ACTIVE, unexpired reservations (expiry evaluated against
the real clock). A mixed-unit reservation raises `DomainError`, which degrades to an
`AVAILABILITY_UNKNOWN` blocker with `available_quantity = null` — never a guessed number. The
endpoint is read-only, so no over-allocation is possible. No change.

## 9.6 Search bias and truncation — CONFIRMED DEFECT (disclosure) → FIXED (cccd515)

- Defect: scan limits (`max_demands`/`max_sources`) silently skipped records; the MVP-7 benchmark
  reported `truncated: false` at n=1000 while scanning 50 of 1000 demands.
- Fix: provenance now reports `records_available_for_consideration` and `records_scanned`; when
  they differ, `completeness.truncated` is `true`. No prefiltering was introduced — an attempted
  state-type prefilter was deliberately rejected because it would have silently dropped
  INFEASIBLE candidates and their blockers (a completeness regression in the disclosure sense).
- Regression tests: `test_assessment_provenance_discloses_available_vs_scanned_records`;
  benchmark re-run at 0d32cf2 now reports `truncated: true, available=1000, scanned=50` at n=1000
  (`benchmarks/results/mvp7_benchmark_20261210T005246Z.json`).

## 9.7 Mandatory unknowns — CORRECT (gate) + see 9.4

Ranking requires `FEASIBLE` + no `mandatory_unknowns` + `COMPARABLE` economics. After the 9.1 fix,
`PARTIAL` also blocks ranking. Verified by the ranking-gate tests.

## 9.8 Provenance and reproducibility limits — CORRECT, STRENGTHENED (cccd515)

Provenance carries engine source, `assessment-0.1` contract version, unit-registry version,
reserved quantity, and (new) `economics_limitations` disclosing: single transport leg assumed;
ranking covers comparable feasible candidates only and is not network-wide optimization. The
benchmark records commit SHA, seed, Python and platform. All quantities/money are exact `Decimal`;
no floats. Documented limitations remain: state-label compatibility (9.4), single-leg transport,
no FX conversion, no multi-leg logistics.

## 9.9 Benchmark fairness — DOCUMENTED LIMITATION

The pairwise baseline issues up to 25 separate HTTP calls to `/v1/routes/compute` (per-request
auth/scope/session overhead each time) against one batched read-only assessment call, and
`routes/compute` may persist state where assessments never write. The comparison therefore
measures request overhead, not equal algorithmic work; it is a conservative lower bound. A
`baseline_fairness_note` is now embedded in every benchmark report. Numbers at 0d32cf2 (seed 7):
resource-first 18.4/39.7/45.9 ms, demand-first 18.1/39.6/41.4 ms vs pairwise-25
88.7/206.1/208.8 ms at n=10/100/1000.

## 9.10 Read-only authority — CORRECT

Both endpoints require scope `assessments:compute`, are tenant-filtered (cross-tenant ids → 404),
and perform no writes: `test_resource_first_endpoint_discovers_routes_and_is_read_only` asserts the
canonical `ResourceState` row is untouched (quantity and version unchanged). Assessments grant no
authorization; UNKNOWN blocks.

## Verification at 0d32cf2

- `ruff check src tests benchmarks`: clean; `ruff format --check`: clean.
- `mypy` (CI scope: domain, models, schemas, unit_registry, database, bootstrap): no issues.
- `pytest -q`: **307 passed, 27 skipped** (PostgreSQL-gated tests skip without
  `CRR_TEST_POSTGRES_URL`; SQLite is the CI configuration).
- Assessment tests: 37 passed (30 MVP-7 + 7 MD008-E regression tests).

## Revised MVP-7 acceptance statement (proposed — founder decision required)

> MVP-7 (read-only resource-opportunity assessment engine, contract `assessment-0.1`) is proposed
> for acceptance as reviewed on branch `feat/mvp-08-product-proof` at commit **0d32cf2**, which
> contains the MVP-7 deliverable originally committed at `2c38c53` plus the MD008-E confirmed-defect
> corrections (`cccd515`) and the corrected benchmark disclosure (`0d32cf2`), all covered by 307
> passing tests. Acceptance covers the deterministic assessment semantics, fail-closed availability
> and unknown handling, disclosed economics limitations, read-only authority and tenant isolation
> of the assessment endpoints — and nothing beyond them: it is **not** independent validation, not
> commercial validation, not production readiness, and not activation of any knowledge layer.
> Founder acceptance of MVP-7 at 0d32cf2 is requested; it is not declared here.
