# CRR by Nazmak · MD-023 Phase 1

## A decision that survives the handoff

The public story follows one batch into a possible road, then widens to a network.
A visitor can pause, drag, use the arrow keys or read the transcript. **My options**
opens six questions. Each has a next check and a link to its scene. The demo uses
synthetic examples and requires no sign-in. No contact, offer, acceptance, payment
or shipment is created. The account host still checks organization membership and
permissions. A choice on the public page grants no rights.

### Whose question are we answering?

These are design hypotheses exercised with synthetic substitutes. No customer
interviews, native-reader sign-off or independent industrial validation took place.

| Job | Public choice | Next check in the product |
| --- | --- | --- |
| Small factory owner or waste supervisor | Use my surplus | Inspect potential uses and document the batch source, quality and handling |
| Date processor | Use my surplus → Seeds | Check the moisture reading against the carbon use and confirm demand |
| Procurement | Source an input | Compare usable output and delivered cost for the same requirement |
| Recycling operator | Check quality | Distinguish incompatible fines from an absent measurement |
| Logistics | Compare costs | Check dispatch, distance and the freight basis with the supplier |
| Operations | Plan capacity | Review moved loads, retained arrangements and the revised offer |
| Finance | Verify results | Reconcile each party against its own baseline, then deduct review and fees |
| Sustainability and independent review | Verify results | Check mass, evidence and attribution before making a claim or recording a decision |
| Arabic-first customers | Any choice | Switch language with the sample selected and read the same conclusion in RTL |

The design borrows the use of a familiar starting object from [Gendo](https://gendo.ai/resources/learn/render-design)
and continuous manual control from [Gears](https://ciechanow.ski/gears/).
The [multimedia learning review](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning/F29A19FCD34C542806F736E0661C05F5)
informed where we put the evidence. The road section stays connected to the load,
the buyer dial changes while the crew's stays fixed, then the receiving ends of
the routes move while the materials stay in place. The layout supports comparison
without memorizing a previous screen. The first ten seconds are a design target.
Comprehension remains to be measured with people.

## What counts as a result?

All amounts below are internal synthetic SAR for equivalent output. Public copy
uses approximate percentages rounded once from unrounded amounts. The example
date is 26 December 2026. The source is [bid B](../../../src/crr/network_api.py)
and the [case projection](../../../src/crr/decision_case.py) preserves all terms.

| Comparison | Basis | Result |
| --- | --- | --- |
| Physical screen | 12 t crushed concrete, 8% fines against 12% in Aggregate trial | 85% downside yield gives 10.2 t. The separate Road base trial has a 9% limit. |
| Current supplier return | 12 × 200 = 2,400 | 900 increase, approximately 38% |
| Current buyer spend | 10.2 × 680 = 6,936 of equivalent stone | 1,354 reduction, approximately 20% |
| road-base-v1 | Single load, 80 km, no extra dispatch fee | 2,254 joint downside gain |
| road-base-v1-dispatch | Same batch with 1,000 extra dispatch paid by buyer | 354 buyer reduction, about 5%. Joint gain 1,254. |
| Three-load forecast | Largest gain first A + D gives 4,162 | B + C gives 4,508, about 8% more across both plants. Paper stays on its current arrangement. |
| Revised forecast | C now takes up to 10 t of the unsplittable 12 t stone load | A + D gives 4,162. Review the changed plan. |
| Reported trial | Separate simulated results for the revised plan | 4,100 gross, 62 below the revised forecast. Less 75 review and 25 fee gives 4,000 net, about 96% of that forecast. |

A baseline describes the current arrangement. A forecast models a possible change
under stated assumptions. Proof requires independent review of the underlying
records and comparable volume, period and scope. A reported result alone cannot
verify a claim. No savings are promised. The network calculation has its own
denominator. Never add the single-load and network gains together.

In the guided example, try the dispatch alternative without retyping the quote.
Changing another assumption marks the result as edited. The network revalidates
the document and recomputes the report. The reference label requires an exact
match. Neither the browser nor an uploaded report sets the label. This projection
adds no new durable storage or organization data.

## Preservation contract

[CAPABILITIES.csv](CAPABILITIES.csv) covers 44 workspace method/path pairs,
14 account and product routes, 17 section links, 17 actions, four allowed return
targets, 12 form and query variants and ten static entry points. Destinations
describe future navigation ownership. Existing URLs remain in place.
A hash in a VARIANT row denotes a POST button value. Role names joined with +
are alternatives. Actions require both section visibility and the action minimum.
Commercial and execution remain held under B1–B6. The [mounted route inventory](../md022/ROUTES.md)
continues to cover the service APIs.

The suite column points to related regression coverage. The [inventory test](../../../tests/test_md023_inventory.py)
checks completeness, section controls, roles, named returns and navigation
visibility. It does not imply an end-to-end browser run of every API operation.

| Failure or restriction | Expected behavior | Regression area |
| --- | --- | --- |
| Missing membership or session | Pending or sign in, no organization records | test_nazmak |
| No comparison entitlement | Basic intake and assessments remain reachable | test_md023_inventory |
| Preview plan or missing write access | No team watch or outcome controls | test_workspace_design, test_workspace_journeys |
| Expired quote, insufficient capacity or adverse result | Withhold network handoff | test_workspace_journeys |
| Missing quality reading or conflicting evidence | Request test or show conflict | test_showcase, test_resource_paths |
| Blocked quote or self-review | Acceptance unavailable or rejected | test_recipient_comparison, test_workspace_journeys |
| Cross-origin network submission | Reject before processing | test_workspace_journeys |
| Held commercial or execution actions | Notice only, no action | test_workspace_controls_fc06 |
| Export | Keep run CSV/JSON, templates, value CSV, calculation and network JSON | test_workspace_api, test_workspace_controls_fc06, test_workspace_journeys |

## Reproduction and limits

With the development dependencies installed, run from the repository root.

```sh
uv run --locked --extra dev pytest tests/test_md023_inventory.py tests/test_showcase.py tests/test_workspace_journeys.py tests/test_nazmak_release.py
uv run --locked --extra dev python -m scripts.build_showcase ../demo
uv run --locked --extra dev python -m scripts.build_showcase ../demo --verify
uv run --locked --extra dev python -m scripts.check_story ../demo ../check.html
```

Open the local check page in a desktop browser. It exercises both languages,
story and demo at six sizes. Expect 24 frames, 384 material selections, 336
keyboard positions including replay checks and an empty failure list. Verify
each of the six question jumps, focus return, layout, transcript and language
state. The harness is separate from the static package.

Local Windows timing used the FastAPI test client, disposable SQLite, an
operator session, five repetitions per direction and the existing guided form
helper. The baseline tree matches main at c5ddf4f. Median elapsed milliseconds
include client parsing and local requests. The Windows runner used a local
asyncio wake-up pipe adapter outside the repository. These small samples include
machine load and provide no evidence of speed improvement.

| Synthetic task | Baseline | Phase 1 | Requests |
| --- | ---: | ---: | ---: |
| Supply entry to first guided result | 70 | 79 | 4 |
| Demand entry to first guided result | 59 | 70 | 4 |
| Supply result to network | 18 | 20 | 1 |
| Demand result to network | 15 | 21 | 1 |

Both sets completed ten journeys without unexpected HTTP errors. A malformed
distance returned the expected 422 in each. The old first supplier match used
the stricter application and a different dispatch fee. The new example puts the
same eligible story match first in both directions. Other matches remain listed.

Before making usability claims, observe consenting participants using synthetic
records. After ten seconds ask who has material, who needs it and what CRR checks.
Then ask participants to compare the fee, explain the changed plant assignment
and identify the evidence still needed. Record time to a correct decision,
wrong turns, assistance and mistaken approvals separately for English and Arabic.
Treat any interpretation of a forecast as permission to dispatch as a failure.
No authorization for live data, providers or operational release is implied.
