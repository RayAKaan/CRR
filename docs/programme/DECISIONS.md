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

## MD008 · Master Directive 008 — founder decisions of 2026-12-10

**Communicated by the sole founder on 2026-12-10** in the message "CRR — Founder Decisions: MD008" (Arena session provenance). Full governance record: [MD008_MVP8_GOVERNANCE.md](MD008_MVP8_GOVERNANCE.md).

- **Decision 1 — MVP-7 founder development acceptance (MD008-A).** The reviewed and corrected MVP-7 on `feat/mvp-08-product-proof` at **`0d32cf2e4622859294d30cbed6698e0c9c664c51`** is accepted, comprising the original MVP-7 at `2c38c53c2953371632ec45f23db5062e3629d547`, the MD008-E defect corrections at `cccd5156eaf7b049d25e8defd051abaf229ea27a`, and the benchmark disclosure at `0d32cf2…`, with 307 passing tests, contract `assessment-0.1`, deterministic semantics, fail-closed availability/unknowns, explicit economic limitations, read-only authority, and tenant isolation. This is founder development acceptance only — not independent validation, commercial validation, production readiness, regulatory approval, or operational authorization; remote publication and GitHub CI verification remain separate. **Directive 007 is closed within its accepted development scope; GOV-007-SF-01 is expired.**
- **Decision 2 — MD008-B bounded development governance (GOV-008-SF-01).** Approved without documentation-only restriction: the complete bounded MVP-8 scope of Master Directive 008 (Workspace, shared assessment service, additive API improvements, scoped MD008-E corrections, transparency UX, developer docs/example client/contract tests, security hardening, synthetic knowledge and demo datasets, local/disposable demo environments, testing/benchmarking, commercial prep) is authorized, with engine/API behavior changes permitted only where MD008-C…I explicitly authorize them. Preserved restrictions: no unapproved breaking changes; no adoption of held normative decisions; no cross-tenant anything; no unauthorized canonical mutations; no commercial commitments or physical operations; no external AI providers; no unapproved real-world knowledge admission; no customer confidential data; no external outreach; no public production deployment; no agent self-review presented as independent validation. GOV-008-SF-01 expires upon MVP-8 founder development acceptance, withdrawal, or replacement.

## MD009 · Master Directive 009 — founder decisions of 2026-12-10

**Issued by the sole founder on 2026-12-10** (Master Directive 009, "Commercial Discovery, Industrial Value Validation and Computational Infrastructure Viability"). Full governance record: [MD009_MVP9_GOVERNANCE.md](MD009_MVP9_GOVERNANCE.md). Verification at issuance (Checkpoint 00): branch `feat/mvp-08-product-proof` @ `52a95c770c8a2619660bbde14df860b4bdfe1432`, clean tree, remote `main` `2a782b1ac4b81b076b277e165e7bbfd5af172ba8` unchanged, delivery artifacts (bundle + 15 patches + SHA256SUMS) all checksum-verified, GitHub `/user` → 401 (no write access).

- **MD009-A — MVP-8 founder development acceptance.** Upon issuance of this directive, the founder accepts the reported MVP-8 deliverable at **`52a95c770c8a2619660bbde14df860b4bdfe1432`** on `feat/mvp-08-product-proof`, limited to the reported and reviewed synthetic development scope (MVP-7 acceptance reconciliation, §9 assurance review, confirmed-defect corrections, synthetic browser Workspace, shared read-only assessment service, developer docs, stdlib example client, machine-readable contracts, credential lifecycle, request-size limits, safe errors, process-local rate limiting, synthetic knowledge prep, commercial prep without outreach, disposable demo environments, synthetic datasets, negative tests, programme documentation). Reported evidence: 346 passing ordinary tests, 27 PostgreSQL-gated tests skipped (NOT described as passing), ruff/format/mypy passing, SQLite migration checks passing, 12 demo journey steps, 9 negative tests. This acceptance does **not** establish independent validation, production readiness, commercial validation, regulatory approval, real-world material qualification, operational authorization, GitHub publication, or GitHub CI verification. **GOV-008-SF-01 is expired; Directive 008 is closed within its accepted development scope, with the outstanding integration (publication) and PostgreSQL assurance requirements explicitly preserved as open items.**
- **MD009-B — GOV-009-SF-01.** Established for the duration of MVP-9: permits public-source commercial research, existing research reconciliation, competitor investigation, segmentation, hypothesis development, founder-ready outreach preparation, synthetic demonstrations, scoped technical assurance, confirmed-defect remediation, controlled knowledge admission *preparation*, customer data-handling protocol preparation, commercial experiment preparation, analysis of lawfully supplied authorized evidence, reproducible local development/testing, and programme documentation. It does **not** authorize unrestricted engineering expansion, does not replace independent review, and does not authorize real industrial operations. Expires upon MVP-9 founder acceptance, withdrawal, or replacement.
- **MD009-C — publication/integration.** Authorized: prepare and integrate MVP-7/MVP-8 work through the approved process where authenticated write access exists; where unavailable (current state: 401), preserve local work, verify transferable artifacts, prepare exact import instructions and a complete integration package, and identify required founder actions. No unrestricted tokens, no circumvention, no publication/CI claims without evidence.
- **MD009-D — technical assurance and limited remediation.** Confirmed defects materially affecting assessment correctness, tenant isolation, authorization, credential handling, data protection, economic transparency, material compatibility semantics, search completeness reporting, reproducibility, demonstration reliability, or safe handling of authorized research inputs may be corrected. No speculative features.
- **MD009-E — knowledge admission.** The MD008-G package remains **NOT ADMITTED**. Only review and preparation of the smallest possible material-specific assessment scope is authorized; a separate decision package is required before any activation.
- **MD009-F/G/H/I — research and boundaries.** Lawful public-source commercial research permitted; no unnecessary personal data, no scraping private systems, no fabricated relationships, no customer representation. Actual external communication requires separate explicit founder approval — none exists, so outreach is prepared but NOT sent. No confidential customer information until permission/confidentiality/privacy/security conditions are established (protocol prepared). No physical movement, dispatch, ownership change, custody, payments, transactions, binding offers/agreements, production verification, cross-tenant discovery, public production deployment, real-world qualification, unapproved external AI providers, or unrestricted knowledge admission.

## MD010 · Master Directive 010 (engineering workspace) — records of 2026-12-10

- **MD010-1 (workstream separation):** founder separated product engineering (this agent) from commercial discovery (separate agentic workspace). Engineering is not gated on Gmail/outreach; external validation gates preserved. Handoff: docs/programme/MD010_COMERCIAL_HANDOFF.md.
- **MD010-2 (baseline):** MD009 accepted as completed preparation; MD009 State B kept as historical status only, not evidence of industrial/infrastructure value. MVP-8 acceptance at 52a95c770c8a2619660bbde14df860b4bdfe1432 preserved (synthetic scope; 27 PG skips outstanding). Commercial verdict remains UNTESTED — INSUFFICIENT PRIMARY EVIDENCE, with separate verdicts per dimension (industrial usefulness / willingness to pay / repeat usage / infrastructure adoption / economic viability / technical assurance / operational readiness).
- **MD010-3 (bounded engineering scope):** synthetic/disposable-environment engineering only; one confirmed defect corrected (supplier net recovery); additive scenario endpoint; oracle + benchmark evidence. No production deployment, no physical operations, no knowledge admission, no new AI providers.

## MD011 (2026-12-10, branch feat/mvp-11-advanced-computation)

- MD011-B: route depth bounded at 2; conservative cycle policy (no repeated
  transformation id, no return to source state type) disclosed in provenance as
  policy exclusions, not physical impossibility. Default max_depth stays 1;
  `assessment-0.1` response contract preserved (additive fields only).
- MD011-C: PROCESSOR economic perspective added; input acquisition cost must be
  declared (`acquisition_cost_per_unit`), never inferred (UNKNOWN otherwise).
- MD011-D: read-only bounded optimization (exact Fraction greedy under one
  declared shared-capacity constraint, optional source constraint); derived
  recommendations only — never reserves, mutates or authorizes; server bounds
  (depth 2, 24 optimization candidates) disclosed; no solver dependency added.
- MD011-E: counterfactual overrides extended (demand target, output price,
  acquisition/processing cost, additional capacity, disabled transformations),
  all isolated to in-memory copies; `POST /v1/assessments/scenario/compare`
  returns baseline vs scenario with per-demand top-ranked deltas.
- MD011-F: publication still requires real auth (GitHub /user remains 401);
  local commit + verified recovery package remains the disposition.

## MD012 (2026-12-10, branch feat/mvp-12-industrial-coordination, GOV-012-SF-01 proposed)

- CP02-CP04 (MD011 math audit): confirmed defect — under MAXIMIZE_CONTRIBUTION the
  greedy allocated capacity to zero/negative-value routes; corrected (they now
  receive zero and are disclosed). Added honest classifications:
  UNSUPPORTED_MODEL for >1 shared constraint, fixed costs, minimum batches, and
  minimization without a fulfillment requirement; BEST_OBSERVED_PLAN for
  minimization; FEASIBLE_PLAN_NOT_PROVEN when source or per-demand group bounds
  bind; EMPTY is never industrial infeasibility. Counterexamples A-H encoded as
  independently derived tests.
- CP05: depth-2 routes now fail closed on declared-but-unestablished intermediate
  and final quality keys (INTERMEDIATE_QUALITY_UNRESOLVED / QUALITY_UNRESOLVED).
  Undeclared quality makes no claim (documented limitation of existing contracts).
- CP06: second-step minimum batch enforced; guaranteed output always uses
  yield_min, never target.
- CP12: P3-N01, P3-N03, P3-N05 remain HELD (not adopted); P3-N04 remains limited to
  its approved synthetic scope; P3-N02 requires the outstanding independent
  Phase 4 sign-off. Transformed commercial allocations, capacity commitment and
  canonical transformation accounting remain NOT implemented pending founder
  decision — MD012 keeps them read-only/blocked.
- CP14-CP17: opportunity revalidation endpoint added (advisory, server-recomputed);
  no change to opportunity/offer/agreement contracts.
- CP25/CP26/CP32/CP33: transformed reservations, capacity commitment, and
  single/two-transformation execution remain DEFERRED (consequential founder
  decisions required); planning allocations are never reservations.

## MD013 (2026-12-10, branch feat/mvp-13-intelligence-infrastructure, GOV-013-SF-01)

- Intelligence subsystem named **Jev** internally; provider-independent by
  construction (DecisionProvider contract + versioned task/model registries +
  adapters). Core never imports Laya/PyTorch/Transformers/Vega/hosted SDKs
  (test-enforced); the Laya adapter loads its SDK lazily and only under an
  artifact pin.
- Models are advisory-only, permanently. Deterministic systems retain authority
  over canonical state/feasibility/quantities/economics/optimization/
  commitments/reservations/execution authorization/verification/financial
  authorization; unknown mandatory info still blocks; no model output overrides
  a mandatory constraint (authorization-invariant tests).
- Laya Classic English is the initial **dev candidate only, not irrevocable**;
  all Laya/Vega IDs are PROPOSED with pins recorded 2026-12-10 (HF revisions,
  Apache-2.0 as evidence not resolution); no local inference was run this phase;
  hosted TypeSafe Jev is out of scope (would need a separately qualified
  adapter); Vega capabilities are never attributed to Classic.
- Archived benchmark figures verified against the archived evidence (not
  re-inferred, not overwritten): Classic EN 65.2898%/0.411186; Multilingual
  55.8360%/0.325176; Vega 0.8B 27.1252%/0.151905; Vega 4B 46.3067%/0.287648; Kev
  failed/skipped; compatibility 25%.
- Eight synthetic tasks registered DRAFT (material/origin/condition
  classification, demand intent, capability intent, evidence triage, exception
  priority, compatibility advisory) with deterministic authority declared per
  task; exact quantities/prices deterministic-only; no machinery/permit
  inference; evidence triage never verifies; exceptions never auto-resolve;
  compatibility stays high-risk advisory.
- Qualification targets are proposed engineering targets; insufficient sample ⇒
  unqualified; qualification failure never blocks deterministic functionality;
  human review mandatory; synthetic ≠ practitioner-reviewed; synthetic
  performance ≠ field accuracy.
- Training export versioned; auto-accepted model outputs can never be labels;
  champion admission only by a named human; no auto-promotion/continuous
  learning; no paid GPU.
- Runtime: app operates fully with the model runtime absent; kill switch never
  disables the deterministic core; tenant-scoped advisory-only cache; limits,
  circuit breaker, batching with identity preservation; CRR-measured latency
  only.
- API: five bounded read-only `/v1/intelligence/*` endpoints (tasks, models,
  metrics, advise, kill-switch) with scopes intelligence:read/advise/admin;
  additive-only contract preserved.
- CP02 MD012 gaps closed: reusable `compute_freshness`, workspace coordination
  page (freshness/workflow/planned-vs-reported/verified visibility), role-to-
  operation matrix, independent API docs + examples, honest demo coverage
  (MD013 demo 24/24; MD012's 17-step report never claimed the full 24-step
  journey). Held MD012 decisions preserved unchanged.
- Network intelligence: tenant-scoped derived observations from actual records
  only; evidence classes never merged; no cross-tenant aggregation; feedback
  only via reviewed corrections.
- No production activation, no unapproved hosted inference, no customer data, no
  real operations, no auto-learning from live records, no unapproved spend or
  canonical changes (GOV-013-SF-01). Founder acceptance NOT claimed. MD014 not
  started.

## MD019-FOUNDER-PUBLICATION (2026-12-15) - founder authorization

The founder authorized publishing the accumulated development history up to checkpoint 18cdd9863f4dffccdf6f07f5439da2ada338d243 to https://github.com/RayAKaan/CRR on branch eng/opencode-lc00-lc04-baseline.

- Published: 18cdd98 (branch eng/opencode-lc00-lc04-baseline), verified against git ls-remote and the GitHub API; 88 inherited VPS commits plus all subsequent OpenCode commits reachable; inherited baseline 2a782b1a preserved.
- Founder approval applies to this checkpoint and its disclosed limitations. It does not convert unfinished requirements into passing ones and is NOT production authorization.
- Subsequent commits beyond 18cdd98 require separate publication authorization.
