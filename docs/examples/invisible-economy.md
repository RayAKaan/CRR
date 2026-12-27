# CRR · The invisible economy

Development preview based on 6a88e09, after PR #71. The demo uses fictional
profiles dated 26 December 2026. No real parties, offers, orders or approvals.

Run `uv run --locked --extra dev python -m scripts.recipient_demo --keep`.
Open [English](http://127.0.0.1:8396/) or [Arabic](http://127.0.0.1:8396/?ar=1).
The public example requires no key. Keep temporary operator keys private.

## One tap, three decisions

Choose **Watch the story**. Each scene runs for seven seconds. Pause, replay,
choose a chapter, or use **See the result** to skip straight to the comparison.

| Scene | What changes | Modeled joint gain |
|---|---|---|
| Biggest deal | Concrete and stone travel together. Paper uses the second plant. | SAR 4,162 |
| CRR’s plan | Compare all eligible combinations. Send stone to plant 2 and leave paper on its existing route. | SAR 4,508, an increase of SAR 346 |
| More capacity | Add 12 tonnes at plant 2. Paper now fits alongside stone. | SAR 5,662 before the cost of expansion |

Choose **Raise freight** at the end. At SAR 1.50 per tonne-km the extra
capacity is worth zero. The 12 and 24 tonne cases both yield SAR 2,012.
**Explore the numbers** gives the full comparison, including a plant closure
and a failed quality check. The comparison baseline is a largest-gain-first
heuristic on the same quotes. No competitor software was benchmarked.

## Engineering checkpoint

The existing development tenant gate in `src/crr/api.py` mounts the root page.
`src/crr/showcase.py` computes a fixed set of 12 states once per process using
the network example, synthetic library and solver. `src/crr/showcase.js`
switches among those results locally and `src/crr/industrial_scene.js` draws
the network from the selected bids. Both are embedded in `showcase.html`. No tenant queries, uploads, trackers or
new write endpoints. The workspace login uses fixed destinations in
`src/crr/workspace_api.py`. The existing private tools retain their own scopes.
The offer and input tools still have English content after sign-in.

Added `tests/test_showcase.py`. On Windows with Python 3.12.16 and FastAPI
0.166.0, 63 tests passed across showcase, network planning, industrial sources,
API contracts, API route coverage, capability, catalogue and decision support.
One live server test was deselected because loopback was unavailable. A local
test runner used a Windows pipe for asyncio wake-ups. No application patch for
that environment is included. Ruff 0.17.6 lint and format, CI mypy scope and
diff checks passed. Chromium exercised all chapters at 320, 390, 768, 910,
1280 and 1440 px in English and Arabic, plus all 12 settings at 390 px.
Playback, pause, freight changes and language switching were tested in the
standalone version. Rendered HTML under 50 KB per language.

## Next work in order

1. Test comprehension before adding controls. Give five operators a fresh
   session each. Record time to explain the SAR 346 difference and identify
   when expansion stops paying. Proposed target is four of five in 90 seconds
   without prompting. Collect no industrial records in this exercise.
2. Carry the selected scenario into a signed-in, editable **draft** with a
   fresh solver comparison. Preserve the original inputs, show changed terms
   and require explicit confirmation before saving. Translate offer, need,
   evidence, empty, error and return paths. Test keyboard and screen readers.
3. Add a second cross-industry case only with compatible profiles, traceable
   synthetic terms and independently tested expected results. Show missing
   evidence and a keep-current-route outcome. Keep the fixed demo separate
   from customer data and from Phase 9 outcome verification.
4. Before public release, measure cold load and animation timing on named
   devices, review bilingual claims and privacy, and obtain separate launch
   authorization. No customer intake or operational activation is implied.
