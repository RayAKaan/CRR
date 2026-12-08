# Database, API contracts, replay and lineage

**CP7 · 2026-12-08.** Application audit baseline `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3`. The main delta at `9c4ebb1187ebbc6be5efc72a95aaa565026f06e4` is the isolated exact conversion and its test, with unchanged routes, DB configuration and migration inputs. [#44 CI](https://github.com/RayAKaan/CRR/actions/runs/48067001557) passed migration upgrade/downgrade/rebuild and model alignment on PostgreSQL 16 and the scoped parallel-successor test (one passed, one warning).

## Database schema and concurrency

The [DDL register](database_constraints.csv) lists the 74 observed migration actions across 14 revisions, including explicit foreign keys, versions, uniqueness, check declarations, indexes and engine-aware migration work. The [model register](domain_invariants.csv) provides 22 record/table definitions and field constraints. Reference design uses SQLAlchemy sessions with pool pre-ping, default SQLite with explicitly enabled foreign keys, environment-selected PostgreSQL and no application-configured custom isolation level in the engine factory. Do not infer deployed isolation from the test fixture. PostgreSQL uses exact NUMERIC for quantities; SQLite uses decimal text with backend-specific constraint/cast treatment. Do not infer PostgreSQL locking from SQLite. The actual backend evidence is limited to the named CI commands and one concurrency case. Docker daemon was unavailable locally. No live deployment, production schemas, upgrade data sample or performance plan were inspected.

Physical additions, migrations and reads preserve declared tenant IDs and table relationships. Reservation capacity and transaction completeness require cross-row checks in commands. Add database support only after confirming the allowed command semantics and migration data. Good candidates for narrow validation include current duplicate/identity cardinality, constraints binding immutable revisions, active rows under exact applicable units, and one-time transaction linkage. Aggregate sums cannot be solved by a single row `CHECK`. Engine deployment, schema evolution and proposed concurrency changes need affected-row and locking analysis first.

| Operation pair | Observed guard | Actual test evidence and gap |
| --- | --- | --- |
| Successor vs successor | Resource row lock, expected version, unique same-resource revision | PostgreSQL one winner conformance case passed. Does not exercise holds or scheduling. |
| Hold vs hold, hold vs successor | Shared resource lock, current state, unexpired aggregate accounting | SQLite/API cases cover serial bounds and stale versions. Current exact arithmetic defect CI-02 needs isolated fix. Expanded PostgreSQL race unverified. |
| Agreement change vs transaction | Lifecycle expected version, reads active transaction link; transaction command locks agreement and required allocation records | Existing active transaction and status tests. Verify same lock fence and ordering for simultaneous closure/creation before activation. |
| Duplicate transaction creation and cancel/release | Transaction and reservation linkage scope; row locks and versioned effects; duplicate/replay checks | Current serial idempotency/status tests. PostgreSQL concurrent duplicate, deadlock retry and cancellation/release races need proof. |
| Competing execute/report/close | Execution row lock, version, operation uniqueness and state checks | Serial append-only and closure tests. Concurrent report/close and correction require PostgreSQL isolation evidence. |
| Evidence, permissions and route decision | Prior command transaction controls do not implement these proposed aggregates | No runtime or database proof for proposed independent claim and grant/rule invalidation. Define dependency fences before designing DDL. |

Identify consistent aggregate locking order across funded changes; row lock does not prevent a write skew over a different retained scope. Avoid long locks while waiting on external facts. Bound deadlock/serialization retry with fresh facts and identical idempotency context. Recheck authorization and exact reservation ledger inside the allowed command. Conflicting legal rules, changed approvals or non-transactional external scope fail closed when current truth cannot be established.

```mermaid
flowchart TD
    Command["Scoped command and expected version"] --> Lock["Lock owning aggregate and required rows"]
    Lock --> Recheck["Validate current authority and exact invariants"]
    Recheck -->|Pass| Write["Commit state, receipt and outbox together"]
    Recheck -->|Conflict| Return["Rollback and return scoped result"]
    Write --> Effect["Scoped consumer delivery after commit"]
```

## Endpoint contracts and data lineage

The [API review](api_contract_review.csv) augments the base inventory with 64 request schemas, literal declared scopes, ETag/idempotency headers, return helpers, query shape, direct handler error branches and observed transaction/audit helpers. Helpers add errors and checks beyond static outer-function signatures. Treat the register as source orientation, not an enumerated OpenAPI response guarantee. `/health` is infrastructure health. List/detail views and related resources use envelopes/route-specific serializers. Existing endpoint paths are unchanged. The [implementation mapping](requirement_implementation_mapping.csv) associates 30 logical workflows with source and scope. The [lineage register](data_lineage.csv) overlays all 117 product fields and 30 flows with source candidates, actual workflow context, proposed validation, authority, retained source and readership. Rows distinguish reviewed partial binding and an exact name coincidence. Required updates are compatibility proposals, not implicit API changes or new canonical columns.

CP7 recommends no unversioned route proof, no unrestricted product-level visibility changes, preserving route estimates and signed decisions separately, and error contracts compatible with callers once discrepancies are ratified. Preserve raw evidence where legally approved, distinguish passive display/measurement from updates and require contextual translation for exact consequential fields. Field sensitivity and retention rules remain reviewed product requirements until implemented and measured.

## Replay and events

`IdempotencyRecord` stores tenant/key uniqueness, digest, object type/ID and created timestamp. Most mutations run under an authenticated route scope and compare payload/type before reuse. Stored object reference replay can retrieve current state and is not an immutable full-response snapshot. Routes vary on precondition/order, failure handling and actor association. Some scope restrictions are evaluated after replay paths, so prove entitlement preservation per command before granting cross-organization or field-level access. Tenant-local uniqueness does not imply per-actor ownership. Existing tests cover exact retry and incompatible payload cases. Key retention/expiration, rights after grant revocation, changed domain revision, failures before/after commit and bounded duplicate race handling need explicit contract and regression evidence. Replays must return a permitted historical receipt or a scoped conflict, never create authority or another allocation.

Outbox records event type/schema and aggregate version, correlation/causation and tenant/actor; command-specific producers often persist the event atomically with canonical mutation. The source has no production delivery worker. Future publication should use at-least-once transport semantics with durable consumer deduplication by event/consumer and transactional application of local effects. Keep operational domain history, security audit and redacted integration messages with different readership and retention. Handle stale vs repeated events by authoritative aggregate versions and rechecks. Escalate bounded failure or dead-letter cases without repeating original writes. Scope permissions at delivery. Invalidate pending route authority and projections on relevant version/expiry/revocation changes; an invalidation event does not replace checking current facts at authorization.

```mermaid
flowchart TD
    Commit["Canonical commit and durable outbox"] --> Publish["Approved scoped delivery worker"]
    Publish --> Verify["Current recipient scope and event version"]
    Verify -->|Eligible| Consumer["Idempotent consumer receipt"]
    Verify -->|Ineligible| Suppress["Record safe hold or suppression"]
    Consumer --> Project["Derived view, invalidation or notification"]
```

## Checkpoint record

Validated static keys and references against main source/migrations and mapped all Phase 1 workflow/field IDs. Actual CI and Windows limitation are in the [canonical review](CANONICAL_INTEGRITY.md). Open: PostgreSQL contention evidence beyond the existing successor case, actor-bound and immutable receipt semantics, read-only lock scope review in `get_agreement`, order of protected replay and source invalidation. No changes to schema, API, production workers or command semantics under CP7. Next CP8 audits the intelligence provider boundary, industrial knowledge, deterministic capability coverage and computational limits. A qualified live database or rollout topology remains independently gated.
