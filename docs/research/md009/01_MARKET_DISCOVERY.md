# MD009 Part IV — Market discovery (checkpoints 06–11)

All external facts below were retrieved 2026-12-10 from lawful public pages; URL, date and
limitation recorded per §31. No outreach, no scraping of private systems, no fabricated
relationships; no organization is represented as a customer.

## Checkpoint 06 — Phase 0 recovery (status)

Recovered tree: `docs/research/phase-00/` (20 Markdown + 9 CSV, 29 files) + reconciliation
notes at `docs/research/phase-00-reconciliation.md` + `docs/research/primary-validation-register.md`
(PV-01…PV-08, all **Open**). Provenance: supplied by the founder's private recovery copy on
2026-12-08; the richer A–K originals and original matrix detail were **not** recoverable —
the 29 files are condensed reconstructions and are treated as such. Key retained results:
vertical scoring (base: rigid HDPE/PP 4.22, OCC 3.99, aluminum 3.98, date pits 2.78; OCC leads
quality/verification scenario 4.28 vs 4.17; freight scenario nearly ties plastics/aluminum
4.15 vs 4.14), model cells recomputed with Decimal arithmetic, unit-economics scenario
(base 15 t: buyer gain SAR 2,106.90 / CRR contribution SAR 210; downside negative). All are
**desk hypotheses / planning sensitivities**, not measured demand. The 78-row evidence
register carries 47 inherited VERIFIED FACT, 30 SOURCE-REPORTED CLAIM, 1 ESTIMATE labels;
only 10 claim IDs (B01, B02, B07, B08, E01/E02, F01, J01/J02, J11) received independent
claim-level review. PV-01…PV-08 remain open — **no primary validation exists**.

## Checkpoint 07 — "Broken industry" inventory (A–F)

| # | Brokenness | Evidence (2026-12-10) | Implication for CRR |
|---|---|---|---|
| A | Information asymmetry / price opacity in industrial scrap | OxCira (oxcira.sa, CR 7050800874, founded 2025, unfunded per Tracxn 2026-08-29) lists live deals/auctions in Arabic with "inspection in coordination" — pricing not public; Scrapo advertises 20 Mt listed but negotiated privately | A transparent, disclosed-price/assessment layer is a plausible differentiator; marketplaces exist but price discovery is opaque |
| B | Trust / counterparty verification burden | WasteTrade rebuilt platform 2026-08-05 around Digital Product Passport + automated DIWASS; ScrapTrade advertises KYB + escrow; ScrapoSure optional inspections | Compliance-managed trading is table stakes, not a moat; CRR must not claim verification it cannot perform |
| C | Fragmented logistics / backhaul economics | GASTAT Waste Accounts 2024 (published 2025-12-30): 135.1 Mt total waste, 18.3 Mt manufacturing, plastics 5.8% (~7.84 Mt); industrial sector waste 26.7 Mt; Riyadh ~21% of MSW (Trade.gov via Mordor) | Large physical pool exists; accessible, source-separated, grade-pure tonnage is the scarce layer |
| D | Regulatory compliance cost (licensing, EPR, manifests) | Waste Management Law RD M/3 (2021, in force): Art. 4 licensing by MWAN for any waste activity; Art. 11 producer duties incl. source separation; Art. 14 EPR for producers/importers; penalties up to 10y/SAR 30M (Art. 29). Implementing Regulation (2022): EPR products incl. single-use plastics, packaging, batteries, tyres, e-waste, ELV, used oils | Any CRR role touching collection/transport/trading of waste may itself need MWAN licensing — a hard gate, counsel-dependent; software-only roles must be designed to stay clear of licensed activities |
| E | National digital platform crowding out generic exchange | MWAN National Digital Waste Management Platform at RFQ stage (7 business applications, 37 components, 11-year PPP; SPA 2026: 9 consortium + 6 standalone qualifiers; ~10,000 t/day waste in EP municipality) | A generic "national marketplace" positioning is pre-empted; niche (buyer-defined qualification, same-grade delivered cost, exception resolution) is the remaining space |
| F | Concentration of processing capacity | SIRC targeting 35 Mt/yr by 2035 across 65+ cities; MVW Lechtenberg JV 3 Mt/yr MSW; only ~16 listed plastic recycling plants (ENF directory via Ken Research) | Processing capacity is consolidating with state-linked players; CRR should not compete on processing |

## Checkpoint 08 — Industrial decision inventory

Recurring decisions in target industries (Riyadh/Central Region plastics converting,
metal fabrication, packaging): (1) how to dispose of clean offcut at best net price;
(2) whether a secondary-grade lot meets spec for a given non-food application; (3) whether to
trust an unfamiliar counterparty/lot; (4) freight/backhaul arrangement; (5) waste-law
compliance (licensing, manifests, EPR fees) and records for audit; (6) working-capital cost
of holding unsold scrap; (7) ESG/reporting obligations (GASTAT SEEA-based accounts, ESG
disclosure). CRR's assessment engine addresses (2) and partially (3)/(5) — it does not
address (1) price discovery (marketplaces do), (4) logistics, or (6)/(7) directly.

## Checkpoint 09 — Competitor refresh (verified 2026-12-10)

| Vendor | Current offering (public, retrieved 2026-12-10) | Gap CRR could own |
|---|---|---|
| OxCira (KSA, oxcira.sa) | Live marketplace: direct sales, best-offer, auctions; inspection coordinated by OxCira; CR 7050800874; unfunded (Tracxn); IFAT Saudi 2026 exhibitor; aligns messaging with MWAN | Local KSA presence; but opaque pricing, intermediary-heavy |
| Cyrkl (CZ/EU, cyrkl.com) | Europe's largest waste/residuals marketplace; free basic tier (unlimited offers/demands/chat, 14k companies), Pro €99/mo annual; 21,000+ registered entities; consulting (Circular Waste Scan) + ML matching | Verification + consulting layer, not computational assessment of lot-vs-spec fit |
| WasteTrade (UK) | Rebuilt platform 2026-08: 465+ material types, 4,450+ users, counterparty checks, Basel/customs mapping, load verification, secured funds, Digital Product Passport, automated DIWASS | Compliance-managed cross-border trade; not grade-fit assessment |
| Scrapo (US) | Open plastic-scrap exchange, 90k+ businesses/150+ countries, 20 Mt listed, direct negotiation, optional ScrapoSure inspection | Reach; checks optional |
| ScrapTrade (AU, Mobeius) | Global scrap marketplace, 600+ verified traders, 6 regions, free listings, escrow, KYB, reverse buying, benchmark pricing; operates MENA | Verified-buyer network + escrow; metals-heavy |
| Rheaply (US) | Enterprise reuse/asset exchange: 2025 recap 5,636 exchanges, 159,600 items, $28.7M exchanged, 12.7M items available; acquired US BCSD Materials Marketplace (2022, 2,200 partners, 9,200 t diverted); subscription + transaction fees | Internal enterprise reuse, not industrial offcut grade assessment |
| EME / Excess Materials Exchange (NL) | Construction surplus/components reuse; starter €5,500, activation €14,000; digital product passports, AI matching; Schiphol pilot −9.4 t CO2 | C&D components, not manufacturing offcuts |
| Orbio (PT) | EU marketplace for industrial waste + secondary raw materials; mandatory seller compliance verification; optional cargo verification | Verification-gated EU marketplace |
| Ambio (FI/DE) | Sells qualified recycled polymers (rHDPE/rLDPE/rPP/rPVC) with batch history per grade | Grade qualification for sale of recyclate |
| Cirplus (recyclate marketplace) | **Stopped operating 2026-04-01** (Digica) | — (closed platforms are excluded) |
| Procurement/supply-chain vendors | NowPurchase ($17.2M, metal procurement), OfBusiness ($776M, B2B commerce), Zhaogang (steel trading), plus enterprise suites (SAP Ariba/Coupa-class) cover indirect-material sourcing | Procurement-side, not waste-side, qualification |
| National platform (MWAN RFQ) | 11-yr PPP, 7 apps/37 components, marketplace + e-tracking + reporting + smart contracts | State-backed generic exchange |

**Conclusion:** no listed vendor offers a disclosed, auditable, computational
lot-vs-demand assessment with bounded-scan disclosure and no-fabrication guarantees.
Marketplaces handle discovery/payment; CRR's differentiated surface is *verifiable
assessment*, provided it stays honest about limits (Checkpoint 04).

## Checkpoint 10 — D1–D6 differentiation hypotheses

- **D1** — Buyer-defined qualification: the buyer's spec, not a generic grade label, is the
  unit of matching (engine already implements demand-side criteria).
- **D2** — Same-grade delivered cost comparison incl. freight + risk (engine computes
  economics; marketplaces show list prices only).
- **D3** — Exception resolution with disclosed provenance (records_available vs scanned,
  PARTIAL never ranked, mandatory_unknowns block ranking — honesty as feature).
- **D4** — Compliance adjacency without performing licensed activities (assessment output
  supports MWAN-licensed counterparties' paperwork; CRR itself does not transport/trade).
- **D5** — Deterministic, reproducible scoring (same inputs → same outputs, seeds recorded;
  benchmark JSON) vs opaque ML matching.
- **D6** — Bounded-scan disclosure prevents overclaiming; useful where buyer trust matters
  more than recall.

## Checkpoint 11 — 15 anti-thesis challenges (each with current answer)

1. "Marketplaces already solve discovery." — They solve listing/payment, not spec-fit
   assessment; and national platform will absorb generic exchange.
2. "GASTAT 18.3 Mt manufacturing waste means huge supply." — Total ≠ accessible,
   source-separated, grade-pure, licensed-handled tonnage; subset fractions are assumptions.
3. "OxCira proves a KSA marketplace works." — Provider-reported listings; no evidence of
   fulfilled volume, pricing, or repeat economics; OxCira is intermediary-led.
4. "WasteTrade/ScrapTrade already do verification+payment." — Cross-border scrap trade, not
   domestic industrial offcut grade assessment; compliance ≠ quality fit.
5. "EPR makes producers pay — a natural revenue stream." — EPR fees go to the sector/MWAN
   mechanism, not to CRR; Art. 14 obligation is on producers/importers, not a subsidy to
   software vendors.
6. "SIRC capacity (35 Mt/yr) will absorb all material." — Consolidation increases the value
   of *verified* supply to processors; but also concentrates power — CRR must not rely on
   processor goodwill.
7. "Riyadh is 21% of MSW — concentration is good." — MSW ≠ post-industrial offcut; municipal
   streams are MWAN/municipality-contracted.
8. "AI matching (Cyrkl/EME) makes deterministic scoring obsolete." — ML matching is opaque;
   audit/liability contexts favor disclosed deterministic rules.
9. "Downside scenario shows negative contribution — model is broken." — Downside partial
   load is a stress case, not a base case; it shows unit economics are load-sensitive, which
   is exactly what assessment should surface per-lot.
10. "A single pilot can validate the market." — PV-06 requires one paid shipment + two paid
    repeats or expressly approved alternative; a single synthetic demo (MVP-8) is not
    market evidence (§39/§55).
11. "Saudi date-pit opportunity (584 kt in Al-Qassim) is a big second market." — Watchlist
    only, contingent on signed offtake; no paid buyer evidence.
12. "Benchmark speed (18 ms) proves product-market fit." — Synthetic micro-benchmark; says
    nothing about demand.
13. "CRR can avoid licensing by being 'just software'." — Depends on role; if CRR arranges,
    brokers, or takes title to waste, MWAN licensing may apply (Art. 4). Counsel dependency.
14. "Competitor failure (Cirplus closed) shows the market doesn't work." — Cirplus was
    recyclate trading; closure shows that specific model failed, not the whole space; it
    also warns against pure-exchange models.
15. "The founder can just sell the engine to OxCira/WasteTrade as a feature." — Possible
    exit path, but requires their interest + evidence of value; no outreach authorized (§11).

**Anti-thesis verdict:** the strongest surviving hypothesis is narrow: *verifiable,
disclosed-limits lot assessment for buyer-defined specs in KSA industrial corridors*, sold
as a service fee per assessed/accepted shipment — not a marketplace, not compliance
infrastructure, not processing.
