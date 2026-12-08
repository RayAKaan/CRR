# Programme Phase 3 handoff

**Directive boundary:** Phase 3 requires a separate founder authorization. The next programme work is ratifying and specifying versioned contracts. This handoff neither starts that phase nor authorizes implementation, pilot, provider, outreach or deployment.

## Where to start

1. Fetch main and verify the Phase 2 publication in [#43](https://github.com/RayAKaan/CRR/pull/43). The audited code baseline pre-audit closure was `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3`. The latest tested runtime with both fixes is on main at `42244b9c25a21f764119a36b3888b9d7f019430c`, pending the documentation merge receipt. Compare any later changes by scope before reusing results.
2. Read [programme status](../../programme/STATUS.md), [Phase 2 status](../../programme/PHASE_02_STATUS.md), [precedence](REPOSITORY_AND_SPECIFICATION_BASELINE.md) and [Phase 1 closure](../../product/phase-01/PHASE_01_CLOSURE.md). Reuse the [requirements map](requirement_implementation_mapping.csv), [API](api_contract_review.csv), [lineage](data_lineage.csv), [test evidence](test_coverage.csv) and [technical gaps](technical_gap_register.csv).
3. Upon authorization, sequence MD2-D01 and P2-D01–P2-D03 first, with the technical lead. Specify the accepted scope of Decision/R4, authority by action, versioned mandatory applicability and proof, expected fact versions and optimistic/pessimistic locking consistency. Reconcile the CI-03 exact quantity basis across direct vs transformation routes. Identify existing fields and compatibility/migrations before touching production. Preserve report intake separate from permission to act.
4. Resolve MD2-D03/D05 and P2-D04–P2-D07 with security, qualified evidence/verification and operations reviewers. Define recipient and actor authority, actor-bound replay, protected retention and provenance, explicit evidence admission and claim-specific correction. Decide DB transaction fences and actual PostgreSQL test data with the database owner.
5. Sequence P2-D09/P2-D10 and target reproducible hosting/configuration. Execute separately sanctioned backend parity tests for exact quantity/varying precision, contention between holds and state updates, release/cancel/report races, revocation and safe retries. Current test evidence and gaps are in the [database review](DATABASE_API_AND_LINEAGE.md) and [remediation](CRITICAL_REMEDIATION.md).
6. Keep MD2-D04, MD2-D06 and MD2-D07 separately external. Only founder-approved study recruitment, qualified Saudi counsel and approved insurer/capacity/evidence arrangements can establish operating scope. Jev remains advisory/manual-first and unadmitted. Production readiness, SLA and costs need representative benchmarks and qualified deploy review.
7. Apply [implementation order](engineering_implementation_backlog.csv) after owners decide. Exit only after new specifications are reviewed, behavior/compatibility/authorities are traceable, and exact pilot gates remain explicit. Recommended GPT-6.2 Astra high reasoning for normative and DB/authorization contract reconciliation, xhigh for unresolved cross-spec conflicts. Use Sol high for bounded tests and register validation.

## Deliverable map

| Directive 003 scope | Repository receipt |
| --- | --- |
| Executive verdict and closure | [Acceptance](PHASE_02_ACCEPTANCE.md), [Phase 1 closure](../../product/phase-01/PHASE_01_CLOSURE.md) |
| Inventory, reconciliation and implementation evidence | [Baseline](REPOSITORY_AND_SPECIFICATION_BASELINE.md), [component inventory](repository_component_inventory.csv), [spec reconciliation](specification_reconciliation.csv), [requirements](REQUIREMENTS_TO_CODE.md), [test coverage](test_coverage.csv), [field index](field_implementation_index.csv) |
| Route, approval, revalidation and authorization | [Authority](ROUTE_AUTHORITY.md), [boundaries](authorization_boundaries.csv), [proof dependencies](route_decision_dependencies.csv), [future tests](route_authority_acceptance.csv) |
| Physical/commercial and exact quantities | [Canonical integrity](CANONICAL_INTEGRITY.md), [domain invariants](domain_invariants.csv), [commercial and execution](COMMERCIAL_EXECUTION_AND_ECONOMICS.md), [transitions](commercial_execution_review.csv) |
| Evidence, trust and reconciliation | [Security](SECURITY_COLLABORATION_AND_TRUST.md), [threats](threats_and_mitigations.csv) |
| Database, API, data lineage, events | [Database review](DATABASE_API_AND_LINEAGE.md), [DDL](database_constraints.csv), [API](api_contract_review.csv), [lineage](data_lineage.csv) |
| Jev, industrial knowledge, routing and computation | [Computation](INTELLIGENCE_AND_COMPUTATION.md), [Jev admission](jev_provider_admission.csv), [deterministic implementation](deterministic_capability_implementation.csv) |
| Regulatory, operational, NFR, deployment and quality | [Readiness](OPERATIONAL_READINESS.md), [suite inventory](suite_inventory.csv), [NFR](performance_requirements.csv), [external dependencies](external_dependencies.csv), [scenarios](multi_industry_scenario_review.csv), [dependencies](dependency_inventory.csv) |
| Remediations and engineering sequence | [CP10](CRITICAL_REMEDIATION.md), [architecture](ARCHITECTURE_RECONCILIATION.md), [decisions](phase_02_decisions.csv), [gaps](technical_gap_register.csv), [debt](technical_debt_register.csv), [risk](programme_risks.csv), [backlog](engineering_implementation_backlog.csv) |
| Independent review, next phase, status | [Review](INDEPENDENT_REVIEW.md), this file, [programme checkpoint status](../../programme/PHASE_02_STATUS.md) |

Diagrams are colocated with the reviewed boundaries. Use the Phase 1 wireflows for the user-facing path and CP3 through CP11 diagrams for the current and proposed engineering distinctions. Keep draft, test evidence, contractual readiness, and actual commercial proof separate.
