# CRR — MASTER DIRECTIVE 009: INDUSTRIAL VALUE, INFRASTRUCTURE VIABILITY AND COMMERCIAL VALIDATION PACKAGE

**Date:** 2026-12-10 (Asia/Calcutta) · **Branch:** `research/mvp-09-market-validation` ·
**Predecessor:** MVP-8 accepted at `52a95c770c8a2619660bbde14df860b4bdfe1432` (MD009-A,
synthetic development scope only) · **Scope authority:** GOV-009-SF-01 ·
**Companion research docs:** `docs/research/md009/01_MARKET_DISCOVERY.md` … `05_PRODUCT_TRUST_VERDICT.md`;
governance: `docs/programme/MD009_MVP9_GOVERNANCE.md`, `MD009_INTEGRATION_PACKAGE.md`,
`MD009_TECHNICAL_ASSURANCE.md`.

**Headline result:** all independent research, assurance and preparation work is complete;
**every external experiment is prepared and marked BLOCKED** (publication 401, no
outreach approval, no participants, no counsel, no local PostgreSQL). **No commercial
validation is claimed — none exists.** A negative/insufficient-evidence result is
recorded as the honest outcome; the smallest next assignment is defined in §87.

---

## §1 Executive summary

MVP-9 reconciled the predecessor (checkpoints 00–05), refreshed the market with
lawful public sources retrieved 2026-12-10 (06–11), selected a provisional market
(Riyadh/Central Region, clean HDPE/PP offcut assessment, 12–15), re-validated knowledge
and prepared — but did not send — all customer-discovery artefacts (16–26), defined
blocked experiment protocols (27–39), sized commercial models bottom-up with disclosed
assumptions (40–44), registered product gaps evidence-only (45–48), and recorded trust,
scorecards and verdict states (49–60). Verdict: **State B — continue preparation only**;
commercial claims are unsupported in both directions until E3–E7 evidence exists.

## §2 Predecessor reconciliation — workspace (Checkpoint 00)

Verified: cwd `/home/user/CRR`; HEAD `52a95c7…` clean; remote `main` `2a782b1…`;
15 commits ahead, `main` an ancestor; delivery bundle/patches/SHA256SUMS 16/16 OK;
bundle heads main `2a782b1` + branch `52a95c7`; GitHub `/user` → 401 (no write access).
All recorded in `MD009_MVP9_GOVERNANCE.md`.

## §3 Predecessor reconciliation — acceptance record (MD009-A)

Founder accepts MVP-8 at `52a95c770c8a2619660bbde14df860b4bdfe1432` — synthetic
development scope only. The 27 PG-gated tests are **skipped, not passing**. Acceptance
does NOT establish independent validation, production readiness, commercial validation,
regulatory approval, real-world qualification, operational authorization, publication, or
CI verification. GOV-008-SF-01 expired; Directive 008 closed with preserved open items
(publication/integration + PostgreSQL assurance). Recorded in `DECISIONS.md` §MD009.

## §4 Publication resolution (Checkpoint 01)

BLOCKED externally (401). `MD009_INTEGRATION_PACKAGE.md` contains verified artifacts
(bundle + 15 patches + SHA256SUMS, 16/16 OK) and exact founder instructions: verify →
fetch bundle or `git am` patches → verify SHA/tree identity → open PR
`feat/mvp-08-product-proof` → `main` (never direct push) → CI runs (test + postgres
jobs) → record merge SHA + CI run IDs. No unreviewed change touched `main`.

## §5 PostgreSQL validation (Checkpoint 02)

BLOCKED locally — no PG binaries, not re-provisioned (budget). **No PG results
fabricated.** Authoritative path: CI `postgres` job (postgres:16 service: alembic
upgrade/downgrade/rebuild/check + conformance + `test_postgres_foundation.py`, 27
tests) on the PR. Local Docker procedure documented in `MD009_TECHNICAL_ASSURANCE.md`.
Migration `h1a2b3c4d5e6` (`APIKey.expires_at` nullable) statically inspected: existing
keys remain valid (NULL = non-expiring); expired/revoked keys fail closed (tested);
downgrade loses only expiry metadata (no secrets stored). MVP-7's PG run is not treated
as MVP-8 evidence.

## §6 Security and compatibility review (Checkpoint 03)

`EconomicsStatus.PARTIAL` is an **additive** enum value — tolerant clients unaffected,
strict whitelisting clients must tolerate unknown values (documented limitation; schema
already includes it). No request schema changed; new endpoints and error codes
(`KEY_EXPIRED`, `PAYLOAD_TOO_LARGE`, `RATE_LIMITED`) are additive. Workspace cookie
`crr_ws`: HttpOnly, SameSite=Lax, 8 h, deleted on logout; CSRF posture = SameSite=Lax
(no token) — documented. All workspace interpolation escapes via `_esc`. **Confirmed
defect fixed:** `scripts/demo_seed.py` previously would migrate+seed an existing
non-empty SQLite file; now refuses unless `--allow-existing` (engine type ≠
disposable); regression test added (negative suite 10 passed). Documented limitations:
body cap via Content-Length only; process-local rate limiter.

## §7 Benchmark and discovery limits (Checkpoint 04)

n=1000 benchmark: `records_available=1000`, `records_scanned=50`, `truncated=true` —
disclosed, never represented as exhaustive. Scan is `ORDER BY id LIMIT n`; a valuable
candidate outside the window is not discovered, and the API discloses this; the engine
never claims undiscovered opportunities don't exist. Reference test exists
(`test_assessment_provenance_discloses_available_vs_scanned_records`). No new search
infrastructure built (none without evidence, §18).

## §8 Predecessor disposition (Checkpoint 05)

Classifications: acceptance record — confirmed correct; publication — external
dependency; PG suite — external dependency (blocked, CI path); demo-seeder defect —
confirmed defect, fixed; PARTIAL enum / new error codes / cookie / body cap / rate
limiter / bounded scan — documented limitations; knowledge NOT ADMITTED — confirmed
correct; held normative decisions P3-N01/N03/N05 — unchanged. No correction altered
accepted MVP-8 scope; acceptance reference stays `52a95c7…`.

## §9 Phase 0 recovery (Checkpoint 06)

29 recovered files (20 MD + 9 CSV) + reconciliation + PV register (PV-01…PV-08 all
Open). Recovery copy supplied 2026-12-08; richer A–K originals unrecoverable — files are
condensed reconstructions, treated as such, not silently replaced. Vertical scores,
model cells and unit economics recomputed and retained as desk hypotheses/planning
sensitivities. Only 10 of 78 register claims received independent claim-level review.

## §10 Broken-industry inventory (Checkpoint 07)

A: price opacity (OxCira opaque listings; Scrapo private negotiation). B: counterparty
trust burden (WasteTrade DPP/DIWASS 2026-08 rebuild; ScrapTrade escrow/KYB; ScrapoSure
optional). C: fragmented logistics over a 135.1 Mt waste pool (18.3 Mt manufacturing,
GASTAT 2024 pub. 2025-12-30). D: licensing/EPR compliance cost (Law M/3 Art. 4/11/14/29;
Implementing Reg. 2022 EPR categories; penalties up to 10 y / SAR 30 M). E: national
digital platform crowding generic exchange (MWAN RFQ: 7 apps/37 components/11-yr PPP;
SPA 2026: 9 consortium + 6 standalone qualifiers). F: processing consolidation (SIRC 35
Mt/yr by 2035; ~16 listed plastic plants).

## §11 Industrial decision inventory + competitor refresh (Checkpoints 08–09)

Decisions: disposal route, lot-vs-spec acceptance, counterparty trust, freight, compliance
records, working capital, ESG reporting. CRR addresses spec-fit and partially
trust/records. Competitors verified 2026-12-10: OxCira (KSA, unfunded, intermediary-led),
Cyrkl (EU marketplace, free tier + €99 Pro, 21k entities, consulting), WasteTrade
(compliance-managed, DPP, 4,450+ users), Scrapo (open plastics exchange, 90k businesses),
ScrapTrade (600+ verified traders, escrow, MENA), Rheaply (enterprise reuse, $28.7M
2025, owns Materials Marketplace), EME (C&D components, €5.5k–14k packages), Orbio
(EU, mandatory seller verification), Ambio (qualified recyclate grades), Cirplus
(closed 2026-04-01 — excluded), procurement vendors (NowPurchase, OfBusiness, Zhaogang),
MWAN national platform. **None offers disclosed, auditable lot-vs-demand assessment.**

## §12 Differentiation hypotheses D1–D6 (Checkpoint 10)

D1 buyer-defined spec matching; D2 same-grade delivered-cost incl. freight/risk; D3
exception resolution with disclosed provenance (PARTIAL never ranked, UNKNOWN blocks,
truncation disclosed); D4 compliance adjacency without performing licensed activities;
D5 deterministic reproducible scoring (seeds, benchmark) vs opaque ML; D6 bounded-scan
honesty as a trust feature.

## §13 Anti-thesis: 15 challenges (Checkpoint 11)

Marketplaces solve listing/payment not spec-fit; total waste ≠ accessible grade-pure
tonnage; OxCira is provider-reported only; EPR fees don't flow to software; SIRC
consolidation ≠ CRR's supply; Riyadh MSW share ≠ industrial offcut; AI matching is
opaque where audit matters; downside shows load sensitivity (a feature of per-lot
assessment); one pilot ≠ validation (PV-06 needs repeats); date pits lack signed offtake;
speed benchmark ≠ demand; software-only role still counsel-dependent (Art. 4);
Cirplus closure warns against pure exchange; selling to a marketplace needs their interest
(no outreach). Surviving hypothesis: narrow verifiable assessment niche, service-fee
model — see §14.

## §14 Market selection (Checkpoints 12–15)

Geography: Saudi Arabia, **provisional**; Riyadh/Central Region primary (GASTAT 2024:
18.3 Mt manufacturing waste; Central/Northern ~30% of KSA waste-plastic recycling per
IMARC estimate; Riyadh ~21% of MSW per Trade.gov). Use-case scoring (base weights,
SUMPRODUCT, sensitivities retained): HDPE/PP offcut 4.22 primary; aluminum 3.98
contingency; OCC 3.99 second contingency; date pits 2.78 watchlist. **Primary use case:
computational assessment of clean source-separated post-industrial HDPE/PP offcut lots
against buyer-defined non-food specs, Riyadh/Central corridor, per-accepted-shipment
fee. Infrastructure segment: the verification/qualification layer adjacent to
MWAN-licensed handlers — CRR does not collect/transport/trade/process.** ICP: supplier =
Riyadh/Sudair converter with recurring clean offcut; buyer = manufacturer with approved
non-food application and procurement+QA needing spec-fit confidence.

## §15 Knowledge and reality (Checkpoints 16–20)

Minimum honest lot knowledge = buyer's own spec + provenance + mass/form/contamination
limits; engine already refuses to rank on mandatory UNKNOWNs. All 7 MD008-G draft
sources re-validated 2026-12-10 — none supports lot-specific claims; **all remain
DRAFT / NOT ADMITTED**; narrow admission proposal recorded but NOT ADMITTED (MD009 §9
requires separate decision package + independent technical expertise). 8 regulatory
questions listed for Saudi counsel — **no legal conclusions drawn**. MD009-H
data-handling protocol adopted (public lawful info only; synthetic/authorized data only;
no external AI; no training on customer data; no cross-customer aggregation; no
credentials/private records in commits).

## §16 Customer-discovery preparation (Checkpoints 21–26) — prepared, NOT sent

38 target organizations in groups A–D from public directories only (A: 12 Riyadh/Sudair
converters incl. SPF, Al-Sharq/Takween, Al Odan, NPF, ARNON, M.T. Plast, GIIC, Alwashim;
B: ~10 secondary-polymer buyers incl. Neproplast; C: ~8 licensed handlers incl. SIRC;
D: ~8 ecosystem incl. MWAN, GASTAT). 20 interview questions drafted. 6 message types
drafted under §11 rules (no impersonation, no misrepresentation, no savings/performance/
compliance promises, no agreements). **No outreach occurred; no org is a customer.**
E0–E7 register: E0 done (synthetic); E1/E2 blocked (publication/PG); E3–E7 blocked (no
approval/participants/counsel/paid events).

## §17 Track A experiments (Checkpoints 27–33) — all BLOCKED, protocols prepared

A1 historical replay (needs authorized data — none), A2 shadow assessment (needs
cooperating buyer — none), A3 independent API evaluation (needs publication + independent
evaluator — none; internal client/tests are not independent). Pre-registered protocol
sketches stored in `04_TRACKS_AND_MODELS.md`. Per §65 these are never marked resolved
and are not re-requested.

## §18 Track B discipline (Checkpoints 34–39)

Scorecards report targets vs actuals without redefinition (§56). Internal example client
and internal API calls are explicitly **not market evidence** (§39/§55). Phase-0 unit
economics labelled illustrative.

## §19 Commercial model (Checkpoints 40–44)

Models: A per-assessment fee; B per-accepted-shipment fee (primary, no title/money);
C buyer retainer; D marketplace commission — **rejected** (licensing/liability, Law
Art. 4/26); E data products — deferred. Pricing hypotheses untested (PV-05). Illustrative
contribution (Decimal, Phase 0): base 15 t → SAR 210 (32.3%); downside 7.2 t → −180;
upside 17.91 t → +440. **Founder time is excluded from those numbers and dominates at
low volume.** Scalability 1/5/10/50 clients: per-shipment-only does not clear founder
time even at 5 clients (~SAR 25k/yr contribution); retainer scale (hypothesis SAR
2k–5k/month/buyer, 10–30 buyers → SAR 240k–1.8M/yr) is plausible small-business scale.
Bottom-up sizing ranges: 50–200 addressable Riyadh suppliers, 5–10% penetration →
3–20 suppliers → per-shipment contribution SAR 7.5k–50k/yr (not venture-scale alone).
**All ranges assumption-driven; no measured demand (PV-01 open); no unicorn valuations.**

## §20 Product gaps and trust (Checkpoints 45–52)

Gap register (evidence-only): no scan continuation (disclosed), no price discovery, no
CoA/lot documents, no multi-tenant SaaS, PG assurance pending, catalogue unusable by
design, Arabic UI unknown, no MWAN e-tracking integration. Engineering stop rule applied:
no evidence → **zero engineering additions in MVP-9**. Trust asset = never
overclaiming (FORBIDDEN_CLAIMS enforced; bounded scan disclosed). Data rights per
MD009-H; tenant isolation deny-by-default already in engine. Generalization: measurable
only on authorized datasets (all blocked) — no generalization claim made. §13 boundaries
remain authoritative regardless of customer interest.

## §21 Scorecards E0–E7 (Checkpoints 53–56)

E0 synthetic receipts — DONE (verified at 52a95c7). E1 publication+CI — BLOCKED (401;
package prepared). E2 PG suite — BLOCKED locally (CI job defined, not run). E3 12
interviews — 0, BLOCKED (no outreach approval). E4 samples/specs — 0, BLOCKED. E5 route
quotes — 0, BLOCKED. E6 counsel — not obtained, BLOCKED. E7 paid shipment + 2 repeats —
0, BLOCKED. **Commercial validation therefore NOT established.** Targets not redefined;
blockers named.

## §22 Strategic verdict (Checkpoints 57–60)

State A (paid pilot) — not available (no PV evidence). **State B (preparation only) —
the evidence-supported state; recommended.** State C (re-scope) — available later via
E3 evidence (alternates: aluminum, OCC, GCC/India). State D (stop) — always available;
negative result acceptable. Defensibility: holds only in the narrow
verification/assessment niche; a generic-exchange posture would collide with the
state-backed national platform and marketplace commoditization.

## §23 Execution-rule compliance (§75–78)

Engineering stop rule applied before every proposed addition (result: none added beyond
the one confirmed defect fix). No blocked external dependency marked resolved (§65/§76);
no repeated requests. No confidential customer info, credentials, or private interview
records committed (§83). Branch `research/mvp-09-market-validation` used; P00–P22 not
silently replaced. Deferred list (§79) honored: no Jev integration, external AI, agents,
multi-hop routing, marketplaces, cross-tenant features, payments, K8s/microservices,
blockchain, or public deployment.

## §24 What was NOT done (and why)

No outreach (§11), no payments/agreements, no physical or production activity (§13), no
publication or CI claims (401), no PG results (blocked, not fabricated, §16), no new
search infrastructure (§18), no manufactured scores or unicorn sizing (§26/§44), no
commercial-validation claim, no MVP-10 started automatically.

## §25 Conclusion

The infrastructure is real, tested (synthetic scope) and honestly limited; the market
hypothesis is coherent and provisionally selected, but **every commercial claim is
currently unsupported by primary evidence**. The correct posture is preparation plus
hard evidence gates — not enthusiasm, and not abandonment.

---

## §86 Founder decision packages

- **DP-1 (acceptance record):** confirm MD009-A as recorded (MVP-8 accepted at
  `52a95c7…`, synthetic scope; 27 skips ≠ passes; GOV-008-SF-01 expired; Directive 008
  closed with open items publication + PG assurance). *Recommendation: confirm.*
- **DP-2 (publication):** when write access exists, execute `MD009_INTEGRATION_PACKAGE.md`
  (PR to main; CI incl. postgres job becomes the PG evidence; record merge SHA + run
  IDs). *Recommendation: approve procedure now, execute when access exists.*
- **DP-3 (outreach):** authorize or decline the 20-question interview plan and 6 message
  types for groups A–D (38 public orgs). Until authorized: NOT SENT. *Recommendation:
  a small bounded authorization (e.g., 12 interviews, 6 buyers + 6 suppliers) is the
  single highest-value next action — it unblocks E3 and PV-01.*
- **DP-4 (knowledge):** keep MD008-G NOT ADMITTED; if ever to be activated, requires the
  §9 package + named independent technical expertise. *Recommendation: keep NOT
  ADMITTED.*
- **DP-5 (commercial model):** endorse model B (per-accepted-shipment) + C (retainer)
  as testable hypotheses only; reject D; defer E. *Recommendation: endorse as
  hypotheses, no pricing commitment.*
- **DP-6 (legal):** commission Saudi counsel on the 8 regulatory questions (PV-04)
  before any pilot. *Recommendation: authorize counsel spend when DP-3 is authorized.*
- **DP-7 (verdict state):** select State B (preparation only) now. *Recommendation:
  State B.*

## §87 Smallest next-assignment recommendation

**Smallest next assignment:** a bounded, founder-authorized discovery sprint —
(1) execute DP-2 when GitHub write access exists (publication + CI/PG evidence, closes
E1/E2); (2) authorize DP-3 with a fixed cap (12 interviews via the prepared
questions/messages); (3) commission DP-6 counsel review in parallel; (4) only if E3
yields ≥6 buyer + ≥6 supplier confirmations with price evidence, propose PV-02/PV-03
(sample + route-quote validation), and only after PV-06 (paid shipment + 2 paid repeats
or expressly approved alternative) consider any commercial claim. **Do not start
MVP-10 or any engineering expansion automatically;** the engineering stop rule stands
before every addition. If DP-3 is declined, the honest recorded outcome is **State D
input: insufficient evidence to commercialize — stop or hold**, which the directive
explicitly accepts as a valid result.
