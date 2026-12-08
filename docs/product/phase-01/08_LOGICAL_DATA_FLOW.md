# Logical data flows and field contracts

The [field dictionary](field_dictionary.csv) and [data-flow register](data_flow_register.csv) describe proposed logical contracts for all 30 workflows. These names identify data in the product, not approved database columns or new public API payloads. Keep the existing normative [API contract](../../CRR_API_CONTRACT.md) and [data flow](../../CRR_DATA_FLOW_ARCHITECTURE.md) authoritative. For singular evidence uses, restrict the proposed one-or-many logical input to the cardinality defined by the target command. Derive tenant from authenticated context. Resolve scope rather than accepting an impersonating actor value.

**Shared flow for protected workflows.** Authenticate before resolving protected references. WF-01 is the anonymous public read exception in DF-01. Its access link leads to authenticated WF-02 before any onboarding or protected read. Scope actor, tenant, object, action, field and purpose. Parse identifies required, optional and conditional fields by workflow. Validate schema, units and source; normalize into canonical draft, mutation request or derived view. Review contextual knowledge/evidence versions and optional Jev outputs. Reject unsupported output or fall back to human review. Evaluate mandatory rules before candidate generation/pruning and mandatory leg checks before optimization. Write user explanation scoped to entitlement and protected data. Use applicable named approvals. Before committing, lock/read latest aggregate and required dependencies, check expected versions, exact idempotency key and authorization proof; commit canonical change, audit and outbox together. Return receipt. If no command is valid, keep reason and no prohibited writes.

**Non-transactional work.** Out-of-process processing for quarantine scan, bounded candidate computation, report export, optional inference and network analytics. Persist scoped job key, input/evaluator versions, TTL, outcome and progress. Temporary candidate scores or draft suggestions are derived; stored explanation snapshots are historical evidence of a decision rather than evidence of current conditions. Chronology records occurred_at and server recorded_at separately. Server-side audit records attributable commands and exact basis. No cache supplies authority when a rule, data version, permission or effective period changes.

**Outbox and recovery.** Consumers receive only permitted payload or event references, check active scope on dispatch, and persist a durable receipt keyed by event ID plus consumer. Use bounded retries and dead-letter review. The user may see completed authoritative action alongside notification pending; a failed message cannot repeat reservation or payment. On interrupted commands use the same key and digest, reconcile the returned receipt and preserve prior ledger. On competing allocations use row/aggregate locks and version checks in PostgreSQL. Evidence redirects to a retained immutable predecessor if corrected. Edits that affect an approved outcome require fresh validation, named approval where mandatory and independent correction. Privacy retention and deletion holds are reviewed separately for each class.

```mermaid
flowchart TD
  Actor["Scoped actor or integration"] --> Edge["Identity, permission and schema"]
  Edge --> Validate["Normalize and evaluate pinned facts"]
  Validate --> Choice["Scoped proposal or explicit approval"]
  Choice --> Tx["Recheck and commit allowed mutation"]
  Tx --> Event["Audit and outbox"]
  Event --> Deliver["Scoped worker and deduplication"]
  Deliver --> Views["Notify, re-evaluate, reconcile"]
```

## Verification and production compatibility

Ground Phase 2 review in scenarios for same-key/different-byte replay, grant revoked during long job, two requests against one capacity, partial lost response, tenant switch, secret-free event failure, expired evidence during dispatch review and corrections to once-verified quantity. Future state-machine and storage migrations require approved additions with replay and rollback plans. Any field carried through query, snapshot, export or provider must have explicit disclosure and retention bounds.
