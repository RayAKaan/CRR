# Phase 1 requirements to executable evidence

**CP2 · 2026-12-08.** Review basis [CP1 baseline](REPOSITORY_AND_SPECIFICATION_BASELINE.md), integrated main `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3`, and [Phase 1 specification](../../product/phase-01/). Keep stable Phase 1 requirement and criterion IDs.

## Authoritative registers

- [Requirement implementation mapping](requirement_implementation_mapping.csv) joins all 30 FRs to their workflows, logical flows, screens and primary criteria. It links case-specific source, endpoint, persistence, scope and known test references, and records unresolved gaps, severity and future phase. Literal scopes are pulled from the API inventory for mapped routes. Inherited business-rule coverage includes authority/mandatory gates, per-object access and exact replay even when the corresponding acceptance scenario is cross-cutting.
- [Field implementation index](field_implementation_index.csv) covers all 117 logical fields. There are 37 reviewed partial bindings, 15 same-name navigation candidates and 65 fields with no direct typed match. A typed alias does not confirm equivalent provenance or semantics. Further endpoint-by-endpoint review at CP7 must examine authorization, lifecycle, source, visibility, retention, version and whether the intended field belongs in commands, reference data or a derived view.
- [Test coverage](test_coverage.csv) covers all 60 Phase 1 criteria. 36 have narrower executable evidence, eight have no directly applicable runtime evidence, and 16 remain unmeasured nonfunctional targets. Existing suite passes establish only its tested conditions.

## Material gaps

The mapping finds 19 partly implemented, five blocked by architectural decisions, five specified without implementation and one deferred functional requirement. These results classify the full product requirements, across UI, service, authorization and evidence. Existing backend functions remain important and reusable. Managed exchange flow is held by authoritative route approval and revalidation, explicit collaboration grants and tenant boundaries, and independent evidence and verification. A read visibility check or route-derived value does not grant permission to change physical state. The application maintains separate commercial and operational records; the goal for later work is to reconcile them using approved links and proofs. In particular:

- FR-13, FR-16, FR-20 and FR-22 depend on MD2-D01. FR-08 depends on MD2-D03. FR-25 has no independent verification runtime and depends on MD2-D05.
- FR-09 stores recurrence and substitutions metadata. Generating a new approved repeat transaction and maintaining a buyer-specific shortlist are missing product behavior.
- Measured PostgreSQL evidence covers the parallel successor creation case. Capacity holds, multi-hold transactions and contention boundaries need additional dedicated review. No broader throughput or resilience result can be inferred.
- Laya rights, commercial admission and Arabic evidence remain unresolved. Advisory output and the existing structured/manual path are separate from authority.
- The inventory and trace do not authorize data imports, customer outreach, permit interpretation or physical operations.

## Validation and next checkpoint

Read the 30 accepted FRs against their actual endpoint attachments, reviewed foundation/commercial/execution models and schema declarations, and opened or located the named tests. Python checked source, handler and test existence, unique identities, full coverage of all 30 workflow and 117 field records, and all 60 criterion identities. Current CI on the integrated closure ran Ruff, format, mypy, ordinary pytest (227 passed, one skipped, one warning), PostgreSQL migration checks and one PostgreSQL conformance test (one passed, one warning). [Closure CI receipt](https://github.com/RayAKaan/CRR/actions/runs/48064057440). No runtime inputs changed for CP2.

Next CP3 resolves the route authority evidence and design boundary under MD2-D01. Trace each affected approval and mutation, distinguish fact intake from authority to act, and record required decisions. The source baseline and trace flags do not demonstrate an actual unauthorized movement.
