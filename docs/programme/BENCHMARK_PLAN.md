# Computational efficiency and proposed benchmarks

No performance claims have been measured in this directive. The existing route compute API scans all capabilities and transformations in the tenant before matching one input state and checking eligible capabilities. Its strongest near-term improvement hypothesis is keyed selection using already-known state/material, active/time and scoped references. Measure before changing storage or infrastructure. Keep pagination and simple indexed SQL first. Add asynchronous workers or graph/index projections only when observed query, latency or retry needs justify them.

## Search and cost strategy

Filter by tenant/share grant, grade and property index, known units, source availability, geographic basin, interval, capacity, jurisdiction and rule applicability before fetching full knowledge, AI calls or optimization. Bind registry and policy revision, evidence freshness, route time and scope to every comparison. Segment a working set by material/use and intended destination so adding a definition need not fan out across all requests. Apply bounded graph depth, top-k, candidate budget, cycle detection and admissible pruning. For branching factor b and depth d, traversed candidate prefixes can grow with the sum of b^k over k≤d. Wider capacity coupling and scheduling may create combinatorial allocation. Distinguish intentionally pruned results, timeout and unassessed from proven no route. Confirm that pruning retains all eligible routes for reference-small cases and preserves traceable limits in user output.

Cache authorized immutable references and bounded results only for tenant, versions, availability/permit time and scope. Lazy-fetch needed rule scopes; version through reference updates, event invalidation and expiry. Support incremental route and result recomputation on affected components. Batch repetitive operations, asynchronous expensive jobs with cancellation and time budgets, single-flight exact advisory keys, and deterministic prefiltering before optional Jev. Recheck mutable facts and current authorization outside caches on commands.

## Benchmark matrix

| Dimension | Proposed scenario |
|---|---|
| Material registry | 1, 10, 100 and 1,000 definitions. Hold relevant slice constant, then grow live candidate classes and conflict rate. |
| Resources and demands | 100/50, 1k/500, 10k/5k, 100k/50k. Include skewed geography, rare grade, many stale or reserved states and repeated cases. |
| Capabilities and transformations | 10/10, 100/50, 1k/500, 10k/5k. Deep chain, cycles, expired versions, incompatible yields and shared capacity. |
| Density and jurisdictions | Candidate average branching 2, 5, 15 at depth 0/1/2/4. Vary 1/2/5 jurisdiction profiles, applicability and rule count, missing evidence and effective-date changes. |
| Concurrent workflows | 1/10/50/100 workers. Separate read-heavy, mixed booking and contention on scarce lots. Support contention/replay and fault cases. |
| Cache and AI | Cold, warm, stale and permission-revoked cache. Advisory disabled, normal, invalid/schema fail, deduplicated and timeout. Monitor data exposure. |

Measure p50/p95/p99 separately for candidate retrieval, full rule evaluation, optimization, hot/cold DB queries and AI, plus throughput, RSS, DB CPU/IO/query counts and plans, rejection or unknown reasons, cache hit and invalidation, deadlocks/retries and monetary infrastructure cost per completed verified workflow. Track candidate growth and completeness versus a small authoritative oracle, exact deterministic equivalence, missed mandatory controls and assertions on authorization, conservation and isolation. Report CPU/RAM, PostgreSQL version, indexes, code SHA, domain and rule version, generated data seed and warm-up, run count, tail quantiles and measurement error. Use same environment before/after. Set latency/throughput budgets from buyer/operator needs and workload cost after first baseline. No requirement to introduce a global graph or microservices.
