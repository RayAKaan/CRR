# Master Directive 007 — bounded MVP-7 development governance and MVP mapping

**Issued by the sole founder on 2026-12-10.** Recorded under [DECISIONS.md](DECISIONS.md#md007--master-directive-007--mvp-7-bounded-development-decisions) (MD007-A…H). Base repository: `2a782b1ac4b81b076b277e165e7bbfd5af172ba8`. Implementation branch: `feat/mvp-07-opportunity-engine`.

## 1. MVP milestone mapping (non-destructive)

The original P00–P22 roadmap in [ROADMAP.md](ROADMAP.md) is preserved unchanged as the long-term programme. MVP milestones are **delivery groupings**, not renumbered phases:

| MVP milestone | Delivery content | Maps to original programme phases |
|---|---|---|
| MVP-7 — Computational core | Read-only Resource Opportunity Engine: single-tenant resource-first and demand-first discovery, scoped availability, deterministic direct + single-transformation feasibility, delivered-economic comparison, blocker reporting, provenance, minimal API, benchmarks | P10 (bounded route discovery), P11 (feasible-set economics/ranking), P08-minimal (two synthetic material families), P05/P06 reuse only |
| MVP-8 — Product and technical proof | Minimal web/API proof, developer docs, example datasets, independent consumer example, real material-knowledge admission decision | P13-thin, P17-minimal, P08 real admission |
| MVP-9 — Market and business validation | Customer discovery, permissioned data, paid computational assessments, Track A (industrial value) and Track B (infrastructure value) evidence | P15/P16 adapted to computational services; Gates B/D/E evidence; any physical pilot still requires Gate C |

## 2. MD007-B — bounded solo-founder development arrangement (GOV-007-SF-01)

GOV-006-SF-01 expired at Phase 6 founder acceptance (Decision F) and is **not** extended. For MVP-7 only, the founder permits:

- local development on a scoped branch;
- synthetic and disposable test environments;
- implementation of the explicitly approved additive contracts (MD007-D…G);
- agent self-review with reproducible engineering evidence;
- subsequent founder development acceptance of the tested result.

This arrangement does **not** substitute for independent architectural review where required, legal review, safety review, privacy review, independent verification, production approval, or physical operational authorization. The execution agent must never describe its own review as independent validation. A passing self-check, CI or AI-generated record confers no acceptance. The arrangement expires at MVP-7 founder acceptance, explicit withdrawal, or replacement by a new governance arrangement. Founder acceptance covers development scope only.

## 3. MVP-7 hard boundaries (from MD007-C…H)

- Single assessment tenant; no cross-tenant discovery, disclosure, marketplace or new cross-organization grants (P3-N03 held).
- Read-only assessment service; additive contracts only; existing v1 behavior unchanged.
- Availability = current ResourceState quantity minus active unexpired reservations, exact units, time-stamped observation; no allocation mutation, no reservation during discovery.
- Economics: explicit assumptions, one perspective per query mode, exact money, disclosed omissions; unknown ≠ zero; hypothetical ≠ quotation.
- Synthetic HDPE/aluminum knowledge fixtures are technical validation scopes, not verified industrial facts; no production catalogue promotion.
- No commercial binding, offers, agreements, reservations, transactions, payments, dispatch, execution, ownership change or verified real-world outcome. P3-N01/N03/N05 held; P3-N04 limited to its synthetic scope.
