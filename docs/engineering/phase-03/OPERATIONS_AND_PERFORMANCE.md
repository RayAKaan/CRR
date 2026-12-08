# Reproducible environments, operations and performance

OPS-01 v0.1.0 **PROPOSED**. P2-D16, GAP-07/12/13, BL-02/09/10/13. [Environment, benchmark and release evidence](../phase-02/OPERATIONAL_READINESS.md) and [NFR register](../phase-02/performance_requirements.csv). Technical, security and operations owners review gate criteria separately from production deployment approval.

Prefer the current Python modular monolith, PostgreSQL, private storage where approved, versioned SQL migrations, and one optional worker on the outbox. Browser and worker share reviewed identity and policy boundaries. Pin interpreter, platform, versions, hashes, runtime DB version, driver, image digest and test seeds in approved P04 foundation work. Capture install and migration evidence for clean Linux runner. Preserve SQLite for local parity cases only. Keep production tenant data, credentials, storage and test fixtures out of dev/staging. Staging uses synthetic data and distinct keys/network. Prefer reviewed managed PostgreSQL when justified. Default worker has no external effects. Shadow mode can compare outcomes under explicit data permission; no protected actions are authorized from it.

Capture correlation, sanitized actor/tenant route scope, relevant revisions, command and rule outcome, end-to-end, query and lock latency, deadlock and retry counts, queue lag, dropped/incomplete candidate count, denied access and failed backup/restore. Redact protected content and cap cardinality. Alert separately on tenant/policy failure, unexpected command writes, queue lag and lock pressure. Keep attributable minimal audit separate from diagnostics. Assign backup and restoration owners, encrypt snapshots, confirm restore on isolated tenant store and verify canonical heads, quantities, receipts/outbox, event origin, policy and evidence references. Measure actual recovery time and data loss against approved targets. For failed rollout stop new admission / isolate affected worker; restore or forward-repair under reviewed identity preserving canonical and regulatory history. Never silently drop or reissue commitments.

The inherited 16 NFR rows are unmeasured targets. Prescribed workload varies eligible states/demands (100, 10k, 100k), capability and material count, density, transform depth (0/1/2/4), 1/10/50/100 actors and per-owner conflict. Use a deterministic seeded synthetic workload with a Python/PG pinned profile, UTC clock, separate cold/warm runs, stratified Arabic/English where appropriate, and report P50/P95/P99, throughput, failed/missing eligibility, coverage/partial results, exact invariant failures, snapshots/query cost and peak memory. Stop/review any invariant or privacy regression irrespective of latency. Baseline direct route and manual intake first. Constrain search budgets and independently revalidate every chosen route write. Before new databases/services/solvers, measure scale thresholds and explain why relational indexes and bounded traversal fail. No measured infrastructure SLO or capacity claim.

```mermaid
flowchart TD
  B["Role-aware browser"] --> A["Modular application"]
  A --> D["Relational canonical state and receipts"]
  D --> W["Scoped outbox worker if approved"]
  A --> S["Private evidence store if approved"]
  D --> R["Isolated restore verification"]
```
