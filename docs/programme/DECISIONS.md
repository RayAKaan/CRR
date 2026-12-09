# Architectural and strategic decisions

## MD001-01 · Horizontal foundation, bounded operation

**Effective 2026-12-08. Founder and technical lead directive.**

Build horizontally. Validate vertically. Expand through industrial demand. Retain one industry-agnostic canonical, routing, transaction and verification foundation. Put material knowledge, jurisdictional rules, tests and partner operations into validated, versioned scopes. Multiple industries may operate concurrently while each proposed resource/route/participant/jurisdiction scope meets its own gates. Discovery may precede authorization. Unknown mandatory conditions prevent the relevant action. Representation is not an activation criterion.

The original Phase 0 ranking remains evidence of a **conditional commercial priority**. Assess clean natural HDPE offcuts near Riyadh first if producer specifications, buyer demand and viable delivery can be shown. Sorted alloy aluminum, baled OCC and Qassim date pits remain candidates. Evaluate new inbound opportunities across industries on recurring demand and documented customer problem, cost, available volume, geography, contribution and repeat potential. Rerank once elicited demand, route prices or approvals change. Preserve the published scenario assumptions. The HDPE fixed fee and illustration do not generalize. Use managed sourcing, qualification and documented closeout as the thin product. Compare subscriptions, commissions and enterprise services only where the paying buyer, value, cost and approved role warrant them. Avoid taking title or holding funds without independent justification and review.

**Still valid:** institutional context and observed competitor positioning within source limits, screening criteria, measured sensitivity, title/settlement caution, documentary needs, and a buyer-first approach. **To investigate:** accessible volume, buyer price/fees and repeat demand by scope, current competitors and official interfaces, advisor-reviewed licensing, operational overhead and computational cost as breadth grows.

**Gate correction:** programme requirements analysis and narrowly scoped dry-run/pilot engineering may proceed after independent scope approval without paid prior shipments. No physical operation without route-specific readiness. Paid, independently verified and repeat transactions are commercial validation gates. The historical Phase 0 recommendation to wait for repeats before *all* product specification is superseded. Repository implementation phase names are unchanged.

**Authority:** the directive sets strategy and work scope. Existing normative specifications retain authority over protocol behavior. Any inconsistent implementation or new requirement must be logged, reviewed and resolved explicitly. This decision grants no implementation or launch authorization.

## Decisions requiring review

| ID | Owner | Decision and prerequisite |
|---|---|---|
| MD001-D02 | Technical lead | Choose additive validation metadata/readiness boundary and precedence once existing API contracts and policy evidence are audited |
| MD001-D03 | Founder/counsel | Approve discovery outreach and choose pilot customer, commercial role and third-party liability after written findings |
| MD001-D04 | Technical lead/privacy reviewer | Approve provider task/rights/data scope or deterministic/manual fallback after reproducible review |
| MD001-D05 | Founder and technical lead | Approve programme Phase 1 scope and sequencing separately from dispatch and scaling |

## MD006-CP08–CP11 · Synthetic catalogue and typed bindings

**Approved by the sole founder on 2026-12-09 under GOV-006-SF-01.** The [approval record on PR #54](https://github.com/RayAKaan/CRR/pull/54#issuecomment-7561319000) and founder continuation authorize a default-disabled tenant-scoped synthetic catalogue, immutable material and quality definitions with explicit revisions, optional ResourceState/Demand/Capability bindings, explicit unknowns, and separate declared transformation inputs and expected outputs in synthetic tests. Existing records retain their values and unclassified status until an explicit revision-specific declaration.

This is a founder development decision. It does not adopt P3-N01, P3-N03, P3-N04 or P3-N05, permit transformed allocations, grant real qualification or dispatch, establish independent validation, or constitute Phase 5 acceptance. The external privacy, safety, commercial and operational gates remain separate.

## MD006-D/E · Phase 5 acceptance and bounded Phase 6 adoption

**Approved by the founder on 2026-12-10 in the response to the consolidated decision request: “Approve D and E.”** The response refers to the [exact decision package at main `36703a6ce348d3b50381410197040dffcee97335`](https://github.com/RayAKaan/CRR/blob/36703a6ce348d3b50381410197040dffcee97335/docs/programme/PHASE_05_ACCEPTANCE_AND_P06_ENTRY.md). [PR #55](https://github.com/RayAKaan/CRR/pull/55) and its post-merge checks establish the verified Phase 5 development baseline. D records founder acceptance of that development scope. E approves only the default-disabled same-tenant synthetic Phase 6 evidence, verification, correction and reconciliation scope under GOV-006-SF-01.

This decision adopts only the stated synthetic portion of P3-N04 and does not record independent validation, Phase 6 acceptance, or operational authority. P3-N01, P3-N03, P3-N05 and external gates remain separate.

## MD006-F · Phase 6 synthetic development acceptance (Decision F)

**Approved by the sole founder on 2026-12-10.** Receipt: [PR #56, comment 7562904868](https://github.com/RayAKaan/CRR/pull/56#issuecomment-7562904868). The founder accepted the bounded Phase 6 synthetic-development result at commit `2a782b1ac4b81b076b277e165e7bbfd5af172ba8` (merge of #56, post-merge CI run [48382027552](https://github.com/RayAKaan/CRR/actions/runs/48382027552) success on `test` and `postgres`).

Scope is precisely the bounded synthetic evidence/verification/reconciliation development documented in [PHASE_06_SYNTHETIC_ACCEPTANCE.md](PHASE_06_SYNTHETIC_ACCEPTANCE.md) at that commit. This is **founder acceptance of reproducible development completion only** — not independent validation, not real evidence/privacy/legal/safety/commercial approval, not production readiness, and not authorization of live industrial operations. P3-N01, P3-N03 and P3-N05 remain outside the accepted baseline; P3-N04 remains limited to Decision E's controlled synthetic scope. GOV-006-SF-01 expired at this acceptance. Phase 7+ requires a new directive.

## MD007 · Master Directive 007 — MVP-7 bounded development decisions

**Issued by the sole founder on 2026-12-10** (Master Directive 007, "Minimum Viable Computational Infrastructure — Computational Core"). Delivery milestone MVP-7 builds the CRR Resource Opportunity Engine computational core. The original P00–P22 roadmap is preserved unchanged; MVP-7/8/9 are delivery groupings mapped to it (see [MD007 governance record](MD007_MVP7_GOVERNANCE.md)). Recorded decisions:

- **MD007-A — Directive 006 closure.** Documentation-only propagation of Decision F (this section above plus STATUS.md, PHASE_06_SYNTHETIC_ACCEPTANCE.md and DIRECTIVE_006_ENTRY.md). Development completion, founder acceptance, independent validation and operational authorization remain distinct. No real industrial operation is approved.
- **MD007-B — Bounded MVP-7 development governance.** New scoped solo-founder arrangement for MVP-7 (local development, synthetic/disposable environments, explicitly approved additive contracts, agent self-review, reproducible evidence, later founder development acceptance). It does not substitute for independent architectural/legal/safety/privacy/verification/production review, and expires at MVP-7 founder acceptance, withdrawal, or replacement. The execution agent must never describe its own review as independent validation. Full text: [MD007_MVP7_GOVERNANCE.md](MD007_MVP7_GOVERNANCE.md).
- **MD007-C — Single-tenant assessment boundary.** Resource-first and demand-first discovery run only inside the caller's authorized assessment tenant. No cross-tenant discovery, shared marketplace, implicit disclosure or new cross-organization grants. Synthetic participant representations in an assessment tenant establish no real ownership or commercial relationship. P3-N03 remains held.
- **MD007-D — Additive assessment contracts.** New read-only computational assessment interfaces (resource-first discovery, demand-first discovery, feasibility, economic comparison, blocker reporting, provenance) as a separate assessment service with additive API contracts. Existing `/v1/routes/compute` and all transaction/reservation/opportunity/execution semantics are unchanged. Bounded assessment-specific authorization, not blanket P3-N01 adoption.
- **MD007-E — Scoped availability resolution.** Assessment resolves current availability from the current ResourceState minus existing active, unexpired reservations (reusing `active_reserved_quantity`), in exact units. An assessment is a time-specific observation, not a reservation or guarantee. No allocation mutations or new authorization paths. Conflicting specifications stop the affected checkpoint for a scoped decision.
- **MD007-F — Delivered economic comparison.** Separate assessment-specific economic calculation and ranking reusing existing economics primitives and exact arithmetic. Explicit assumptions, one defined perspective per query mode, transparent components, exact money. Unknown costs never silently become zero; incomplete economics stay distinguishable from comparable routes; hypothetical economics stay distinguishable from confirmed quotations.
- **MD007-G — Synthetic material knowledge.** Bounded synthetic knowledge fixtures for two contrasting material families (HDPE, aluminum) for technical validation only. The synthetic catalogue is not promoted to a production registry; synthetic compatibility/quality/yield assumptions are not verified industrial facts. A real material-knowledge admission decision is prepared separately for MVP-8/MVP-9.
- **MD007-H — Commercial and operational exclusions.** MVP-7 creates no binding opportunities, offers, agreements, reservations, transactions, payments, dispatch, execution, ownership changes or verified outcomes. TA-03 commercial candidate authorization remediation is deferred where unnecessary for read-only assessment; assessment outputs still carry trustworthy computational provenance. P3-N01, P3-N03, P3-N05 remain held; P3-N04 remains limited to its approved synthetic scope.
