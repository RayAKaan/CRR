# MD010 §19 — handoff to the separate commercial workstream

**Engineering/commercial separation recorded per founder decision (MD010 §1).** This
workspace's agent builds the product; the separate agentic workspace runs discovery,
outreach and experiments. Evidence may flow back as product requirements; they are
triaged in the shared gap register and are **not** auto-implemented.

## Current product capabilities (verified 2026-12-10, branch feat/mvp-10-core-product)

- Resource-first and demand-first opportunity assessment over one shared evaluation
  path: `POST /v1/assessments/resource`, `POST /v1/assessments/demand`.
- New: hypothetical scenario assessment `POST /v1/assessments/scenario` (explicit
  overrides, non-mutating, clearly marked, no authorization).
- Direct + single-transformation routes; exact Decimal/Fraction arithmetic; quantity
  conservation; reservations reduce availability exactly.
- Economics: BUYER delivered cost / SUPPLIER net recovery (defect fixed this milestone);
  COMPARABLE/PARTIAL/UNKNOWN/INCOMPARABLE/NOT_APPLICABLE; PARTIAL & UNKNOWN never ranked;
  omitted applicable costs disclosed, never zero.
- Blockers with categories, quantified shortfalls and remediation hints.
- Bounded, disclosed scanning (available vs scanned, truncated flag) — never claim
  exhaustiveness; never claim an undiscovered opportunity does not exist.
- Provenance: contract version, unit-registry version, knowledge revision, subject
  versions, evaluated routes, limits.
- Workspace (synthetic, demo auth): intake, datasets A–H, run pages, blockers,
  JSON/CSV export. API contracts in `contracts/` + OpenAPI; stdlib example client.

## Actual limitations (must be stated to any prospect)

- Synthetic/demo maturity: no public deployment, no production readiness, no real-world
  qualification, no regulatory approval, no commercial validation.
- Single transport leg; value-level quality matching not modeled (required-key presence
  only); deeper physical/safety properties are label-based.
- Bounded scan (default 50/50/500); multi-hop transformation chains not implemented;
  PROCESSOR economics perspective not implemented.
- Material knowledge: synthetic fixtures only; MD008-G NOT ADMITTED; catalogue API
  disabled. Never present label compatibility as material qualification.
- Security limitations: Content-Length-only body cap; process-local rate limiter;
  SameSite=Lax CSRF mitigation (no token).
- PG assurance outstanding (27 gated tests; CI postgres job pending publication).

## Demonstration instructions (synthetic)

```bash
uv sync --locked --extra dev
CRR_DATABASE_URL=sqlite:////tmp/demo.db uv run python scripts/demo_seed.py   # fresh file only
uv run python scripts/demo_run.py                                             # 12-step journey
# or serve: uv run uvicorn crr.api:app ... then examples/assessment_client.py
```

## Existing market research (do not repeat)

`docs/research/md009/01–05` + `docs/research/phase-00/`: provisional selection = Saudi
Arabia, Riyadh/Central corridor, clean HDPE/PP offcut vs buyer-defined non-food specs;
contingencies aluminum/OCC; 38 researched orgs; 20 interview questions; 6 message types
(NOT sent — outreach needs founder approval + a communication channel); competitor
refresh 2026-12-10; E0–E7 evidence register (E1–E7 blocked).

## Unresolved commercial hypotheses

Industrial value (untested), willingness to pay (untested), repeat usage (untested),
infrastructure/API adoption (untested), economic viability (hypothetical only: per-shipment
contribution does not cover founder time at low volume; retainer scale is the candidate).

## Data / knowledge / legal boundaries for the commercial agent

- No confidential customer data until the MD009-H protocol conditions are met; synthetic
  only; no external AI providers; no cross-customer aggregation; never commit customer
  data, credentials or private interview records to the repo.
- Knowledge stays NOT ADMITTED; admission needs its own decision package + independent
  technical expertise.
- Legal: 8+ Saudi questions prepared for counsel (MD009 doc); no legal conclusions;
  no binding agreements/payments/physical operations without authorization.

## Product gap register (shared; engineering side)

| Gap | Source | Status |
|---|---|---|
| Multi-hop routing | architecture audit | deferred pending DP-MD010-1 |
| PROCESSOR perspective | audit | deferred pending DP-MD010-2 |
| Scan continuation | MD009 CP04 | deferred — no customer evidence |
| Value-level quality matching | audit | gated on knowledge admission |
| Multi-leg logistics | economics limitation | deferred |
| Lot CoA/document attachment | MD009 gap register | no customer evidence yet |
| Arabic UI | MD009 | no customer evidence yet |
