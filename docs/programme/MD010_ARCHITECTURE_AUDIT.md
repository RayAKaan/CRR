# MD010 Checkpoint 01 — complete product architecture audit

**Date:** 2026-12-10 · **Branch:** `feat/mvp-10-core-product` · **Method:** actual source
and test inspection (`src/crr/`, `tests/`, `contracts/`, `benchmarks/`), not documentation
inference. Classifications: Implemented+tested / Implemented with limitations /
Partially implemented / Documented only / Missing / Blocked by external dependency /
Deferred by decision / Outside current product boundary.

## Capability matrix (30 dimensions)

| # | Capability | Classification | Evidence |
|---|---|---|---|
| 1 | Resource representation | Implemented+tested | `Resource`/`ResourceState` models, domain/resource_state.py, tests |
| 2 | Resource state & availability | Implemented+tested | exact reservation subtraction; fail-closed on unit mismatch (demo dataset E) |
| 3 | Industrial demand | Implemented+tested | `Demand` model + domain/demand.py, min/target/max, timing, quality reqs |
| 4 | Processing capabilities | Implemented+tested | `Capability`, capacity, operating window, processing cost convention |
| 5 | Transformation definitions | Implemented+tested | input/output specs, yield min/target/max, eligible capabilities |
| 6 | Material knowledge | Implemented with limitations | synthetic fixtures only; versioned revision now cited in provenance; MD008-G NOT ADMITTED |
| 7 | Physical constraints | Partially implemented | state type, quantity, units, location, timing evaluated; deeper physics NOT modeled (disclosed) |
| 8 | Quality constraints | Partially implemented | required-keys presence enforced as mandatory unknown; value-level matching not modeled (disclosed) |
| 9 | Quantity conservation | Implemented+tested | exact Fraction/Decimal arithmetic; non-terminating → UNKNOWN |
| 10 | Regulatory applicability | Implemented with limitations | state-label based eligibility; blocks routes; no legal conclusions |
| 11 | Safety constraints | Implemented with limitations | SAFETY_BLOCK label-based; no certification authority |
| 12 | Forward (resource-first) discovery | Implemented+tested | `/v1/assessments/resource`; bounded, disclosed |
| 13 | Reverse (demand-first) discovery | Implemented+tested | `/v1/assessments/demand`; same evaluation path |
| 14 | Transformation-aware routing | Implemented with limitations | direct + single transformation; multi-hop deferred (design in MD010_ROADMAP) |
| 15 | Delivered economics | Implemented+tested (after MD010 fix) | BUYER/SUPPLIER perspectives; supplier net defect corrected this milestone |
| 16 | Mathematical optimization | Documented only | ranking over comparable feasible candidates; explicitly not network-wide optimization |
| 17 | Blocker discovery | Implemented+tested, strengthened in MD010 | categorized blockers + quantified shortfall + new remediation hints |
| 18 | Counterfactual opportunity analysis | Implemented in MD010 (bounded) | `/v1/assessments/scenario`; hypothetical-only, non-mutating, clearly marked |
| 19 | Commercial coordination | Outside current product boundary | offers/agreements/transactions exist as models; no execution authority |
| 20 | Physical execution | Outside current product boundary | execution operations modeled; all gated; no authorization from assessment |
| 21 | Evidence & verification | Partially implemented | provenance, versions, evidence status labels; verification service exists; no independent review yet |
| 22 | Network intelligence | Deferred by decision | no network-wide optimization (P-roadmap item) |
| 23 | Enterprise interoperability | Partially implemented | versioned JSON contracts, OpenAPI, stdlib example client; no ERP integrations |
| 24 | Computational APIs | Implemented+tested | `/v1/assessments/{resource,demand}` + MD010 `/v1/assessments/scenario`; scoped auth, rate limit, body cap |
| 25 | User-facing workflows | Implemented with limitations | synthetic Workspace: intake, run, results, blockers, export JSON/CSV; demo-only auth |
| 26 | Security | Implemented with documented limitations | key lifecycle, tenant isolation, HttpOnly/Lax cookie, rate limit, safe errors; Content-Length-only body cap; process-local limiter |
| 27 | Reliability | Partially implemented | deterministic engine, migrations, transaction invariants; PG assurance blocked (external) |
| 28 | Computational performance | Implemented+tested (MD010 benchmark) | seeded 10/100/1000/10000 benchmark; bounded scans disclosed; index retrieval |
| 29 | Deployment | Implemented with limitations | disposable demo env reproducible; no public production deployment (prohibited) |
| 30 | Observability | Partially implemented | structured errors, provenance, audit/outbox models; no metrics/monitoring stack |

## Architectural findings

- **Duplicated functionality:** none found; both assessment directions share one
  `_evaluate_pair` path (verified by tests).
- **Inconsistent contracts:** one confirmed defect — supplier-perspective net recovery
  did not subtract supplier-borne costs (contract doc vs implementation mismatch);
  **corrected in MD010** with regression test.
- **Unresolved architectural decisions:** bounded multi-transformation routing design
  (held; decision package in MD010_ROADMAP); PROCESSOR economic perspective (needs fee
  semantics decision).
- **Missing invariants:** none new found; existing invariants (conservation, tenant
  isolation, deny-by-default) re-verified by full suite.
- **Retrieval inefficiency:** transformation matching rescanned the transformation list
  per evaluated source; replaced in MD010 with a per-assessment input-state index
  (identical semantics, verified by unchanged test results + oracle tests).
