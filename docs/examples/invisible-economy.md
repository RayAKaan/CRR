# CRR · From one load to an industrial network

Run `uv run --locked --extra dev python -m scripts.recipient_demo --keep`.
Open [English](http://127.0.0.1:8396/) or [Arabic](http://127.0.0.1:8396/?ar=1).
The illustration starts automatically. The existing workspace requires a key.
Store temporary operator keys privately. The development tenant gate is unchanged.

## What the recording showed

Review of the founder’s capture against the version merged in PR #72.
The change scan covered 288 frames. Selected transitions were inspected visually.
Frame numbers below start at zero. The recording includes clicks, so these
observations cannot establish an unattended playback speed.

| Frames | What a visitor sees | Design response |
| --- | --- | --- |
| 0–16 | SAR 4,508 appears without a visible exchange between two parties. | Start with one crew and a visible pile of concrete. |
| 17–63 | The explanation disappears and capacity becomes the question. The same control now changes freight. | Keep playback independent of assumptions and the main explanation visible. |
| 64–99 | SAR 2,012 and a freight reversal replace the previous amount. The physical difference is hard to see. | Attach the actual haul cost to the truck and keep alternative quotes in the calculation view. |
| 100–138 | The explanation disappears again before returning to SAR 5,662. | Keep a single continuous camera path and retain the load during travel. |
| 139–287 | The comparison restarts at SAR 4,162. The visitor has to remember what every total included. | End on both parties’ gains. Offer a separate side-by-side network comparison. |

The design takes inspiration from [Lusion](https://lusion.co/) for spatial
storytelling and [Apple](https://www.apple.com/airpods-pro/) for a single
product focus. Reviewed 27 December 2026. The illustration and motion are
original canvas code. Neither site provides evidence about CRR performance.

## Scope and evidence

The network example uses fictional quotes dated 26 December 2026. The camera
follows bid B, one of two selected routes. Its aggregate application is a trial.
The fines reading of 8% meets the 12% limit. The physical animation depicts
a possible route. It confers no approval, order, dispatch or verified outcome.

The adverse scenario yields 10.2 usable tonnes from 12. The crew receives
SAR 3,600 against SAR 2,700 for its existing return and incremental handling.
The buyer avoids spending SAR 6,936, pays the crew and incurs SAR 192 freight,
SAR 500 testing, SAR 1,200 processing and SAR 90 disposal. The estimated
increments are SAR 900 and SAR 1,354 respectively, or SAR 2,254 combined.

**How CRR decides** includes a separate comparison for the entire network.
The largest-gain-first heuristic takes bids A and D for SAR 4,162. CRR selects
B and C for SAR 4,508. That SAR 346 difference is relative to this heuristic.
No competing software was benchmarked. The twelve scenarios allow changes to
the second plant's capacity, stone fines and freight. Expansion costs are excluded.

## Why the plan changes

The original illustration in PR #73 follows bid B. The camera now continues
to the gantry and shows what happens when the terms change for the next batch.
The fictional offer for stone drops to 10 tonnes while its lot is 12 tonnes.
`network_operations.revised` applies the same complete set of revisions as
[quote-update.csv](quote-update.csv). `network_planning.alerts` reports a changed
plan, lower value and a blocked C. The revised plan pairs concrete and stone at
the first plant, leaving the second free for paper. The original watch is preserved.
No monitoring job, transaction or real dispatch is started by this page.

The [pilot comparison](pilot-outcomes.md) uses a separate rehearsal against
the revised forecast of SAR 4,162. Invented matched-output records give supplier
net SAR 7,200 to 9,900 and buyer cost SAR 20,808 to 19,408. The existing
`reconcile` function gives SAR 4,100 operating improvement, SAR 62 below
forecast, and SAR 4,000 after SAR 75 review and SAR 25 fee. These figures
are fictional and unreviewed. They do not enter the accepted outcome ledger.

## Start from the buyer

For the carbon media trial, the demo uses `resource_paths.screen` with demand as
the subject. Date seeds are worth investigating at 9% moisture against the demo
limit of 10%. Olive pruning chips have no matched moisture result for this use.
The 54 leads come from searching the project's [Saudi directory snapshot](saudi-market.md)
for “dates” on 27 December 2026. They are name clues only. No leads are identified
on the public page. No supply or permission to trade is inferred.

**Explore materials** offers all 16 synthetic material profiles, including
incompatible uses and evidence gaps. The same screen runs in the opposite
direction for these examples. The bilingual dialog opens the relevant explanation
for the current view. No interaction is needed to finish the story.

## Engineering checkpoint

Based on the tree at 0b43465. `src/crr/showcase.py` derives the example
from the network solver and demo library. `showcase.html` embeds the results,
`industrial_scene.js` and `showcase.js`. Both locales render under 70 KB each.
No new endpoint, dependency, data source, migration, or live customer intake.
A single animation clock handles captions, camera and machinery. Background
tabs and open dialogs suspend it. Reduced motion starts on a static summary.

Windows with Python 3.12.16, FastAPI 0.166.0 and SQLite 3.53.1. Local checks
used the locked environment offline with `uv run --locked --extra dev --no-sync`
for `ruff check src tests` and `ruff format --check src tests`. Both passed, as did
the CI mypy command for 28 source files. Run
`pytest tests/test_showcase.py tests/test_network_planning.py tests/test_resource_paths.py tests/test_saudi_market.py -q`.
The first run caught nested JSON arrays colliding with the template marker.
The catalogue now uses name-to-status maps and is inserted after translation.
The rerun passed all 539 cases with a Starlette TestClient deprecation warning.
The local runner substituted a Windows pipe for restricted asyncio loopback
wake-ups. This workaround is outside the application. No database paths changed.

Chromium checks covered playback, pause, replay, modal suspension, reduced
motion, sign-in destinations, all 16 materials, all 12 settings in both languages and caption
placement at 11 viewport sizes from 320 to 1916 px. These are browser checks.
The next validation is to observe a first-time viewer explain who needs the
material, why it fits, and how each side benefits without prompting.
