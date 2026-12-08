# Current-to-target architecture and command boundaries

The current audited system is a Python modular monolith with relational storage and an outbox. See [existing system design](../../SYSTEM_DESIGN.md) and [actual implementation and route limits](../phase-02/REPOSITORY_AND_SPECIFICATION_BASELINE.md). The diagrams here describe distinct logical paths within that monolith. Introduce no separate industrial application, rules service, graph store or solver service by default.

## Current and proposed module boundaries

```mermaid
flowchart TD
  subgraph Current["Current architectural baseline"]
    C["Tenant-scoped API"] --> M["Domain commands and route calculation"]
    M --> DB["Resource, commercial and execution records"]
    DB --> O["Transactional outbox"]
  end
  subgraph Proposed["Additive contracts for review"]
    UI["Managed role-based UI"] --> P["Purpose scoped command boundary"]
    P --> R["Reviewed versioned facts and pure evaluator"]
    P --> S["Authority fences and immutable receipts"]
    R --> G["Bounded candidate and economic projection"]
  end
```

## Resource-state lineage, reservation and transform basis

```mermaid
flowchart TD
  I["Resource identity"] --> V["Current immutable state revision"]
  V --> H["Exact source holds"]
  V --> N["Attributed successor"]
  H --> T["Transformation input if approved"]
  T --> X["Expected output streams"]
  X --> D["Expected covered demand"]
  T --> F["Reported actual output"]
  F --> Y["Independently determined usable amount"]
```

## Approval, revalidation and transaction ordering

```mermaid
flowchart TD
  A["Assessment of pinned facts"] --> Q["Scoped approval request"]
  Q --> G["Issued mandate or denial"]
  G --> L["Lock scope and current versions"]
  R["Revocation writer shares fence"] --> L
  L --> E["Reevaluate required current predicates"]
  E --> W["Apply allowed exact transition"]
  E --> D["Hold with safe reason"]
  W --> O["Atomic state, receipt and outbox"]
```

## Order shared by competing reservation writers

```mermaid
flowchart TD
  S["Writer resolves permitted scope"] --> K["Acquire idempotency and authority fences"]
  K --> A["Lock commercial then resource aggregates"]
  A --> C["Lock capacity and then execution if applicable"]
  C --> B["Reload exact available balance"]
  B --> T["Commit one eligible hold or classify conflict"]
  T --> X["Waiter reloads after obtaining the same fence"]
```

## Protected collaboration, evidence and reconciliation

```mermaid
flowchart TD
  O["Canonical owner"] --> G["Named recipient and allowed purpose"]
  G --> P["Current protected projection"]
  O --> Q["Private exhibit quarantine"]
  Q --> A["Admissibility by version and scope"]
  A --> V["Independent claim determination"]
  V --> R["Exact scoped reconciliation"]
  C["Conflicting or corrected evidence"] --> V
```

## Command, event and recovery path

```mermaid
flowchart TD
  U["Actor submits scoped request"] --> C["Validate and bind idempotency"]
  C --> D["Transactional state and receipt"]
  D --> E["Committed scoped outbox"]
  E --> W["Retry opted-in delivery"]
  W --> H["Recheck recipient and deduplicate"]
  C --> R["Read current entitlement for receipt replay"]
```

For knowledge applicability, mandatory evaluation and direct/transform routing, see [knowledge and Jev](KNOWLEDGE_AND_JEV.md) and [computation](COMPUTATIONAL_CONTRACT.md). [Commercial lifecycle](LIFECYCLE_AND_INTERFACE.md), [approved setup hypotheses](OPERATIONS_AND_PERFORMANCE.md), [critical path](ACCEPTANCE_AND_WORK_PACKAGES.md) and [published product wireflows](../../product/phase-01/13_WIREFLOWS.md) supply detailed contextual sequences. Existing [CP2 diagrams](../phase-02/ARCHITECTURE_RECONCILIATION.md) are audit background. Authority checks apply even when candidate search is partial, no advisory is available or modeled economics are favorable.
