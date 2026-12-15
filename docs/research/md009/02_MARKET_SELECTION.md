# MD009 Part V — Market selection (checkpoints 12–15)

Method: reuse the Phase-0 scoring structure (20 weighted factors, 1–5 desk ratings,
SUMPRODUCT/sum-of-weights, scenario weights read from the CSV), refresh with 2026-12-10
public evidence, and run sensitivity. **All ratings remain desk hypotheses, not measured
demand** (§26/§44: no manufactured scores; weights disclosed; sensitivity shown).

## Checkpoint 12 — Geography (Saudi Arabia; Riyadh/Central Region primary, provisional)

- GASTAT Waste Accounts 2024 (pub. 2025-12-30): 135.1 Mt total waste; manufacturing 18.3 Mt;
  industrial sector 26.7 Mt; plastics 5.8% of total (~7.84 Mt). Source: stats.gov.sa news.
- Central/Northern Region ~30% of KSA waste-plastic recycling market (IMARC, 2026-06-08,
  market-research estimate — low authority); Riyadh ~21% of MSW (Trade.gov). Industrial
  corridors: Riyadh 2nd Industrial City, Sudair Industrial City (GIIC, Alwashim 20,000 m²
  recycling factory per Ken Research).
- **Provisional**: Saudi Arabia remains the working geography from Phase 0; India
  (Bengaluru base) and GCC are alternates but no primary evidence supports switching.
  Geography is provisional because no paid-repeat or interview evidence exists in *any*
  geography.

## Checkpoint 13 — Use-case scoring (refreshed 2026-12-10)

Scores 1–5 (5 = most favorable for a capital-light, software-first launch), weights as
Phase 0 base (availability 5, recurrence 6, buyer_demand 9, transaction_value 5,
gross_margin 7, transport 9, concentration 5, standardization 5, quality 4, processing 4,
regulatory 6, safety 3, accessibility 5, headroom 4, speed 4, verification 4, repeat 6,
capital 3, scalability 3, architecture 3; sum 122).

| Use case | Weighted score (desk) | 2026-12-10 evidence refresh | Sensitivity |
|---|---|---|---|
| Clean source-separated HDPE/PP offcut, Riyadh converters → non-food reuse | **4.22 (Phase 0), reaffirmed** | Large plastics pool (5.8% of 135.1 Mt), Riyadh converter base confirmed (SPF, Al-Sharq/Takween, NPF, Al Odan, M.T. Plast, ARNON — public directories), recyclers present (Alwashim) | Reduce buyer_demand & transport by 1 each → margin over aluminum/OCC shrinks to ~0.04–0.18 (Phase 0 sensitivity stands) |
| Sorted aluminum alloy scrap | 3.98 | ScrapTrade verified-buyer network + OxCira metal listings show active metal trade; higher value/t but more competition | Freight-weighted scenario: 4.14 vs plastics 4.15 (near tie) |
| Baled OCC/cardboard | 3.99 | Standardized, but low margin and WasteTrade/ScrapTrade already cover paper | Quality/verification scenario: leads 4.28 vs 4.17 |
| Date pits (Al-Qassim) | 2.78 | GASTAT agri stats: 1.923 Mt national, ~584 kt Al-Qassim (2024); still no signed offtake | Watchlist only |
| Mixed post-consumer plastics | not scored | 7 Mt/yr plastic waste per IMARC/Ken (market estimates); municipal streams are municipality-contracted and MWAN-platform-bound | Excluded: lowest control, highest compliance burden |
| E-waste / batteries | not scored | EPR-listed streams; high liability, specialized licensed handlers | Excluded at this stage |

## Checkpoint 14 — Primary / contingency use case and infrastructure segment

- **Primary use case (provisional):** computational assessment of *clean, source-separated
  post-industrial plastic offcut lots* (HDPE/PP first) against buyer-defined specs for
  approved non-food applications, in the **Riyadh/Central Region industrial corridor**,
  delivered as a per-assessment / per-accepted-shipment service fee. Buyer recruits first
  (repeat buyer before volume), one named alternative supplier + buyer-side fallback.
- **Contingency use case:** sorted aluminum alloy lane (if access + fees demonstrated);
  baled OCC as second contingency; date pits watchlist only.
- **Infrastructure segment:** the *verification/qualification layer between waste generators
  and MWAN-licensed handlers/processors* — CRR does not collect, transport, trade, or
  process; it assesses lots against buyer specs and discloses its own limits. This keeps
  CRR adjacent to, not inside, licensed activities (counsel to confirm role classification).

## Checkpoint 15 — Ideal customer profile (hypothesis, unvalidated)

- **Supplier side:** Riyadh/Sudair plastics converter (injection/blow/extrusion) with
  recurring clean HDPE/PP offcut (crates, purgings, off-spec runs), 1–15 t/month, no
  dedicated sales staff for scrap, pays disposal or stores it; motivated by net price +
  compliance records; CR number + MWAN-licensed waste handler relationship.
- **Buyer side:** manufacturer with an approved non-food application (crates, pallets,
  pipes, construction profiles) buying regrind today via brokers at opaque prices;
  procurement + QA staff who need spec-fit confidence and audit records; willingness to pay
  a fee per accepted shipment because it reduces QA rejection risk and sourcing time.
- **Disqualifiers:** food-contact/medical applications; hazardous-classified streams;
  buyers demanding savings guarantees; any party asking CRR to take title/transport waste.
