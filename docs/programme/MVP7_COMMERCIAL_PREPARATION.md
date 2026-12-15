# MVP-7 commercial validation preparation (preparation only — no outreach)

Prepared under Master Directive 007, Checkpoint 15. **No organization has been contacted, no data collected, no commitment made.** Founder authorization is required before any outreach (Gate B remains open).

## Track A — industrial value hypothesis

*Can CRR discover economically meaningful resource opportunities better or more efficiently than current methods?*

Experiment: run permissioned real cases (one HDPE offcut supply case, one aluminum scrap demand case) through `/v1/assessments/*`, compare the discovered feasible ranked set and blocker list against the customer's current manual sourcing result (cost, time, alternatives found). Success signal: at least one economically meaningful opportunity the customer did not already know, with credible baseline economics, or a measurably faster/shorter search with equal outcomes.

## Track B — infrastructure value hypothesis

*Would another business integrate and repeatedly pay for CRR's computational capabilities?*

Experiment: one independent consumer (e.g., an industrial marketplace, ERP add-on or consultancy tool) integrates `POST /v1/assessments/demand` against the documented contract in [CRR_ASSESSMENT_CONTRACT.md](../CRR_ASSESSMENT_CONTRACT.md) using only the docs + OpenAPI; measure integration effort, correctness on reference cases, and willingness to pay for recurring assessment usage.

## Candidate segments and decision-maker roles (to validate, not assert)

- HDPE/PP film and rigid packaging producers near Riyadh/Jeddah (EHS/production managers; offcut disposition decisions).
- Aluminum scrap sorters and remelters in Saudi industrial cities (operations/sales; scrap sourcing and quality).
- Processors with underutilized capacity (extrusion, remelting) — capability owners.
- Procurement teams of converters/packagers (buyers with grade specs and target prices).
- Industrial parks and zone operators (network-level visibility).

## Prioritized customer problems (hypotheses from Phase 0 desktop research, unvalidated)

1. Trapped working capital in offcut/by-product inventory with unknown alternative uses.
2. Expensive or unreliable prime-material sourcing with unqualified alternative supply.
3. Underutilized processing capacity invisible to compatible material sources.
4. Fragmented quality/grade knowledge causing rejected loads and rework.

## Minimum data required for an assessment

Resource identity, material/state type, exact quantity + unit, location, availability window, quality attributes present/absent; demand required state, quantity bounds, timing, location, price ceiling, required certifications/keys. Permissions: written consent, tenant scoping, confidentiality terms, retention/deletion terms.

## Interview question skeleton

Current sourcing/disposition process; volumes, frequency, grades; rejected loads and why; cost baseline (delivered cost per unit); systems used (ERP/marketplaces/WhatsApp brokers); willingness to trial a computational assessment; data they can share under NDA; willingness to pay for assessments or API usage.

## Baseline economic comparison method

Delivered cost per accepted output unit, ex recoverable tax where applicable, including material, processing, transport, testing/handling; same currency, same quantity basis, same time assumptions; documented assumptions per assessment (the engine discloses omissions).

## Willingness-to-pay experiments (later, authorized only)

- Paid single assessment report (fixed fee) vs free pilot — conversion and perceived value.
- Subscription for recurring assessments/API calls — retention after first paid period.
- Outcome-based fee only after independently attributable value — separate approval and legal review required.

## Integration interview questions (Track B)

What internal tool would consume opportunity assessment? What contract stability/versioning is required? What data residency/privacy constraints apply (Saudi PDPL)? What latency and volume? What would make them pay recurringly vs build in-house?

## Guardrails

Keep Saudi Arabia, HDPE and aluminum as candidates, not immutable choices. Reassess entry scope on recurring supply, demand, accessibility, data, transport economics, qualification requirements, willingness to pay, repeatability, contribution economics and learning value. No physical pilot without Gate C and independent operational authorization. No legal/Sharia compliance claims without qualified review.
