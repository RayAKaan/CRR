# Master development roadmap

Programme phases P00–P22 are labels for dependencies and approvals. They do not renumber the repository’s implementation milestones or authorize execution. Existing working behavior is inherited. Look up code and evidence in the [baseline inventory](BASELINE_AUDIT.md), scope in [governance](GOVERNANCE.md), and commercial readiness in the [commercial gates](COMMERCIAL_GATES.md). Status for P00 desktop recovery is **complete by filename, partial original fidelity**. Stage D offers an audited baseline toward P02, with gaps open. No later programme phase started.

## Existing milestone crosswalk

| Repository milestone | Programme use |
|---|---|
| Phase 1 conformance/foundation | P02 audit, P04 engineering baseline, P05 canonical core |
| Phase 2A–D demand, capability, transformation and network closure | P05 canonical foundation, P08 knowledge, P10 candidate inputs |
| Phase 3A–D route, physical, logistics and eligibility | P09 rules, P10 routing, P02 verification of scope |
| Phase 3E–F economics/optimization and 3G advisory | P11 comparison, P07 deterministic fallback |
| Phase 4A–D opportunities through reservations and Phase 5 transactions | P12 commercial routing/hardening |
| Phase 6 physical execution | P06 reuse of planned/reported records, corrections and exceptions |
| Phase 7 evidence and independent verification plan | P06 planned gap. No executable verification on pinned baseline |
| Protocol, API and system architecture | P03 precedence and specification, later P17–P22 interoperability and operations where validated |

## Dependency map

```mermaid
flowchart TD
  Research["P00 research"] --> Product["P01 requirements"]
  Research --> Audit["P02 audit"]
  Product --> Spec["P03 specification"]
  Audit --> Spec
  Spec --> Base["P04–05 foundation"]
  Base --> Evidence["P06 evidence"]
  Base --> Knowledge["P08–09 knowledge and rules"]
  Base --> Jev["P07 optional Jev"]
  Knowledge --> Route["P10–12 routes and agreements"]
  Route --> Ops["P13–14 operator and users"]
  Evidence --> Ready["Gate C pilot readiness"]
  Ops --> Ready
  Ready --> Paid["P15–16 paid validation"]
  Paid --> Scale["P17–22 expansion and resilience"]
```

Numbers identify focus areas. P07 and broad self-service P14 are optional for an approved operator-led pilot. P01, P02 and pilot engineering can proceed within independently approved scope without waiting for payment. Controlled live physical operation always requires Gate C and action-level R4. Progress into later stages can be parallel where owners authorize it and dependencies permit. Until P03 approval, this is a proposal. Use Codex reasoning levels medium for bounded document/schema checks, high for cross-module work and xhigh for reviewed correctness/security-heavy decisions. No calendar or budget forecast is implied by relative complexity.

## Phase definitions

### P00 · Commercial research

**Objective and commercial reason.** Preserve Phase 0 evidence and validate where customer spending may exist. **Dependencies.** None. **Existing.** Research reconciliation, ranked opportunities, scenario models and open questions. **Missing.** Fuller A–K originals and remaining source checks; primary evidence.

**Required decision.** Accept recovery fidelity and authorize outreach. **Scope and exclusions.** Recover, review and qualify candidate lanes; exclude deployment and blanket demand or safety claims. **Deliverable.** Evidence register, assumptions, strategy decision and interview plan.

**Tests and security.** CSV/formula/source checks; protect prospect records and restricted attachments. **Complexity and reasoning.** Medium · medium. **Checkpoint, acceptance and exit.** Accepted desktop pack and bounded primary research plan.

### P01 · Customer requirements and product experience

**Objective and commercial reason.** Identify buying authority, operator tasks and the shortest path to a paid verified result. **Dependencies.** 00 and approved scope; fieldwork needs separate permission. **Existing.** Phase 0 stakeholders, hypothesis register and a reference API. **Missing.** Observed buyer, supplier, processor and verifier workflows and bilingual information needs.

**Required decision.** Choose one candidate discovery cohort and dry-run acceptance. **Scope and exclusions.** Specify jobs and prototypes by role; exclude live dispatch, new production code and broad marketplace. **Deliverable.** Evidence-linked role journeys, permission map and prototype acceptance criteria.

**Tests and security.** Partner walkthrough with AR/EN and accessible UI tests; use redacted scenarios and least-privilege paths. **Complexity and reasoning.** Medium · high. **Checkpoint, acceptance and exit.** Independent product review and evidence gaps tagged.

### P02 · Comprehensive technical audit

**Objective and commercial reason.** Reduce risk of building on assumptions or duplicating existing implementation. **Dependencies.** 00 baseline; 01 informs scope. **Existing.** Directive audit, existing CI and focused diagnostic. **Missing.** Live PostgreSQL suite and exhaustive invariant/tenant/API coverage.

**Required decision.** Approve environment and audit depth; triage disputed gaps and fixtures. **Scope and exclusions.** Read-only coverage, DB and threat assessment; exclude implementation fixes. **Deliverable.** Executable conformance map, CI receipts, gap and security register.

**Tests and security.** Repro tests, tenant rejection, concurrency and migrations; isolated stores and no live credentials. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Verified known gaps, reproducible checks and owner decisions.

### P03 · Final master specification

**Objective and commercial reason.** Tie proven customer behavior to a coherent and reviewable technical contract. **Dependencies.** 01, 02. **Existing.** Existing normative docs and advisory schemas. **Missing.** Reconciled role, flow, scoped readiness and immutable authority contracts.

**Required decision.** Resolve MD001-D02, role/evidence/retry semantics and backwards compatibility. **Scope and exclusions.** Specify additions and full field-level flows; exclude silent amendments and a replacement protocol. **Deliverable.** Approved traceability, contracts, data flow and reviewable acceptance plan.

**Tests and security.** Negative invariants, replay/expiry cases and security abuse cases defined; tenant and retention approved. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Independent review and controlling precedence recorded.

### P04 · Engineering foundation

**Objective and commercial reason.** Make selected implementation work reproducible and auditable. **Dependencies.** 02, 03 approval. **Existing.** FastAPI/SQLAlchemy, Alembic, CI, baseline scopes and outbox. **Missing.** Deterministic dates, live PostgreSQL gate, dependency reproducibility, secrets/observability.

**Required decision.** Approve CI environment, dependency policy, owner and proposed SLOs. **Scope and exclusions.** Repair approved test/environment gaps and logging/ops foundations; exclude service split and speculative tooling. **Deliverable.** Green reproducible baseline, deployment and recovery checklists.

**Tests and security.** CI both stores; restore dry run, secret handling and audit redaction. **Complexity and reasoning.** Medium · high. **Checkpoint, acceptance and exit.** Stable full test and isolated database checks on target platform.

### P05 · Canonical resource infrastructure

**Objective and commercial reason.** Enable exact material records, qualified demand and capacity without rework. **Dependencies.** 03, 04. **Existing.** Repository 1 and 2A–D provide org/actor/location, resources/states, units, demand, capability and transformation. **Missing.** Scope-specific typed knowledge bindings and current availability guarantees.

**Required decision.** Preserve legacy API and choose additive references. **Scope and exclusions.** Extend only audited gaps; exclude reimplementing canonical models and uncontrolled foreign-tenant writes. **Deliverable.** Reused canonical contracts with versioned validated references.

**Tests and security.** Unit, zero, boundary, transition/lineage tests; tenancy and concurrency checks. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Exact, attributable qualified intake and round trip verified.

### P06 · Physical execution and verification

**Objective and commercial reason.** Reduce disputes by making delivery facts, corrections and judgments independently reviewable. **Dependencies.** 03–05; suitable execution contracts from existing repo 6. **Existing.** Repository 6 plans/reports/corrections and repository 7 evidence plan. **Missing.** Private evidence lifecycle, claim-specific independent verified outcome and mass reconciliation.

**Required decision.** Define reviewer independence, retention and superseding error workflow. **Scope and exclusions.** Reuse execution APIs and add approved verification/reconciliation gap; exclude automatic verified closure and payment. **Deliverable.** Verified claim and variance workflow with provenance and correction trail.

**Tests and security.** Actual vs planned tests, auth separation, upload, retention and dispute/replay tests. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Controlled replay of claimed and verified outcome with auditable history.

### P07 · Jev integration (optional enabling track)

**Objective and commercial reason.** Reduce reviewed operator effort where measured without introducing authority. **Dependencies.** 03–04; provider conditions and real data consent. **Existing.** Repo 3G deterministic advisory and synthetic archive. **Missing.** Verified rights/interfaces, bounded tasks, Arabic evaluation, calibration and safe monitoring.

**Required decision.** Approve task allowlist, legal data scope, fallback, release threshold. **Scope and exclusions.** Provider abstraction and shadow evaluation; exclude approval powers and guaranteed provider adoption. **Deliverable.** Versioned task/provider contract, evaluation and decision record.

**Tests and security.** Per-task held-out risk/coverage, schema and fallback tests; zero external leakage and no mutation authority. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Adopt only validated tasks or explicitly retain manual/deterministic path.

**MD013 note (2026-12-10, no renumbering).** MD013 implements a bounded subset of
P07 on branch `feat/mvp-13-intelligence-infrastructure`: the provider-independent
Jev infrastructure (DecisionProvider contract, versioned task/model registries,
deterministic fallback, advisory-only envelope), the P07 deliverable shape
(versioned task/provider contract + evaluation harness + decision record), plus
reusable infrastructure (runtime isolation/limits/cache, eval/calibration,
training export, tenant-scoped evidence-aware network observations, bounded API
+ interop examples) and the authorized MD012 gap closures. P07's required founder
decisions (task allowlist for real use, legal data scope, release threshold)
remain **open** — MD013 is synthetic/dev scope only, grants no authority, and does
not claim P07 completion. P00–P22 numbering is unchanged.

### P08 · Material knowledge infrastructure

**Objective and commercial reason.** Reuse approved grade and process definitions across commercial lanes. **Dependencies.** 03–05. **Existing.** Unit registry, resource properties, demand and transformation specifications. **Missing.** Versioned grade/quality/test application and operational knowledge mapping.

**Required decision.** Choose additive registry shape and approvers. **Scope and exclusions.** Implement minimal validated knowledge for target and one contrasting grade; exclude broad taxonomy and hazardous activation. **Deliverable.** Versioned knowledge, publication controls and scope-driven read model.

**Tests and security.** Versions, dimension/scale, graph applicability and cache invalidation; metadata access controls. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Two distinct grades on universal core without hardcoding or authorization escalation.

### P09 · Regulatory and safety reasoning

**Objective and commercial reason.** Support an approved Saudi route with explicit applicability and review. **Dependencies.** 03–05, 08; counsel clearance for approved rule publication. **Existing.** Repository 3D represented eligibility constraints and Phase 0 legal register. **Missing.** Versioned jurisdiction rules, evidence and approval receipts, consistent direct/transform checks.

**Required decision.** Approve actual participant roles, controlling sources and counsel review boundaries. **Scope and exclusions.** Add managed qualification/gates for pilot use; exclude automatic advice, formal compliance claims and cross-border activation. **Deliverable.** Versioned scoped rules, expiry and approval records.

**Tests and security.** Unknown/blocking/prohibited/expiry matrices and role-specific assertions; private permit handling. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Deterministic applicable mandatory blockers at authorization and signed operating scope.

### P10 · Universal route discovery

**Objective and commercial reason.** Find defensible alternatives without scanning irrelevant inventory. **Dependencies.** 05, 08; 09 for operational route claims. **Existing.** Repo 3A–D direct plus single transformation/domain logistics. **Missing.** Current supply and multi-leg capability constraints, consented discovery and search budgets.

**Required decision.** Resolve TA-02, relevant billing/authorization and share-grant policy. **Scope and exclusions.** Extend measured gap first, bounded multi-hop only if buyer value; exclude exhaustive graph. **Deliverable.** Scoped candidates with transparent exclusions and budgets.

**Tests and security.** Small exhaustive oracle, caps, economics handoff, cycle/freshness and access isolation. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Relevant bounded options reproducible and hard feasibility intact.

### P11 · Mathematical optimization

**Objective and commercial reason.** Make eligible options comparable with measured delivered economics. **Dependencies.** 08–10; approved objective and benchmark. **Existing.** Repo 3E/F deterministic economics and feasible candidate ranking. **Missing.** Real delivered assumptions, multi-capacity optimization where shown valuable.

**Required decision.** Approve objective, tie-break rules and quote expiry. **Scope and exclusions.** Extend ranking and constrained choices on feasible set; exclude violations as penalties or mathematically optimal claims on truncated search. **Deliverable.** Exact cost comparator and attributable ranking.

**Tests and security.** Decimal, sensitivity, infeasibility and timeout tests; confidential cost inputs protected. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Buyer can compare landed cost and reproduce approved assumptions.

### P12 · Commercial orchestration

**Objective and commercial reason.** Convert qualified alternatives into safe exact commitments while reusing working APIs. **Dependencies.** 05, 09–11 as needed; 06 for post-agreement evidence. **Existing.** Repo 4A–D and 5 opportunities/offers/agreements/reservations/transactions. **Missing.** Server-authoritative commitment provenance, robust stale/tenant checks and field approvals.

**Required decision.** Resolve TA-03 and legal party/fee authority. **Scope and exclusions.** Harden specific qualification and commercial handoffs; exclude principal trading, payments and generic negotiation engine. **Deliverable.** Agreement-to-reservation/transaction flow with deterministic re-check.

**Tests and security.** PostgreSQL allocation/transaction races, idempotency, stale and policy validation; role and audit checks. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Approved simulated commitments preserve reservation and lifecycle invariants.

### P13 · Operator product

**Objective and commercial reason.** Reduce managed case handling and exception time. **Dependencies.** 01, 05–06, 09, 12 or an approved manual dry-run path. **Existing.** Reference APIs, research workflow and exception data. **Missing.** Operator workspace, evidence intake, qualified review and metrics.

**Required decision.** Approve intake permissions and maximum manual process load. **Scope and exclusions.** Build approved thin queue, approvals, exceptions and evidence review; exclude platform-wide dashboard. **Deliverable.** Bilingual operator case app or controlled workflow with attribution.

**Tests and security.** Role walkthrough, recoverability and accessibility; data least privilege, uploads and monitoring. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Operator completes realistic dry run with evidence and escalation.

### P14 · Supplier and buyer product

**Objective and commercial reason.** Reduce caller re-entry and make routine requests, approval and progress understandable. **Dependencies.** 01, 13; product scope review. **Existing.** Supplier/buyer journeys, canonical APIs, manual product. **Missing.** Simple mobile/desktop onboarding and self-service for observed repeated tasks.

**Required decision.** Approve consent, localization and which tasks merit UI automation. **Scope and exclusions.** Implement narrow role interfaces as needed; exclude replacing ERP and exposing internal graph. **Deliverable.** Role-based bilingual experience and permitted exports.

**Tests and security.** Task completion, rejected/empty/stale flows and access testing; mobile redaction and permissions. **Complexity and reasoning.** Medium · high. **Checkpoint, acceptance and exit.** Buyer and supplier can complete approved tasks with minimal help.

### P15 · Controlled industrial pilot

**Objective and commercial reason.** Safely demonstrate one real physical/verification path under controlled conditions. **Dependencies.** Gate C, 06, 09; approved operational minimum of 10–14. **Existing.** Candidate scenarios, execution foundation and draft pilot criteria. **Missing.** Real qualified lot, permits, carrier, insurance and evidence outcomes.

**Required decision.** Founder, ops, technical lead and Saudi counsel sign the precise scope. **Scope and exclusions.** Run controlled R4 movements with human approvals; exclude uncontrolled new grade, cross-border and speculative onboarding. **Deliverable.** Signed pilot packet, exception contingency, paid receipt when achieved and verified evidence.

**Tests and security.** Dry-run rehearsals, telemetry and stop rules; retention, legal permissions and verifier separation. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Documented safe outcome or halt, Gate D evaluated separately.

### P16 · Commercial validation

**Objective and commercial reason.** Determine repeatability and willingness to pay before scaling. **Dependencies.** 15 and Gates D–E. **Existing.** Illustrative thresholds and buyer interview plan. **Missing.** Paid repeat data, realized operating overhead, qualification and retention.

**Required decision.** Approve lane-specific metrics or alternate validation design. **Scope and exclusions.** Measure verified paid outcomes under real roles; exclude inferring commercial fit from passing tests. **Deliverable.** Go/iterate/stop decision with throughput, acceptance, fees and unit economics.

**Tests and security.** Recompute actual quantities and economics with evidence; confidential contracts controlled. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Paid repeatability and baseline economics sufficient for Gate F review.

### P17 · Enterprise capabilities

**Objective and commercial reason.** Meet evidenced enterprise administration and integration needs. **Dependencies.** 13–16, demonstrated buyer demand. **Existing.** Reference APIs, scope system and approved manual outputs. **Missing.** Controls for delegated org administration, contract-versioned APIs and ERP workflows.

**Required decision.** Approve paid customer requirement, data export and privilege model. **Scope and exclusions.** Implement supported integrations and administration; exclude universal connectors. **Deliverable.** Approved enterprise integration plus observability and ownership.

**Tests and security.** API version/contract, timeouts, replay/RBAC tests; consent, revocation and secrets. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Independent customer integration meets agreed SLO and access scope.

### P18 · Industrial network intelligence

**Objective and commercial reason.** Improve opportunity signals and operations with documented history. **Dependencies.** 06, 16–17, consent and analytical review. **Existing.** Outbox and well-defined canonical/derived split. **Missing.** Permissioned event delivery/metrics and derived learning.

**Required decision.** Approve aggregate thresholds, exclusions and bias/cost measures. **Scope and exclusions.** Build read-only derived analytics; exclude cross-tenant exposure and self-authorizing predictions. **Deliverable.** Reproducible aggregate or insight and lineage.

**Tests and security.** Replay/quality/bias feedback and anonymity tests; scoped metrics. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** A measured benefit under permitted aggregation and no canonical authority crossing.

### P19 · Multi-industry expansion

**Objective and commercial reason.** Replicate measured value in commercial lanes while reusing one core. **Dependencies.** 08–16 lane-by-lane and Gate F for scaling. **Existing.** Horizontal foundation, market shortlist and candidate framework. **Missing.** Verified additional grades, demand, partners, settlement and process economics.

**Required decision.** Select lanes by observed willingness to pay and readiness capacity. **Scope and exclusions.** Activate only individually qualified scopes; exclude blanket industry enablement. **Deliverable.** Scope packets and concurrent-lane capacity/ROI review.

**Tests and security.** Cross-industry regression and workload/rule relevance; isolate permissions and safety holds. **Complexity and reasoning.** High · high. **Checkpoint, acceptance and exit.** Qualified lane(s) pass their own readiness gates without interfering with incumbent operation.

### P20 · Multi-jurisdiction expansion

**Objective and commercial reason.** Meet customer demand in a proven locality without reusing Saudi authority blindly. **Dependencies.** 09, 16, 19 where relevant; local counsel, separate Gate C/F. **Existing.** Jurisdiction-aware design and Saudi path. **Missing.** Local law, end use and role scope, privacy, billing and cross-border controls.

**Required decision.** Local operating authorization and country-specific pricing/partner viability. **Scope and exclusions.** Qualify domestic target pilot then consider authorized cross-border leg; exclude automatic permit equivalence. **Deliverable.** Jurisdiction rule revisions and localized approval package.

**Tests and security.** Conflicting rule scope/expiry, lawful sharing and live rollout test plan. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Individual target routes pass scoped gates, independent local approval retained.

### P21 · Infrastructure platform

**Objective and commercial reason.** Serve repeat partner integration demand on stable contracts. **Dependencies.** 17–20 as relevant and demonstrated independent adoption. **Existing.** Existing API spec and outbox foundation. **Missing.** Production integration/event/service contracts, onboarding and support economics.

**Required decision.** Approve versioning, open versus private boundaries, customer commitments and governance. **Scope and exclusions.** Publish authorized stable APIs and portability where justified; exclude declaring protocol adoption from pilots. **Deliverable.** Integration sandbox, SLO, changelog and deprecation policy.

**Tests and security.** Contract/consumer compatibility, replay/capacity and tenant data controls. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Independent integrator acceptance and viable maintenance/success metrics.

### P22 · Scale and resilience

**Objective and commercial reason.** Protect repeat service and unit economics as traffic and operations grow. **Dependencies.** 04 baseline; 16–21 where rollout is evidenced. **Existing.** Modular monolith, CI and benchmark proposal. **Missing.** Measured workloads, reliable workers, disaster rehearsal, budget and SLO instrumentation.

**Required decision.** Choose measured bottleneck and justify infrastructure changes. **Scope and exclusions.** Optimize indexed reads, bounded queues and recovery; split services only for verified need. **Deliverable.** Performance report, capacity/cost model, incident and recovery playbooks.

**Tests and security.** Tail latency, concurrency, recovery/failure injection and security/retention checks. **Complexity and reasoning.** High · xhigh. **Checkpoint, acceptance and exit.** Measured workload and recovery within reviewed targets with acceptable per-case cost.
