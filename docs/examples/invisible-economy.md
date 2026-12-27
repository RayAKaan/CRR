# CRR · The invisible economy

Development preview based on ab8034b, after PR #70. The demo uses fictional
profiles dated 26 December 2026. No real parties, offers, orders or approvals.

Run `uv run --locked --extra dev python -m scripts.recipient_demo --keep`.
Open [English](http://127.0.0.1:8396/) or [Arabic](http://127.0.0.1:8396/?ar=1).
The public example requires no key. Keep temporary operator keys private.

## Ninety-second walkthrough

| Time | Action | What the visitor should discover |
|---|---|---|
| 0–20 s | Point out the three 12 t batches and two plants. Compare routes. | Taking the largest individual gain first pairs A and D for SAR 4,162. B and C together produce SAR 4,508 under adverse assumptions. |
| 20–40 s | Expand P2 to 24 t. | D now fits alongside C. SAR 5,662 is the joint modeled gain over current use. The incremental SAR 1,154 is before expansion cost. |
| 40–60 s | Raise freight from 0.20 to 1.50 SAR per tonne-km. | The paper bid needs new terms. Compare 12 and 24 t again. Both give SAR 2,012. |
| 60–75 s | Change stone fines from 11% to 13%. | The 12% limit rules out both stone bids. B remains at SAR 1,006. |
| 75–90 s | Reset and close P2. | The pooled option A now wins. Ask which real quote, quality report and plant limit the operator would verify first. |

## Engineering checkpoint

The existing development tenant gate in `src/crr/api.py` mounts the root page.
`src/crr/showcase.py` computes a fixed set of 12 states once per process using
the network example, synthetic library and solver. `src/crr/showcase.html`
switches among those results locally. No tenant queries, uploads, trackers or
new write endpoints. The workspace login uses fixed destinations in
`src/crr/workspace_api.py`. The existing private tools retain their own scopes.
The offer and input tools still have English content after sign-in.

Added `tests/test_showcase.py`. On Windows with Python 3.12.16 and FastAPI
0.166.0, 63 tests passed across showcase, network planning, industrial sources,
API contracts, API route coverage, capability, catalogue and decision support.
One live server test was deselected because loopback was unavailable. A local
test runner used a Windows pipe for asyncio wake-ups. No application patch for
that environment is included. A system Python 3.14 / FastAPI 0.136.1 run
produced route failures and was interrupted. Repository-wide verification
remains for CI. Ruff 0.17.6 lint and format, CI mypy scope and diff checks passed.
Chromium exercised all settings and reset in both languages at 320, 390 and
1440 px, with reduced motion. Rendered HTML under 20 KB per language.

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
