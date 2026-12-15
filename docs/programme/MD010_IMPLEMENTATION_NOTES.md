# MD010 implementation notes (Checkpoints 02–11, 14, 16)

**Branch:** `feat/mvp-10-core-product` · **All changes additive or defect-correcting; no
breaking contract changes** (base API surface test passes: no path/method removed).

## CP02 — integrated first-product boundary

The complete workflow (represent resource → represent demand → represent capability →
discover → evaluate transformations → constraints → economics → blockers → provenance →
export) is demonstrable end-to-end via `/v1/assessments/resource`,
`/v1/assessments/demand`, the new `/v1/assessments/scenario`, the Workspace run pages
and JSON/CSV export. Minimum missing functionality identified and implemented: an
explicitly hypothetical scenario primitive and actionable blocker remediation. No
physical execution or commercial authority was added to make the demo look complete.

## CP03 — canonical representation

Audited: industry-agnostic (state types are strings; HDPE/aluminum/OCC appear only in
synthetic fixtures and demo datasets, never in the core). Canonical vs declared vs
derived vs hypothetical vs verified vs unknown are distinct (provenance dicts, quality
markers, `HYPOTHETICAL_ESTABLISHED_NOT_VERIFIED`). Exact arithmetic preserved. New
oracle test proves an OCC stream works with zero core changes. No representation defect
found; no rewrite performed.

## CP04 — versioned knowledge foundation

- `KNOWLEDGE_REVISION = "synthetic-fixtures-2026-12-10-r1"` + `knowledge_revision()`;
  every assessment response now cites `provenance.knowledge_revision`.
- Added a third contrasting synthetic material family (`synthetic_occ_bales`,
  `OCC_BALE`) to demonstrate architectural generality.
- MD008-G / MD009 knowledge proposals remain **NOT ADMITTED**; catalogue API stays
  default-disabled; no external claims promoted.

## CP05 — deterministic reasoning completeness

PASS/FAIL semantics live in `RouteStatus` (FEASIBLE/INFEASIBLE with rejection codes);
UNKNOWN is enforced via `mandatory_unknowns` (blocks ranking) and `EconomicsStatus.UNKNOWN`;
NOT_APPLICABLE via `EconomicsStatus.NOT_APPLICABLE` (economics not requested) and
`not_included` disclosures. Unimplemented conditions (value-level quality matching,
deeper physics) are exposed as limitations, never treated as satisfied. AI/Jev remains
advisory-only and is not integrated.

## CP06 — bidirectional discovery

- Transformation retrieval now uses a per-assessment input-state index
  (`_transformations_by_input_state`) — semantics byte-identical (full suite unchanged),
  repeated O(T)-per-source scans removed.
- Bounded scanning remains disclosed: `records_available_for_consideration` vs
  `records_scanned`, `completeness.truncated`, `evaluated_routes`. No prefiltering that
  could silently exclude candidates; no new search infrastructure.
- Oracle test: 60 demands with `max_demands=50` → scanned 50, available 60 (API discloses).

## CP07 — transformation routing

Direct + single-transformation baseline re-verified (yield economics oracle test). Bounded
multi-transformation routing **not implemented** — requires consequential contract
decisions; consolidated design + founder decision package in `MD010_ROADMAP.md`.

## CP08 — economics

- **Confirmed defect corrected:** supplier net recovery now = material −
  (processing + transport + fixed) per the assessment contract; previously it returned
  the gross material price (costs silently dropped). Regression test:
  `test_regression_supplier_net_subtracts_processing_and_transport`.
- Oracle tests: yield change flips preferred route (hand-derived 2100 vs 1440 vs 1900
  SAR cases); PARTIAL excluded from ranking; INCOMPARABLE on currency/unit conflict;
  unknown costs never zero.
- PROCESSOR perspective: deferred (needs fee-semantics decision) — decision package item.

## CP09 — blocker & counterfactual intelligence

- Blockers now carry `remediation` hints (static, category-level, advisory; never a
  feasibility guarantee). Quantified shortfalls already existed.
- New endpoint `POST /v1/assessments/scenario` (read-only, scoped `assessments:compute`):
  applies explicit hypothetical overrides (`additional_quantity`,
  `established_quality_keys`, `transport_cost_per_unit`) to **in-memory copies only**;
  response marked `hypothetical.active=true`, `mutates_canonical_state=false`,
  `authorizes_operations=false`; empty overrides → 422; transport override without
  economics → 422. Canonical-state non-mutation proven by oracle + API tests.

## CP10 — reusable computational services

Primitive map: resource assessment (`/v1/assessments/resource`), demand assessment
(`/v1/assessments/demand`), hypothetical scenario evaluation
(`/v1/assessments/scenario`), plus existing routing/compute, catalogue (disabled),
workspace export. One new coherent interface added (scenario); no endpoint explosion, no
microservices. Contracts versioned (`assessment-0.1`, envelope v1/0.1); response schema
updated additively (`remediation`, `hypothetical`); stdlib example client unchanged and
still passing end-to-end.

## CP11 — integrated product experience

Audited the Workspace: intake forms, dataset picker (A–H), run pages with route
visualization, economics, blockers, completeness banner, JSON/CSV export, empty/error/
denied states exist. No frontend changes needed for coherence; no new dashboards. Synthetic
fixtures remain marked synthetic in the UI.

## CP12 — efficiency & correctness measurement

New seeded benchmark `benchmarks/mvp10_assessment_benchmark.py` at 10/100/1000/10000
records: `benchmarks/results/mvp10_benchmark_20261210T171026Z.json`. Result: scans are
bounded by `AssessmentLimits` (50 demands / 50 sources / 500 routes), so end-to-end
latency is flat ≈14–17 ms resource-first, ≈8–9 ms demand-first at n≥100, with
`truncated=true` disclosed — bounded search is not represented as exhaustive. Index build
cost is ~0.02 ms at n=10000.

## CP13 — reference oracle

`tests/test_mvp10_reference_oracle.py`: 17 hand-derived scenarios (direct economics,
reservation arithmetic, quantified shortfall in source unit incl. kg/t conversion,
mandatory-unknown blocking, yield-flip ranking, PARTIAL exclusion, bounded scan,
tenant isolation, OCC generality, scenario isolation/non-mutation, empty-override
rejection, API end-to-end + schema validation, supplier-net regression). The engine is
not its own oracle; every expectation is derived in the test from the contract.

## CP14 — security & authority boundaries

Re-reviewed: authentication (API keys with expiry/revocation/rotation, fail-closed),
object-level + tenant-scoped authorization, deny-by-default, request validation, body
cap (Content-Length only — documented limitation), HttpOnly/SameSite=Lax cookie, logout
invalidation, process-local rate limiting, safe error envelope, `_esc` on all workspace
interpolation, seeder refuses non-SQLite and existing non-empty SQLite. Assessment
services remain read-only: no transactions, reservations, canonical mutation, ownership,
qualification or scheduling authority — verified by negative tests. No new defect found;
no security weakened for demo convenience.

## CP16 — deployment reproducibility

Clean-install path verified: `uv sync --locked --extra dev` → ruff/format/mypy scope →
`pytest` (364 passed / 27 PG-gated skipped) → `alembic upgrade head` + `check` (SQLite)
→ `scripts/demo_seed.py` on a fresh file → `scripts/demo_run.py` 12/12 journey steps.
Production blockers documented: PG assurance (CI job), publication (401), no public
deployment authorized, no monitoring stack. No Kubernetes/cloud dependencies added.
