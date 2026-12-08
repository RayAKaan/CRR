# Architecture reconciliation and implementation sequence

**CP11 · 2026-12-08.** [Decision register](phase_02_decisions.csv), [technical gaps](technical_gap_register.csv), [debt](technical_debt_register.csv), [implementation backlog](engineering_implementation_backlog.csv) and [risk register](programme_risks.csv). Programme Phase 3 must be authorized separately. The decisions below guide future specifications without amending applicable protocol or imposing new license or vendor obligations.

## Preserve and evolve

Preserve the modular monolith, scoped FastAPI routes, exact quantities, immutable state successors and accepted snapshots, reservation and lifecycle guards, idempotency/outbox foundation, append-only execution and manual/structured workflows. Keep normative precedence prominent. Authoritative state is protected by current deterministic facts at the command boundary. Derived views and Jev articulate options, scope or reasons. Phase 2 observed existing useful compute, while review exposed numeric precision and evidence/permission dependencies. No production architecture or licences were replaced.

Use one scoped catalogue and a bounded computation path for different industries. Avoid appointing one sector as a product boundary. At first, build only the managed value flow for a legally and commercially qualified situation, with a contrasting synthetic test lane. Market and risk evidence determine actual material/grade/jurisdiction sequencing. A competing platform or broker may already solve a simpler workflow. Validate real delivered cost, repeatability and review effort before scaling tooling.

```mermaid
flowchart TD
    Task["Managed workflow and scoped partner access"] --> Context["Current authoritative facts and reviewed knowledge"]
    Context --> Compute["Bounded candidates and deterministic assessment"]
    Compute --> Gate["Transactional approval and revalidation"]
    Gate --> Report["Attributed plans, physical reports and corrections"]
    Report --> Trust["Independent claims and reconciliation"]
    Trust --> Insight["Scoped derived outcomes and learning"]
```

The diagram describes a targeted pilot architecture. Current implementation covers scope, some facts, bounded compute, guarded commercial writes and attributed planned/reported records. Action-specific current qualification, approval proof, independent claims, reconciliation, users' workflows and permitted cross-tenant projections remain explicitly proposed or blocked. A future client interface must show scope and authority without requiring customers to navigate underlying canonical objects.

## Critical path

```mermaid
flowchart TD
    Spec["Ratify decision, claim/event and sharing contracts"] --> Exact["Protect exact quantities and PostgreSQL concurrency"]
    Spec --> Knowledge["Pin reviewed applicable knowledge and rules"]
    Exact --> Scope["Authorize versioned action under current conditions"]
    Knowledge --> Scope
    Scope --> Trust["Verify evidence and reconcile attributable flow"]
    History["Customer evidence, counsel and insurance"] --> Gate["Independent controlled pilot Gate C review"]
    Trust --> Gate
    Gate --> Paid["Eligible paid verified outcomes and repeatability"]
```

Satisfy the deterministic data and permission gates before activating routes. Trial expectations for legally relevant proof, downstream actual costs, uncertainty and rejected slices are owners’ decisions, not validation through this repository. Law and market gates run independently of technical design once authorized. If counsel, buyer mandate or reliable delivered economics are unavailable, narrow or substitute an eligible opportunity under the same core. Keep Jev, multi-hop graph optimization, enterprise integrations and deployment scaling outside the critical path until justified by measured demand and approved tests.

## Complementary engineering diagrams

```mermaid
flowchart TD
    Route["Version-pinned route preview"] --> Review["Applicable named reviewers"]
    Review --> Record["Scoped approval and effective window"]
    Record --> Check["Command checks permission, versions and revocation"]
    Check -->|Current eligible proof| Internal["Commit approved internal command"]
    Check -->|Expired, unknown or contested| Hold["Hold affected action; preserve history"]
```

```mermaid
flowchart TD
    State["Current source or capacity aggregate"] --> Lock["Ordered lock and refresh quantity"]
    Lock --> A["Commit first eligible exact hold"]
    A --> B["Next request rechecks remainder"]
    B -->|Fits current exact balance| Accept["Record scoped hold once"]
    B -->|Exceeds current scope| Deny["Conflict; no new allocation"]
```

```mermaid
flowchart TD
    Claim["Scoped assertion and prior revision"] --> Exhibit["Admissible exhibit and contradictory sources"]
    Exhibit --> Reviewer["Qualified independent review"]
    Reviewer --> Slices["Verified subset and unresolved remainder"]
    Slices --> Balance["Reconcile actual physical quantities"]
    Balance --> Update["Governed correction and re-evaluation"]
```

```mermaid
flowchart TD
    Search["Entitled and indexed candidates"] --> Hard["Applicable checks and use-specific constraints"]
    Hard -->|Complete and feasible| Rank["Bounded deterministic objective"]
    Hard -->|Missing or infeasible| Reason["Hold or exclude with scoped explanation"]
    Rank --> Recheck["Current action approval and revalidation"]
```

## Review owners and compatibility

Prioritize TD-01–TD-03 where reproducibility or duplicated boundary behavior masks defects. A restructuring or schema change needs evidence and a versioned acceptance plan. Evaluate data and Alembic upgrade both directions with representative preserved history. Keep application fixtures aligned with actual production dependency selections and no weaker trust/quantity/budget conditions. Use the implementation backlog for sequencing and the explicit acceptance gaps for review. Phase 3 should reconcile conflicts, architecture records and versioned data/approval contracts only under subsequent founder authorization.
