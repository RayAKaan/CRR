# Master Directive 008 — bounded MVP-8 development governance, MVP-7 acceptance record, and MVP mapping

**Issued by the sole founder on 2026-12-10** (Master Directive 008, "MVP Product Completion,
Technical Proof and Acceptance Package"). Founder decisions recorded below were communicated by the
sole founder on 2026-12-10 in the message "CRR — Founder Decisions: MD008" (Arena session
provenance). Base repository: `2a782b1ac4b81b076b277e165e7bbfd5af172ba8` (remote `main`
unchanged; latest main CI run 48382027552 success). Implementation branch:
`feat/mvp-08-product-proof`.

## 1. MD008-A — MVP-7 founder development acceptance (Decision 1)

**ACCEPTED by the sole founder on 2026-12-10** — the reviewed and corrected MVP-7 on branch
`feat/mvp-08-product-proof` at commit
**`0d32cf2e4622859294d30cbed6698e0c9c664c51`** (full SHA recorded in this authoritative record).

The accepted commit contains:

- the original MVP-7 implementation at `2c38c53c2953371632ec45f23db5062e3629d547`
  (branch `feat/mvp-07-opportunity-engine`);
- the MD008-E confirmed-defect corrections at `cccd5156eaf7b049d25e8defd051abaf229ea27a`
  (PARTIAL economics status, applicability flags, transformation-route mandatory unknowns,
  scan-truncation disclosure);
- the benchmark disclosure and reviewed baseline at `0d32cf2e4622859294d30cbed6698e0c9c664c51`
  (`benchmarks/results/mvp7_benchmark_20261210T005246Z.json`, seed 7).

Acceptance includes: reported validation evidence of **307 passing tests** (27 PostgreSQL-gated
skips, SQLite CI configuration); assessment contract `assessment-0.1`; deterministic assessment
semantics; fail-closed availability and mandatory-unknown handling; explicit economic limitations;
read-only computational authority; tenant isolation.

**Explicitly not established by this acceptance:** independent validation, commercial validation,
production readiness, regulatory approval, or operational authorization. Remote publication and
GitHub CI verification of the accepted commits remain separate requirements (the branch is local;
no push credentials exist in this environment).

**Directive 007 is CLOSED within its accepted development scope. GOV-007-SF-01 is EXPIRED**
(expired at MVP-7 founder acceptance per its own terms; confirmed by Decision 1).

The focused §9.1–9.10 assurance review supporting this acceptance is recorded in
[MD008_MVP7_ASSURANCE_REVIEW.md](MD008_MVP7_ASSURANCE_REVIEW.md) (commit `48449bc`).

## 2. MD008-B — GOV-008-SF-01: bounded MVP-8 development arrangement (Decision 2)

**APPROVED by the sole founder on 2026-12-10 — not restricted to documentation-only changes.**
The complete bounded MVP-8 development scope of Master Directive 008 is authorized, including:

- additive governance and programme documentation;
- minimal CRR Workspace implementation sharing the assessment service;
- shared computational service integration;
- additive, backward-compatible API improvements;
- scoped computational defect corrections under MD008-E (confirmed defects only, with regression
  tests — already applied at `cccd515` under the §9 review authority);
- economic transparency and blocker/unrealized-opportunity presentation;
- developer documentation and an independent-consumer example client with contract tests;
- credential lifecycle and security hardening (request/compute limits, safe errors,
  process-local rate limiting);
- synthetic material knowledge and demonstration datasets (synthetic only);
- local and disposable demonstration environments and a minimal deployment plan (no public deploy);
- testing, benchmarking and reproducibility;
- commercial validation preparation (research only).

Engine and API behavior changes are permitted where explicitly authorized by MD008-C through
MD008-I and necessary to satisfy the directive. **The governance amendment itself does not grant
unrestricted authority to modify normative contracts.**

### Preserved restrictions (unchanged, all still in force)

- No unapproved breaking changes to normative contracts.
- No adoption of held normative decisions (P3-N01/N03/N05 held; P3-N04 limited to its synthetic scope).
- No cross-tenant discovery, disclosure, or any cross-tenant operation.
- No unauthorized canonical state mutations.
- No commercial commitments, offers, agreements, payments, dispatch, marketplace, or physical operations.
- No external AI provider activation.
- No unapproved real-world knowledge admission (public-source research may be documented separately
  without activation).
- No customer confidential data collection.
- No external outreach without authorization.
- No public production deployment.
- No substitution of agent self-review for independent validation.
- Development and demonstration data remain synthetic; the synthetic demo mode must be
  unmistakable; forbidden display claims remain forbidden (guaranteed savings, best possible
  route, fully compliant, verified supplier, ready for shipment, AI-certified, zero-risk).
- Physical reality precedence; deterministic mandatory constraints; UNKNOWN blocks authorization;
  exact Decimal arithmetic for quantities/money; conservation/no over-allocation;
  human authority over physical/financial/canonical transitions; no silent protocol changes;
  modular monolith, no new services/frameworks absent demonstrated need.

GOV-008-SF-01 is established for the duration of MVP-8 and **expires upon founder development
acceptance of MVP-8, explicit withdrawal, or replacement**. It does not substitute for independent
architectural/legal/safety/privacy review, independent verification, production approval, or
physical operational authorization. The execution agent must never describe its own review as
independent validation, and never declares acceptance on the founder's behalf.

## 3. MVP milestone mapping (P00–P22 preserved)

The original P00–P22 roadmap in [ROADMAP.md](ROADMAP.md) is preserved unchanged. MVP milestones are
delivery groupings, not renumbered phases:

| MVP milestone | Delivery content | Maps to |
|---|---|---|
| MVP-7 — Computational core (accepted) | Read-only assessment engine | P10 bounded, P11, P08-minimal synthetic |
| MVP-8 — Product and technical proof (this directive) | Minimal browser Workspace on the assessment service, developer docs + example client + contract tests, security hardening, synthetic knowledge prep + admission decision package, demo environments/datasets A–H, commercial prep, acceptance package | P13-thin, P17-minimal, P21-minimal, P08 real-admission decision only |
| MVP-9 — Market and business validation | Customer discovery, permissioned data, paid assessments, Track A/B evidence | P15/P16 adapted; Gates B/D/E; physical pilot still requires Gate C |

MVP-8 is **not** authorization for all of P08/P09/P13/P14/P17/P21; each item must trace to a
directive checkpoint. Every feature must serve correctness, usefulness, consumability, security, or
commercial validation — otherwise it is deferred (§4 of MD008).

## 4. Branch and publication state

- Work proceeds on `feat/mvp-08-product-proof`, branched from `feat/mvp-07-opportunity-engine`
  @ `2c38c53`; no unreviewed patches are applied to `main`.
- Remote `main` remains `2a782b1…`; there are no push credentials in this environment, so all
  deliverables are local commits plus bundle/patch artifacts; publication and GitHub CI
  verification are recorded as outstanding, never claimed.
