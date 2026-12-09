# Phase 5 acceptance and Phase 6 entry decisions

Prepared 2026-12-10 under [GOV-006-SF-01](SOLO_FOUNDER_DECISION_006.md#approval-record). Decisions D and E require explicit founder approval. The programme ledger retains the separate states of development verification, founder acceptance, independent validation, and operational authorization.

## D · Accept the completed synthetic Phase 5 development scope

Accept the verified CP00–CP15 evidence after the catalogue PR has merged, its exact main tree has been fetched, and its post-merge checks pass. Scope is the synthetic development implementation of the [Directive 006 decisions](DECISIONS.md#md006-cp08cp11--synthetic-catalogue-and-typed-bindings) and the [CP07 direct-quantity contract](SOLO_FOUNDER_DECISION_006.md#c-p3-n02-exact-quantity-basis-for-development).

| Evidence area | Development criterion |
|---|---|
| Identity and state history | Authorized Resource/ResourceState intake with pinned conditions, exact decimal storage, immutable snapshots, provenance and one winning head under contention. |
| Availability and direct commercial chain | Existing current-source, expiry, hold and transaction fences, plus exact equivalent-unit coverage across the direct chain, safe replay and rejection of scheduling for the synthetic profile. |
| Material and quality declarations | Default-disabled per-tenant catalogue. Immutable versions, optional bindings on ResourceState, Demand and Capability, explicit missing or stale results. Compare declared references only and preserve physical qualification as UNKNOWN. |
| Transformation boundary | Separate declared input and expected-output quantities. Actual output stays unknown. Transformed allocation is outside the approved scope. |
| Persistence and security | Additive SQLite/PostgreSQL migration, no legacy backfill, preserved legacy APIs and historical rows, tenant-qualified constraints, duplicate-write and concurrent-revision tests. |

See the [Phase 5 checkpoint ledger](DIRECTIVE_006_ENTRY.md) and the implementation PR for exact test receipts and merged SHA. D is founder acceptance of this development scope. It grants no independent field validation, industrial authority, or release.

## E · Approve a bounded Phase 6 synthetic evidence and verification contract

If D is accepted, authorize CP16–CP31 to implement and test this same-tenant, default-disabled synthetic slice of P3-N04. It supplements the 005A decision sheet for development. Require separate path, actor and record scoping, additive migrations and backward compatibility.

1. **Evidence admission and privacy.** Preserve the existing v1 execution plan/report/correction chain. Introduce private, bounded, synthetic-only exhibit intake, immutable versioned evidence identity and attributed admission outcomes. Store limited synthetic content/provenance and integrity digests. Only entitled tenant actors and scoped review roles may access an exhibit. Retain admitted, rejected, conflicting and superseded test records for reproducibility. Apply the fixture disposal policy only to isolated synthetic environments. A digest or admissibility record conveys no factual verification. Real data use, storage, retention and disclosure policies require separate qualified review.
2. **Claims and determinations.** Bind an explicit claim revision to the attributable execution report, observation, measured amount and evidence revisions. Determinations have a separately authorized, same-tenant synthetic verifier identity distinct from claimant and operator where the applicable policy requires it. Preserve partial verified, rejected, disputed and unresolved quantities, including conflicts. No evidence alone, delivery report, commercial status or self-attestation yields a verified outcome.
3. **Corrections and reconciliation.** Append attributed superseding records with expected revision checks. Preserve originals and compute the selected measurement/accounting residual exactly with pinned registry and units. Preserve unverified shortfalls and contradictory evidence. A synthetic determination or reconciliation shall neither credit nor debit a canonical ResourceState, schedule work, mutate physical custody nor trigger payment. React to stale dependencies with conflict or UNKNOWN and require a separate reviewed canonical write if future scope permits.
4. **Consistency and acceptance.** Use existing scoped sessions, atomic local writes and outbox patterns. Apply local constraints and revision checks to serialize conflicting synthetic determinations and corrections. Verify in PostgreSQL, including competing predecessors, duplicate submissions, rollback, tenant denial and attributable replay. Keep P3-N01, N03 and N05 pending for their broader authority, cross-tenant collaboration, immutable command receipt and generalized writer/retry contracts. This scoped E does not ratify those contracts or external operational gates.

**D and E are founder approved.** See the [dated decision record](DECISIONS.md#md006-de--phase-5-acceptance-and-bounded-phase-6-adoption) for the exact accepted baseline and synthetic scope. Full Phase 6 founder acceptance remains a later decision on the actual implementation and evidence. Phase 7 remains outside the scope.
