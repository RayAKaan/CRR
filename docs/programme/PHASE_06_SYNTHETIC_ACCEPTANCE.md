# Phase 6 synthetic development acceptance

Decision E authorizes the bounded synthetic work recorded in the [dated founder register](DECISIONS.md#md006-de--phase-5-acceptance-and-bounded-phase-6-adoption). The accepted Phase 5 baseline was `36703a6ce348d3b50381410197040dffcee97335` from PR #55.

## Implementation and limits

- The ordinary app mounts no verification routes. A controlled process can inject `verification_development_tenant` and a set of `synthetic_reviewers` to mount the one-tenant workflow. The reviewer set is an explicit test-role fixture. It conveys no real qualification. Caller authentication, execution read scope, per-action scopes and subject tenancy apply. Reading exhibit content additionally requires the evidence read scope.
- `PUT /v1/synthetic-verification/records/{id}/{revision}` accepts a typed exhibit, admission, claim, determination or reconciliation. `GET /v1/synthetic-verification/records/{kind}/{id}/{revision}` retrieves a scoped, attributed revision. Use only synthetic text (up to 2,048 characters); the exhibit digest is integrity metadata. Admission refers to one exact exhibit revision and is single-decision for that version. A changed exhibit must be appended. No private exhibit text enters the event payload.
- A claim attaches admitted supporting and contradicting observations to an actual **v1 reported** operation. Planned operations are excluded. A determination separates verified, rejected, disputed and unresolved portions. It shares no authority with the claimant, reporter or exhibit uploader. An exact covered amount may still be disputed when the evidence conflicts. Reconciliation carries the unclaimed report portion and the open residual, computed from exact quantities in the report unit. The bounded synthetic arithmetic permits up to 128 coefficient digits and an absolute decimal exponent of 128 on input. It inherits the pinned v1 registry's exact conversions and rejects inexact conversion.
- Corrections append an immediate successor; descendants of superseded reports, claims, exhibits or determinations are visibly historical. New determinations and reconciliations require current dependencies. Existing Execution aggregate locking and a local unique revision protect competing synthetic writes. Natural replay of the same authored revision emits one metadata event. No synthetic outcome alters canonical resources, execution, scheduling, custody or payments.
- Migration `06e6d1ca7a3e` adds the private synthetic ledger, with tenant-qualified report/actor references and predecessor constraints. Upgrade backfills no records. A disposable downgrade removes the synthetic ledger and preserves v1 rows. Operational retention and data handling require a separate review.

## Acceptance evidence and decision F

The implementation PR records the tested tree, full ordinary and PostgreSQL suites, migration alignment, legacy report preservation, scoped reads, append-only correction invalidation, contention, rollback and exact reconciliation. See the PR for the verified main SHA and post-merge receipt.

**F · Proposed founder acceptance:** Accept the bounded Phase 6 synthetic development result at the verified merged head. This acceptance records reproducible development completion only. Independent real evidence, privacy, legal, safety, commercial and production approvals remain separate. P3-N01, P3-N03 and P3-N05 remain held outside the existing baseline. P3-N04 remains limited to decision E's controlled development scope.

## Phase 7 handoff

After actual Phase 6 acceptance, retain the default-disabled workflows and preserved v1 authority. Any Jev or provider-admission work requires a new directive and the existing rights, task, scoped evaluation, privacy, security and deployment gates. Reuse the deterministic manual baselines and synthetic acceptance receipts. No Phase 7 implementation or activation is part of Directive 006.
