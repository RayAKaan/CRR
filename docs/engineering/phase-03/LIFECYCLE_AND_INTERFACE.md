# Commercial lifecycle, execution and additive API/persistence

LIF-01 and API-01 v0.1.0 **PROPOSED**, P2-D01–D10, GAP-01/04/05/06/07/11/14, BL-01/02/03/05/06/08/13. Review by technical, product, security and database owners with qualified policy/evidence reviewers on applicable scopes. Existing [API](../../CRR_API_CONTRACT.md), [lifecycle evidence](../phase-02/COMMERCIAL_EXECUTION_AND_ECONOMICS.md) and [data analysis](../phase-02/DATABASE_API_AND_LINEAGE.md) remain authoritative.

## State machine integration

| Aggregate | Existing lifecycle boundary to preserve | Proposed additions, subject to review |
|---|---|---|
| Opportunity | DRAFT/OPEN/EXPIRED/CANCELLED/CLOSED, version and candidate/source/demand links | Add optional linked assessment revision and exact source and output bases in new profile. Existing OPEN remains commercial. Current applicability gates before new profile opens. |
| Offer | DRAFT/OPEN/ACCEPTED/REJECTED/EXPIRED/WITHDRAWN, parties, validity and source version | Snapshot exact line quantities, unit/price basis, intended use, conditions, expiry, scope and typed document refs on acceptance under actor/role and terms revision. Change proposed binding terms by new offer/acceptance. |
| Agreement | ACTIVE/CANCELLED/EXPIRED/TERMINATED, acceptance event and immutable terms | Retain terms and associated eligible quantity lines. Legal authorization, capacity and physical release require respective explicit checks. Commercial amendments use successor/supersession, never mutate accepted terms. |
| Reservation / transaction | ACTIVE/RELEASED/EXPIRED hold; AGREED/SCHEDULED/DISPUTED/CANCELLED transaction; exact coverage at transaction creation | Partial consumption and releases as attributed exact lines, serial with successor/cancel; carry outstanding holds only using approved lineage. Do not infer a physical action from an agreed or scheduled transaction. |
| Execution | PLANNED/IN_PROGRESS/EXCEPTION/CLOSED/CANCELLED; independently scoped planned and reported operations | Link event/revision, referenced plan or explicit unplanned case, reported occurrence and server capture times, exact quantities, role and actor, custody/quality context and evidence pending status. Keep partial delivery, process discrepancy, rejected acceptance, missing evidence and cancellation as typed outcomes. |
| Corrections and closure | Existing append-only actions and operative terminal semantics | Append original and correction linkage plus scoped independent determination and reconciled balance. May resolve some slices while related disputes remain open. Physical and contractual closure separate. Never settle or send dispatch. |

Only permitted transitions in existing domain maps apply. New outcome dimensions do not introduce v1 states or legal claims. A planned operation revision can be superseded before performance under applicable authority. A report about previously observed activity is an attributed claim even if current authority for initiation is blocked. When a current mandate or authoritative predecessor cannot be verified, hold or record a limited exception under the separate reporting mandate. Never suppress real discrepancies to make a transaction appear successful. Historical receipts and exact terms remain available to entitled parties.

```mermaid
flowchart TD
  O["Versioned opportunity and offer"] --> A["Accepted commercial terms"]
  A --> H["Exact holds and transaction"]
  H --> P["Scoped execution plan"]
  P --> R["Attributed partial reports"]
  R --> C["Claim determination and reconciliation"]
```

## Interface profile

The [proposed command profile](command_contracts.json) uses explicit command versions, scoped opaque refs, exact decimal strings, version conditions, UTC timestamps and TX-01 receipts. Expose existing v1 entry points unchanged. Add new versioned explicit handlers only after review and compatibility migration. Derive tenant/actor from authenticated context. Treat client references as lookup keys, never proof. Keep schemas closed at the new boundary, with versioned policy for added optional labels. A side-effecting request requires Idempotency-Key bound to principal and command and expected versions for existing aggregates; validator rejects extra authority or unrelated objects. Command response is a permission-filtered attributed receipt with entity reference/version, outcome, safe reasons and causation. Reads are individually scoped and derived when indicated; explicit safe filters, stable pagination after permission filtering and audience-bound cursor. Do not echo unauthorized version or identity in errors.

| HTTP family | Proposed contract |
|---|---|
| 400 / 422 | Malformed input or exact schema/basis error with supplied safe field path. No mutation. |
| 401 / 403 / 404 | Authentication failure, denied action within visible scope, or generic absent/hidden. Do not distinguish undisclosed object versions. |
| 409 | Expected version, duplicate key digest, competing allocation, status or consent mismatch. No partial success. |
| 422 or held assessment projection | Reviewed mandatory failure/unknown. Assessment queries can return a held reason while protected mutations remain denied. |
| 503 | Transient budget/storage/dependency unavailable with safe metadata. Uncertain response uses receipt query with original actor/key. |

## PostgreSQL target and migration

New relations below are design-only. Tenant is part of each primary/reference key. Use existing organizations/principals and aggregate fences. Add immutable revisions, positive sequence constraints, explicit foreign keys to source versions, exact decimal storage and current pointers projected under locks. Scope read indexes by tenant plus full key and time/namespace; avoid non-authorized cardinality exposure. Dynamic expiry, stock/coverage sums, scope/interval overlaps, actor mandates and rule flags need shared transactional checks. Commit state, receipt, and outbox in one transaction. Record evidence bytes in purpose-controlled private storage with immutable DB metadata; references alone do not grant access.

| New relation/profile | Key and retained relationships |
|---|---|
| assessment_revision / finding | (tenant, assessment, revision) and scoped leg/rule/activity unique finding; input revisions, digest and validity. |
| approval_revision / collaboration_grant | (tenant, grant, revision); issuing role/delegation, recipient, action, exact scope/expiry; current fence and attributed revoke. |
| allocation_basis_line | (tenant, subject, revision, line); source-state or demand/stream revision, exact unit/dimension/basis; complete coverage and no overbooking under owner fence. |
| exhibit / claim / determination / reconciled_balance | Type-specific scoped identity/version, protected references, predecessor chains and dependent digest/status; retain unresolved quantities and per-slice authority. |
| command_receipt / outbox_event | Actor-bound uniqueness, semantic digests, immutable permitted result ref, audit attribution, event order and recipient-filtered projections. |

Add nullable associations or new relations first. Inventory tenant/version/unit ambiguity, duplicate idempotency, existing dispositions and schema ranges on representative synthetic and permitted redacted data. Populate only unambiguous historical provenance under idempotent bounded backfill. Label other records legacy. Assign no new approvals, replay principals, evidence verification or transformation coverage by inference. Deploy dual read where needed, compare projected receipts and critical fields, observe errors, run upgrade/downgrade/restore and backend data checks, then separately approve new gated writes. For rollback stop new writes and fall back to v1 while preserving additive history; drop structures only via approved later migration and retention plan. Preserve applied migrations.

The [field binding overlay](field_contracts.csv) preserves all 117 IDs and their Phase 2 validation, sensitivity, lineage and authority. The [workflow overlay](workflow_contracts.csv) keeps all 30 DF/WF/FR bindings and the Phase 1 screen/action, auth, canonical access, conditional assistance, normalization, derived output and notification/retry paths. Fields marked proposed retain old representation until compatibility approval. Cross-check the [product architecture](MANAGED_PRODUCT.md) and CP15 acceptance before coding.
