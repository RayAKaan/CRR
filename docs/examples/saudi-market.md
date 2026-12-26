# Phase 7 • Saudi market research

This development view helps a sourcing team decide what to check next. It makes no
sales, qualification, supplier, geographic proximity or savings claim. It is a
product increment on the integrated development branch. It grants no operating,
publication beyond this PR, data collection or outreach authority.

## Walkthrough

1. Run `uv run --locked --extra dev python -m scripts.recipient_demo`. Open
   [login](http://127.0.0.1:8396/workspace/login) and use the temporary operator key.
   Open **Explore resources and uses → Saudi market research** or
   [start with a carbon requirement](http://127.0.0.1:8396/workspace/market?need=demo-application-agriculture&activity=10&q=dates).
2. Check the material evidence. Date seeds warrant investigation in this fictional
   trial. Olive pruning chips need a moisture reading. Select **Investigate dates**.
   Search for تمور or dates. Review the 54 name clues by licence. Each reference
   points to the public source page. Verify the actual process and whether the site
   already uses its pits. Do not assume it supplies the example material.
3. Open the demand profile. Local advice is optional through the existing scoped
   Jev workflow. Only the synthetic profile title goes to the advisor. A disabled
   model leaves manual review intact. No public licence, query or company is sent.
   The deterministic fallback classifies. It cannot perform Laya inverse discovery.
   [Profile checks](resource-workspace.md) and [economic terms](opportunity-planner.md)
   remain separate. Historical prices never populate a quote.
4. Choose **17 Paper**, clear any trade override and review 470710. Change cost
   from 300 to 700 SAR/t. Compare the 2025 margin before and after. Switch to
   **24 Basic metals** and see how the 2022 signal reversed. Expand the replay
   to inspect all selections, including unavailable follow-ups.
5. Switch regions. Only the water study changes. A company location cannot be
   inferred from this directory. Print the page for review after expanding the
   relevant decisions. The inputs are research filters, never private records.

Authenticated GET `/v1/saudi-market` accepts the same filters as `/workspace/market`.
Both require knowledge read access in the configured development tenant. The API
returns exact monetary strings. Parameters include activity (10–33 or the letter
codes in the use map, E2 for waste services), region, six-digit hs override, whole
SAR/t cost (0–1,000,000), need (fictional application ID), q and offset (ten rows).
The research response carries authorization NONE. No database writes, migration,
external fetch, live supplier feed or operational action is part of this lookup.

## Source register and reproduction

Snapshot dated 26 December 2026. The four JSON files under `src/crr/data` are
the frozen runtime inputs. They are sufficient to run the analysis offline.

| File | Scope and interpretation |
|---|---|
| saudi_directory.json | [SFDA manufacturer listing](https://www.sfda.gov.sa/en/licensed-establishments-list?licenseType=Manufacturer&pg=236&typeSector=) and [food filter](https://www.sfda.gov.sa/en/licensed-establishments-list?licenseType=Manufacturer&pg=169&typeSector=Food). Sample of 1,708 rows from overlapping pages, 1,218 distinct licences, one retained reference for each of 1,183 distinct registration strings. 1,120 food, 42 feed, 21 drug. 338 name-based process clues, 845 unclassified. Licence, sector, clue, series and zero-based page only. Names and registration numbers excluded. Listing order and status can change. A registration can span several sites. Verify current status and reuse rights before wider distribution. |
| saudi_trade.json | [World Bank WITS / UN Comtrade](https://wits.worldbank.org/trade/comtrade/en/country/SAU/year/2025/tradeflow/Imports/partner/ALL/product/470710), HS 1988/92, Saudi reporter, world partner. 96 selected codes in 19 families × four years, 430 positive flow values (359 country pages and 71 Saudi rows in worldwide tables). Arrays contain code, year, family, import, export and hold. Each flow stores thousands of USD, kg when known and source view. Every flow URL is reconstructed in the API. Missing means unverified. Values are national unit averages, subject to revisions, grade mix, freight asymmetry and reporting lag. |
| saudi_uses.json | Analyst hypotheses for 24 manufacturing divisions and 12 other activities. The links are prompts for investigation. Related HS codes do not establish a material classification, legal pathway or physical match. |
| saudi_regions.json | [MEWA statistical book, 2024 water table](https://www.mewa.gov.sa/ar/InformationCenter/Researchs/Reports/GeneralReports/TheStatisticalBook.pdf#page=55). Region, treated m³, reused m³. The 13 reuse rows sum to 554,097,928 m³, one below the published national total. Do not monetize the difference. |

For a refresh only, `python scripts/compile_saudi_market.py INPUT OUTPUT` reads
local research captures. Use a clean destination. Supply `s7/*.json` arrays of
[name, registration, sector, licence, page URL] and the historical study's
`pack/{saudi-trade.json,activity-map.csv,water-2024.csv}`. The compiler retains
the last row per registration in sorted filename and source row order. This is
a reproducible representative reference, without a claim of recency. The first
matching title rule wins. Do not commit raw captures. Reconcile changed record
counts, URLs, classifications, hard-coded UI labels and tests before replacement.

## What actually held up?

The model converts thousands of USD to SAR/t at 3.75 SAR/USD, rounding each
unit value half up to 0.01. Exclude held codes and disputed or incomplete pairs.
Of 107 comparable code-years, 46 have at least 1,000 t each way. Seven clear
the default joint margin at the time. That is a retrospective screen.

For each of the 36 deep observations in 2022–24, decide using that row alone.
Score one input tonne against the next year's eligible margin at 90% yield,
12% discount and 300 SAR/t extra cost. Missing follow-ups carry no score.

| Decision rule | Selected | Scored | Positive | Negative | Sum on scored tonnes (SAR) |
|---|---:|---:|---:|---:|---:|
| Keep incumbent | 0 | 0 | 0 | 0 | 0 by definition |
| Import unit value above export | 21 | 15 | 3 | 12 | −18,176.351040 |
| Positive joint margin | 5 | 2 | 1 | 1 | −1,044.071440 |
| Positive even at 80% yield, 25% discount and 450 SAR/t | 2 | 0 | 0 | 0 | Unknown |

Paper gained 370.798240 on this proxy and aluminium lost 1,414.869680.
The other three net selections lack adequate follow-up. The samples differ.
There are no publication vintages, unseen independent holdout, actual quotes,
matched grades or executed switches here. No rule has established superiority.
Fresh evidence from both parties is essential before any change.

## Matched commercial evaluation

Run `uv run --locked --extra dev python -m scripts.market_benchmark docs/examples/market-benchmark.csv`.
The CSV is an arithmetic example with invented outcomes. Compare equal input
tonnes for each case against deterministic CRR. Record total SAR changes versus
incumbent from each perspective, incremental review or service cost once and
elapsed analyst minutes. Internal transfers cancel. A positive arm-minus-CRR
number favors the comparator. Investigate every participant loss. Keep and
abstain can incur costs but cannot claim gains. Absent comparisons remain missing.

Freeze lot, information cutoff, route pool, operator time limit, independent
review rubric and solver revisions before showing outcomes. Randomize case order.
Use an unchanged incumbent, manual procurement, nearest compatible route,
spreadsheet, an authorized competitor run, CRR and CRR with advisory help.
Blind the reviewer to arm. Keep rejected cases and record why. Use separate
future dates and sites for validation. For AI, pin model revision and prompt,
measure additional valid paths, unsafe suggestions, review time and net change
after costs. No model can override grade, safety, expiry or permission checks.
Do not count the fallback as an AI run. The scorer accepts synthetic IDs only.
No competitor, human, Laya or commercial outcome is implied by the sample.

See [customer discovery](saudi-discovery.md) for the external gates.
