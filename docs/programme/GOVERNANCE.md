# Specification precedence and engineering governance

## Precedence register

| Authority | How to use |
|---|---|
| [Amendment 0.1.2](../CRR_NORMATIVE_AMENDMENT_0.1.2.md) | Controls its zero-quantity and ResourceState history/lifecycle clarifications. Preserve zero states as immutable history and keep availability, execution, commercial and epistemic dimensions separate. |
| [Amendment 0.1.1](../CRR_NORMATIVE_AMENDMENT_0.1.1.md) | Controls its explicit clarification scope. §2 governs the base order below. |
| [Protocol](../CRR_PROTOCOL_SPEC.md) → [Domain](../CRR_DOMAIN_MODEL.md) → [Validation](../CRR_VALIDATION_AND_INVARIANTS.md) → [Routing](../CRR_DECISION_AND_ROUTING_SPEC.md) → [API](../CRR_API_CONTRACT.md) → [System design](../SYSTEM_DESIGN.md) → [Data flow](../CRR_DATA_FLOW_ARCHITECTURE.md) | Order defined in amendment §2. Apply scope and authority before compatibility decisions. |
| [Specification index](../CRR_SPECIFICATION_INDEX.md), [conformance matrix](../CRR_CONFORMANCE_MATRIX.md), repository phase plans, README | Orientation, traceability commitments and planned path. Check observed code separately. |
| [Founder/technical lead decisions](DECISIONS.md), research, architecture and roadmap | Programme strategy and implementation scope. They do not amend normative mechanics. |
| Code, migrations and tests | Evidence of executable behavior. A mismatch is an audit finding. It is not automatic authorization to change either side. |

If two applicable requirements conflict, record claim, versions, code path, safety/commercial effect, options, and compatibility/migration impacts. Hold the conflicting change or authorization until the technical lead signs a dated decision. Founder approval covers scope and commercial risk; counsel reviews legal and Sharia questions when required. Material lifecycle, public contract, schema and cross-tenant permissions changes require explicit review before execution.

## Engineering control

One proposed change at a time. Reference the scope, applicable requirement and expected measurable value. Preserve backwards-compatible behavior and existing local work. Extend versioned schemas only when authorized and with upgrade, data/backfill and rollback constraints. Never rewrite applied migrations. For command APIs record authenticated actor, tenant and authorization fact; recheck readiness/current versions before acting; ensure transactional persistence and idempotent external effects. Protect evidence, contracts, telemetry and provider inputs with least privilege, retention and audit policy. Changes entering production require CI, migration and concurrency evidence on the target database, backup/restore checks, release and incident owners, plus a documented rollback or forward repair plan.

For every accepted phase, leave the problem, findings, changed files, commit(s), exact test scope/results, scoped approvals and deferred tasks. Use a worktree or new branch where local work would collide. Report blockers without marking associated requirements met. Developer self-check precedes independent founder/technical-lead acceptance. Field, engineering and commercial signoffs are separate decisions. The [programme gates](COMMERCIAL_GATES.md) define activation.

## Approved synthetic development exception

[GOV-006-SF-01](SOLO_FOUNDER_DECISION_006.md#a-proposed-amendment-gov-006-sf-01) applies within its stated scope and expiry under the [dated founder decision](SOLO_FOUNDER_DECISION_006.md#approval-record). Keep development verification, founder acceptance, independent validation and operational authorization separate. Review each held contract against its own explicit decision.

## Handoff procedure

1. Record repository path, branch, commit, working-tree status and exact pinned upstream base.
2. Link latest status, decisions, technical gaps and requirements. Distinguish observed evidence, assumptions and approvals.
3. List exact commands and results, including skipped or blocked checks. Record external dependency and source/version where applicable.
4. Name next smallest authorized unit of work, prerequisites, owner and stop condition. Reuse the receipts. Do not rerun a broad audit if the pinned inputs are unchanged.
