# CRR Assessment API contract (MVP-7, assessment-0.1)

**Status:** implemented on branch `feat/mvp-07-opportunity-engine` under Master Directive 007 (MD007-C/D/E/F/H). Additive, read-only, single-tenant. Existing v1 contracts are unchanged. Advisory computation only — an assessment never authorizes a physical or commercial action, never mutates canonical state, and never creates opportunities, offers, agreements, reservations or transactions.

Precedence: this document is an API contract layer under [GOVERNANCE](../programme/GOVERNANCE.md); the normative protocol, domain, validation, routing and API specs retain precedence over protocol semantics. Any conflict is logged as an audit finding, not silently resolved.

## 1. Endpoints

| Method | Path | Scope | Purpose |
|---|---|---|---|
| POST | `/v1/assessments/resource` | `assessments:compute` | Resource-first: given a ResourceState, discover authorized ACTIVE demands and evaluate direct + bounded single-transformation routes |
| POST | `/v1/assessments/demand` | `assessments:compute` | Demand-first: given a Demand, scan current resource heads and evaluate the same routes |
| POST | `/v1/assessments/scenario` | `assessments:compute` | MVP-10 read-only hypothetical (counterfactual) assessment: overrides apply to in-memory copies only; response marked `hypothetical` with `mutates_canonical_state=false`; grants no authorization |

POST is used for a complex read-only computation; it performs no write. Both endpoints return the standard envelope (`data` + `meta`).

## 2. Requests

```json
{
  "resource_state_id": "rst_a",           // or "demand_id" for demand-first
  "limits": {                             // all optional, 1..10000
    "max_demands": 50, "max_sources": 50, "max_capabilities": 100,
    "max_transformations": 100, "max_evaluated_routes": 500, "max_returned": 100
  },
  "economics": {                          // optional; omit for no economic ranking
    "currency": "SAR",
    "perspective": "BUYER | SUPPLIER",    // optional; default SUPPLIER (resource-first), BUYER (demand-first)
    "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
    "fixed_costs": [{"label": "testing", "value": "100", "currency": "SAR"}]
  }
}
```

All decimal inputs are strings parsed as exact decimals; floats are rejected. Unknown fields are rejected (422). Limits bound scanning, evaluation and returned results; reaching a limit sets `completeness.truncated = true` and is never reported as exhaustive.

## 3. Semantics

- **Tenant boundary.** All scanned records are filtered to the caller's organization. Cross-tenant object IDs return 404. No cross-tenant discovery (MD007-C).
- **Availability (MD007-E).** Resource-first evaluates the *current available* quantity: current ResourceState quantity minus active, unexpired reservations on that state, using the authoritative `active_reserved_quantity` (same canonical unit and registry version). Demand-first reports per-source availability in `provenance.source_availability`. If availability cannot be determined reliably, the result carries an `AVAILABILITY_UNKNOWN` blocker and no candidates rather than assuming full or zero availability. An assessment is a time-specific observation (`evaluated_at`), not a reservation or guarantee.
- **Feasibility.** Reuses the existing deterministic evaluators unchanged: `evaluate_direct_route`, `evaluate_transformation_route`, `evaluate_regulatory_eligibility`. Candidate `status` is `FEASIBLE` or `INFEASIBLE` with explicit `rejections`. Mandatory UNKNOWN conditions never become passes.
- **Material/quality.** Compatibility uses canonical `state_type` matching plus transformation input/output specifications. Assessment-level mandatory quality unknowns: if `demand.quality_requirements.required_keys` lists attributes absent from the source `quality`, the candidate carries `mandatory_unknowns` and is excluded from ranking. No material name is embedded in core algorithms; material families are data (state types, transformation specs, knowledge fixtures).
- **Economics (MD007-F).** Basis: the demand's `quantity_target` in its own unit. Material price is read from the declared convention `demand.pricing_constraints.price_per_unit = {value, currency}`; processing cost from `capability.processing_cost.per_input_unit = {value, currency, unit?}` (`unit` must equal the source unit or be `"input"`); transport and fixed costs come from the request's `economics` block. For a transformation route, required input = target output ÷ `yield_target` (exact; non-terminating → economics UNKNOWN). Buyer total = material + processing + transport + fixed (delivered cost); supplier total = material − (processing + transport + fixed) (net recovery). Ranking is by per-output-unit value (buyer ascending, supplier descending), deterministic tie-break by candidate id, over feasible candidates with `COMPARABLE` economics only. `UNKNOWN` (missing mandatory component) and `INCOMPARABLE` (currency/unit conflict) candidates are listed with `missing`/`reasons` and excluded from ranking. Omitted components are disclosed in `not_included` — never silently zero. An omitted component that is **applicable but not supplied** yields status `PARTIAL` (a partial total over the supplied components is disclosed, `per_output_unit` is computed, but the candidate is **excluded from ranking**); an omission explicitly declared not applicable via `transport_applicable: false` / `fixed_costs_applicable: false` is disclosed as `declared not applicable` and does not affect comparability. A supplied transport cost together with `transport_applicable: false` is rejected (fail-closed). No FX conversion. Ranking is not network-wide optimization and never overrides a physical rejection.
- **Blockers.** Rejection codes aggregate into categories (`QUANTITY_SHORTFALL`, `MATERIAL_OR_STATE_INCOMPATIBLE`, `CAPACITY_SHORTFALL`, `CAPABILITY_UNAVAILABLE`, `TRANSFORMATION_UNAVAILABLE`, `LOCATION_INFEASIBLE`, `TIME_WINDOW_CONFLICT`, `REGULATORY_BLOCKED`, `SAFETY_BLOCKED`, `EXPIRED_OR_INACTIVE_DEMAND`, `UNIT_INCOMPATIBLE`, `AVAILABILITY_UNKNOWN`, `OTHER_CONSTRAINT`). Direct quantity shortfalls are quantified exactly (`quantified_requirement`). Blockers describe what prevents a currently-infeasible opportunity; they do not assert that resolving one blocker guarantees feasibility.
- **Consistency.** Both directions share one evaluation path, so the same source–demand pair yields the same candidate id and feasibility status in either direction.

## 4. Response shape (data)

- `direction`, `subject_id`, `evaluated_at`
- `available_quantity` (resource-first)
- `candidates[]`: id, route_kind (`DIRECT`|`TRANSFORMATION`), source/target ids, legs, status, rejections, source/target versions, per-candidate `available_quantity`, `economics`, `mandatory_unknowns`, `blockers`, `rank`, `provenance`
- `blockers[]`: aggregated unique blockers
- `ranking`: basis, ordered [{candidate_id, rank, per_output_unit, total}], excluded_candidate_ids, disclaimer note
- `completeness`: truncated, evaluated_routes, returned_results, limits
- `provenance`: source, assessment_contract_version `assessment-0.1`, direction, unit_registry_version, scanned counts, reserved quantity / per-source availability, subject versions, limits, evaluated_routes

## 5. Reproducibility and limitations

- `provenance` additionally reports `records_available_for_consideration` (all ACTIVE counterpart records in the tenant) and `records_scanned` (records actually considered after the `max_demands`/`max_sources` scan limits). When the two differ, `completeness.truncated` is `true` even if the route budget was not exceeded — scan-limit truncation is never silent.
- `provenance.economics_limitations` lists the engine's disclosed economics scope limits (single transport leg; ranking over comparable feasible candidates only, not network-wide optimization).
- Mandatory unknowns (e.g. missing required quality evidence) are computed for **all** route kinds, including `TRANSFORMATION` routes; affected candidates remain listed but are excluded from ranking.

A result is reproducible for the same inputs, versions, registry, limits and evaluator contract version **at the recorded input versions**; it is not a historical replay guarantee because input snapshots are referenced, not retained (per MD007 directive §12). Concurrent changes to resources, demands, capabilities, transformations or reservations can invalidate an assessment after `evaluated_at`.

## 6. Security and failure behavior

Bearer key + active actor + `assessments:compute` scope (or `admin:*`); every query is tenant-filtered; 404 for cross-tenant object ids (no existence leak); 401/403/422 for missing auth, missing scope, malformed input; bounded limits prevent unbounded computation; invalid decimals, currencies, units and economics are rejected; no external AI provider is called; no state mutation occurs; rejection messages contain no confidential cross-tenant data. This is not an independent production security assessment.

## 7. Example

See `benchmarks/mvp7_assessment_benchmark.py` for a runnable seeded demonstration, and `tests/test_assessment_api.py` for contract-level examples including resource-first, demand-first, blockers, truncation, tenant isolation and read-only assertions.
