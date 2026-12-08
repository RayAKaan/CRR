# CRR product and architecture direction

Status is proposed. This document preserves existing protocol semantics and uses the [baseline audit](BASELINE_AUDIT.md) as the executable boundary.

## Product and logical boundaries

Let suppliers describe what they have, buyers specify what they need and processors offer dated capacity and input/output specifications in their own terms. Translate to a reviewed structured case. Show eligible options, data gaps, landed cost, outcome evidence and actions each actor can take. Begin with operator-managed sourcing and independent closeout for one qualified use case. Reuse the same workflow for a second material lane in a dry run before generalizing. Give supplier and logistics mobile capture and Arabic RTL. Give procurement, operator, QA and verifier a focused bilingual comparison and action view. Use existing signed files and permissioned exports until integration value is measured.

Use one modular monolith with these logical owners. No new service is assumed.

| Boundary | Responsibility and authority |
|---|---|
| Canonical domain | Reuse Organization, Actor, Location, Resource, immutable ResourceState, Demand, Capability, Transformation, economic and commercial objects. Distinguish route/decision snapshots, execution/events and claim verification following existing definitions. |
| Knowledge | Versioned material, units, transformation, quality, jurisdiction, safety and evidence facts, each scoped and attributable with review and deprecation. |
| Deterministic reasoning | Resolve applicable definitions and hard constraints, availability, capacity, approvals and binding authorization. |
| Routing and optimization | Discover bounded candidates. Evaluate authoritative constraints first. Rank only feasible alternatives with exact economics and reproducible objective/policy. |
| Jev | Interpret and explain within the advisory boundary. Human or deterministic workflows continue without it. |
| Commercial | Opportunities, offers, agreements, reservations and transactions. Separate authority from pricing estimates and actual movement. |
| Execution | Plan/report attributed events and preserve corrections, exceptions, times and custody observations. |
| Verification and reconciliation | Evidence provenance, independent adjudication of individual claims, approved variance and actual balance. No automatic authority from attachments, billing or closed status. |
| Network intelligence | Derived aggregated performance and recommendations with consent, anonymity thresholds, access lineage and replay. |
| Interfaces and platform | Role-shaped intake and approvals, tenancy, persistence, events, scheduling, APIs, security, observability, deployment and approved enterprise integrations. |

## Knowledge design

Propose a versioned registry using existing identifiers and unit registry where compatible. Separate resource identity, material family/grade, condition, sector/activity, intended use and legal classification. Store characterized properties with unit dimension, range, observation method, evidence and tolerance. Define grade specifications and product constraints per use, tests and contamination/hazard characteristics, handling/storage/transport constraints, and approved compatible applications. A resource may serve multiple sectors; sector is a discovery dimension. Material definitions may be reused across constraints.

Transformation definitions version input/output/facility specifications, capacities, meter/cutoff timing, process variants, yields, tolerances, losses and disposition. Preserve dimensional conversion and conservation. Executions reference actual effective inputs/outputs by lineage. Use registry records containing stable ID, immutable revision, effective interval, authoritative provenance, source digest, review status, references and change reason. Preserve versions used for historical replay. Validate drafts for unit, contradictory constraints, required references and reviewer overreach, then approve bounded publication independently. Representable high-risk or controlled records remain exploration-only pending explicit policy, safety, roles, handling and readiness approvals. No domain change is implied by publishing a new knowledge entry.

## Scoped operational readiness

Readiness is a derived assessment key with material family and grade, condition, intended end use, route leg/transformation, applicable jurisdictions, participants and capabilities, evidence scope and the contemplated action. Reference canonical facts, rule versions, evaluator version, timestamps, acting and reviewing entities, source evidence, limitations, applicability and expiry. A grade can be R4 on one domestic route and R1 for another use. Readiness never replaces CRR protocol conformance levels 0–5.

| Stage | Minimum evidence and allowed activity |
|---|---|
| R0 Representable | Valid canonical schema, scoped taxonomy/unit identity and provenance at stated confidence. Register as draft or observation. |
| R1 Discoverable | Authorized supply, demand, processor data and quality/disclosure scope. Search and compare preliminary listings. |
| R2 Assessable | Approved material/grade/use and comparable quality, quantity, processing and cost facts. Analyze within declared limits. |
| R3 Routable | Versioned applicable mandatory checks, evaluated per leg with authoritative inputs. Report feasible routes only for resolved scopes. Record rejected or unassessed alternatives separately. No dispatch. |
| R4 Operational | Written scoped counsel/technical decisions where required, current permissions/credentials, carrier/capacity, exact agreements, independent evidence route, contingency, insurance and human approval. Authorize only the specific permitted action with revalidation at commitment/reservation and dispatch. |
| R5 Commercially validated | Paid verified outcomes and approved repeat and contribution measures. Review scope, data confidence and risk before scaling. |

Expire/reassess on a condition change, permission lapse, quote expiry, capacity change, revised rule or safety event. Re-evaluate against current facts at each authorization boundary. Historical snapshots keep prior decisions and new superseding records. If applicability is unknown, block protected actions while allowing permitted search. A readiness stage label cannot act as approval by itself.

## Saudi jurisdiction and ethics

Use an applicability key combining authority, jurisdiction(s), regulated activity, legal class, use, participant role, transport leg and effective time. Link official text, binding review status, source record and digest, reviewer, verified scope, effective/expiry dates, required evidence, applicable exceptions, approval and renewal/calendar triggers. Track authority changes and impact mapping separately from material taxonomy. Route re-evaluation uses effective law, site/access conditions and authority evidence, preserving prior facts. Default to qualified manual review for undecided conditions and log decision scope.

Start with the [legal question register](../research/phase-00/regulatory_question_register.csv) covering waste/recovery, industrial and environmental permits, transport/manifests, food/feed/food-contact, commercial structure, foreign investment, VAT/e-invoicing, custody, contracts, insurance, liabilities, personal data, cybersecurity, evidence retention and cross-border roles. Inventory statutes and exceptions with written Saudi counsel interpretation before approval. Validate who controls evidence, retention, permitted transfers and what gets redacted. Match exact local role and material/use. Use direct counterparty settlement with disclosed fees and avoid title, customer funds or interest-based facilities unless approved separately. Record no formal legal or Sharia certification without qualified review.

## Deterministic capability map

| Stage | Grouped capabilities and accountable inputs |
|---|---|
| Qualify | Identity, actor/role, material/grade, ResourceState and unit/quantity, quality, compatibility. Use approved facts and methods. |
| Discover and assess | Candidate selection then geography, logistics, time, capability, capacity, transform and conservation. Record per-leg assumptions. |
| Constrain | Regulatory applicability, safety, evidence sufficiency, ethical commercial policy and operational risk. Record scope, effective policy, severity and accountable reviewer. |
| Compare | Delivered economics and constrained mathematical optimization on the feasible subset, with versioned currency/unit assumptions and explainable tradeoffs. |
| Authorize | Reserve and transaction validate against current state/capacity, signed terms, mandate and replay-safe exact amounts. |
| Execute and close | Validate reported operations versus plan, confirm who acts, handle exceptions and correct by append. Verify claims independently and reconcile mass/quality/outcome or dispute rather than ratifying a plan. |
| Learn | Derive network performance and risks from permissioned data, preserve provenance and retain a human escalation path. |

Use internal PASS, FAIL, UNKNOWN and NOT_APPLICABLE as proposed validation outcomes and map to existing normative statuses after review. NOT_APPLICABLE requires a positive scope reason and versioned basis. Mandatory FAIL or UNKNOWN prevents the relevant authorization. Optimization never buys acceptance by pricing a hard violation. Soft preferences may influence ranking only after feasibility. TA-02/03 require a server-evidence contract and authorized API compatibility decision before implementation.

## Proposed workflow envelope

Authenticated actor + intent → tenant/object authorization → source, schema and unit normalization → draft/canonical validation → approved versioned knowledge lookups → deterministic rules and candidate selection → feasible comparison → explicit human approval → server recheck and versioned transaction → immutable state/event → role-filtered downstream consumption → reviewed evidence and reconciliation. Jev can assist draft extraction or explanation between validation steps. No generated value advances to canonical truth without the governing checks.

Keep live commands synchronous at the transactional boundary. Long candidate jobs, advisory inference, document processing and permitted outbound delivery can be asynchronous with stable idempotency, bounded retries, dead-letter and status. Preserve request tuple (actor, scope, relevant input/schema and facts/rules/provider versions, decision time, candidate and policy fingerprints, status and evidence refs) for audit. Store transactional state/outbox distinctly from analytically derived indexes. Redact partner price, owner, license and site details by actor permission. Obtain signoff on tenant-sharing model, data retention and audit boundaries before pilot. No approved data-flow schema or API change is issued here.
