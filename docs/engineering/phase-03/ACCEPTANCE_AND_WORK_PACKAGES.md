# Acceptance evidence and implementation order

**Design review package.** Reuse [Phase 2 named tests](../phase-02/test_coverage.csv), [baseline checks](BASELINE.md), [12 scenarios](../phase-02/multi_industry_scenario_review.csv), [route authority acceptance](route_authority_acceptance.csv) and [PostgreSQL cases](postgres_acceptance.csv). The [acceptance overlay](scenario_acceptance.csv) links each scenario to design gates and tests. All proposed production and PostgreSQL matrix cases stay unverified while new executable work has not run.

## Test programme

1. Run focused schema and stable ID checks on every draft. Validate exact fields, ISO timestamps, registered codes and unknown values. Confirm both valid/invalid envelope shapes and safe rollbacks. Validate Markdown references and Mermaid.
2. Use intent-labelled synthetic property fixtures to verify conversion equality/transitivity where exact, commutative active sums, conserved normalized inputs/outputs and forbidden negative/dimension/overflow, immutability of historical predictions and observations, exact partial and replay accounting. CI-01 and CI-02 regressions remain authoritative.
3. Test actual backend transactions with distinct sessions and a deterministic concurrency barrier, asserting persisted rows, parent generation, exact hold sum, receipt/outbox count and no unauthorized payloads. Capture actual backend version/isolation and effective lock order. Teardown isolated stores. In the local session PostgreSQL was unavailable. Routine CI continues the previously verified successor test. No expanded concurrence claimed.
4. Test owner/participant/operator/verifier boundaries, exact grant scope, current membership, expiry/revoke in both logical orders, stale sources, holds, policy UNKNOWN/FAIL and inability of budget/advisory output to uplift. Assert authorized projections and negative no-write cases. No live target or private evidence.
5. For each scenario A-L verify policy, quantity and exact outcome including route readiness, disputes, report vs independent verification, and authorized recovery. Use case fixtures drawn from allowed data. Measure user/procurement workflow value only with approved real participants, and counsel/insurer gates separately.
6. Exercise qualification, independent evidence and physical grouping on representative target backend while live actions and providers remain disabled. Later benchmark proposals remain unmeasured. Proof moves directly from proposed to tested only with execution receipts and fixture scope.

Executed in Phase 3: 13 isolated quantity cases. Structural/schema results are recorded in the checkpoint ledger and PR CI. No expanded PostgreSQL, sector pilot, counsel consultation or provider evaluation ran. The first P04 implementation task, once authorized, is a reproducible CI/migration/concurrency fixture for the exact audit baseline, without changes to governed route/quantity/permission semantics. Verify isolated PostgreSQL with versioned settings and a rollback/restore dry run, stable locks and invariant checks before dependent writes.

## Work packages and critical path

Maintain the existing [BL sequence](../phase-02/engineering_implementation_backlog.csv). The [package overlay](work_packages.csv) maps every BL to contract, acceptance and owner gate. Early work on synthetic environments and fixture confirmation does not permit physical release. Critical path: ratify route and quantity basis with review -> exact persistence and current authority -> scoped parties and reviewed industrial knowledge -> evidence/verification -> transactional managed slice -> scoped pilot readiness. Legal, insurer and real buying/quality evidence must exist independently of engineering checks. Phase 3 is specification only.

Minimum slice once authorized: qualify organization, ingest a resource/demand, scope exact catalogue and rule revisions, discover direct eligible routes, compute nonbinding delivered economics, present scoped opportunities, review a named approval at command time, hold exact stock, record commercial transaction and plan independently, record attributed outcomes, then independently determine and reconcile an exact slice. Managed operator first, reviewed lane, conventional relational/Python architecture, additional industries by catalogue and policy. Keep versioned nonactivated representations for unfamiliar materials. Defer broad self-service, multi-hop execution, event-mediated industrial dispatch, settlement, autonomous Jev, new graph/solver infrastructure and enterprise integrations until adequate evidence and separate authorization.

```mermaid
flowchart TD
  A["Ratify semantic contracts"] --> F["Prove isolated foundation"]
  F --> H["Exact stock and scoped authority"]
  H --> M["Managed synthetic route slice"]
  M --> V["Independent evidence and reconciliation"]
  V --> G["Separate reviewed pilot gate"]
```
