# Phase 6 • Can this route be improved?

Product roadmap increment for the integrated development branch. Synthetic planning
only. No production use, acceptance, transaction, reservation or automated outreach.
The first commit carries the Phase 5 Workspace from #66 because that PR merged into
the temporary branch after #65. The planner is the second commit. The buyer cost
and no-action corrections in #64 are already in the integration base.

## Three-minute demonstration

1. From the project root run
   `uv run --locked --extra dev python -m scripts.recipient_demo`.
   Sign in with its temporary operator key at http://127.0.0.1:8396/workspace/login.
   Never share the printed key. No Laya model or inference service is needed.
2. Go to [the example](http://127.0.0.1:8396/workspace/planner?demo=1) or
   **Recipients → Explore resources and uses → Try a pooled delivery**.
   The library and example quotes are frozen to 26 December 2026.
3. Inspect the main 12-tonne construction lot and the additional 12-tonne
   mining lot. Expand the three alternatives and choose **Compare alternatives**.
4. Read the four mutually exclusive outcomes below. Download the JSON packet
   for exact inputs, evidence requests, results and investigation assumptions.
   The download recomputes against current profiles and the current form.
5. Change the alternative processor's price to 1 SAR/t. The supplier loses.
   CRR now keeps the current arrangement and calculates a separate price for
   negotiation. Re-entering that proposed price requires a new quote.
6. Remove the optional probability model by clearing the checkbox. The
   deterministic downside ranking remains. No probabilities are estimated.
7. For other examples follow **Test economics** on a Phase 5 path. That link
   uses the original profile, never a temporary what-if reading. Enter the
   actual terms of the synthetic exercise. No sample prices are copied.
   For saved profiles follow [resource admission](resource-paths.md).

## Expected fictional outcomes

The supplier receives SAR 300/t instead of a current net of 200/t and pays 25/t
in new handling. Two sources provide 12 t each. All quantities and prices
in this walkthrough are invented. There is no implied buyer or market price.

| Alternative | Base joint change (SAR) | Downside (SAR) | Interpretation |
|---|---:|---:|---|
| R1 current process at alternative terms | −936 | −1,992 | Keep incumbent |
| R2 shared screening alone | — | — | 8 t short of minimum |
| R3 shared screening with partner | 5,996 | −3,484 | Attractive only in base |
| R4 alternative processor | 1,800 | 1,254 | First review under downside rule |

R4 pays the supplier an incremental 900. The buyer's increment falls from 900
to 354 under downside conditions. For R3 the buyer pays the shared dispatch,
investment and mandatory QA once. The high base result does not outweigh
a downside loss under this review rule. Never add these overlapping options.

## Method and limits

- One period, one anchor lot, optional additional whole lots, one route per
  scenario. Exhaustively try subsets containing the anchor for routes that
  explicitly permit sharing. No splitting, inter-period inventory, automatic
  supplier allocation, multi-stop routing or composition inference. Simultaneous
  network optimization belongs to a later phase.
- Workspace supports three lots, three terms and two optional checks. The
  API accepts up to five lots, six terms and eight checks, at most 96 options.
  Search uses the same bounded current synthetic library as Phase 5. The
  first 100 opted-in records per kind can include subsequently skipped entries.
  Quoted capacity, processing yields, logistics and avoided costs are declared
  scenario inputs. Distinct batch identities are required. Suppliers should
  confirm a common collection distance and rate. An individual specification
  must pass for every lot before pooling. A pooled route minimum is separate.
- The declared yield is usable output tonnes per input tonne after all
  processing. The unconverted remainder incurs disposal cost. Supplier gain
  is input tonnes times (price less handling less current net). Current net
  can be negative for paid disposal. Buyer gain is avoided purchase on usable
  output less price paid on inputs, processing, residuals, haul, dispatch,
  mandatory QA and the entire investment charged to the period. Sum gains
  across parties once. Transfer price cancels. No GDP, collateral environmental
  value or avoided costs beyond the stated inputs are inferred.
- Screening rejects inactive quotes, missing quantities, capacity violations,
  incompatible functions, stale readings and incomplete required input tests.
  Assumptions cannot grant permission. Nonpositive changes do not displace
  the incumbent. Rank options strictly improving every party in both states
  by worst-case joint change. Return all exact leaders. If none qualify,
  keep the incumbent or abstain where all are blocked.
- Price must strictly exceed every supplier's reservation value and be strictly
  below the buyer ceiling. Test the midpoint of the available whole-halalas
  interval, downside first. The proposal never edits or replaces a quote.
  Other thresholds solve for joint zero holding other inputs fixed. Additional
  input assumes proportional scaling of the same mix with the same fixed costs.
  A threshold is not a feasible supply commitment. Null denotes no finite
  threshold when the relevant rate or unit contribution is nonpositive.
  Negative ceilings or yield above one cannot be attained on that lever alone.
  The JSON uses exact decimal strings and rational strings for ratios.
- If a defensible, shared two-state uncertainty model is explicitly supplied,
  the existing Genesis engine compares one optional investigation with no
  investigation. It maximizes expected joint change over the incumbent and
  base-positive options for every possible signal, less the stated check cost.
  Signals do not alter the downside review rule. No signal is an authorization.
  Affordable positive net tests compete, including ties. No model means
  deterministic bounds only. One-step estimates are not additive or a sequence.
  The demo's desktop check gives SAR 1,104.60 net expected information value,
  compared with SAR 624.65 for the more accurate pilot and 0 for no check.
- For every linked lot, the review packet gives the proposed lab and facility,
  batch, source revisions, method, unit, measured uncertainty, required checks
  and regulatory questions. Confirm chain of custody, permitted uses, dates
  and scope with authorized people. The nested qualification_request has
  empty evidence IDs by design. A separately authorized assessor can submit it
  to POST /v1/qualifications/evaluate with relevant reviewed evidence IDs.
  Missing evidence stays UNKNOWN. Confirm reviewed measurements by admitting
  a new dated profile and rerunning. No external lab is contacted. The planner
  cannot approve an operation or override any held decision, including B1–B6.

## API and tests

POST /v1/opportunity-plans/preview accepts the Plan schema in OpenAPI.
The integration requires both development gates, the designated synthetic
tenant and the existing recipient read scopes (assessments:compute,
knowledge:read, qualifications:read). No new table, provider or dependency.
Use `uv run --locked --extra dev python -c "from crr.planner_workspace import sample; print(sample().model_dump_json(indent=2))"`
to obtain a complete request. For saved data set demo to false and supply
current revision IDs. Keep keys and confidential documents out of examples.

Verification commands on the partial developer mirror (Python 3.12.16,
SQLite 3.55.0, Ruff 0.17.6, pytest 9.2.0, mypy 2.4.1):

```sh
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest -q
git diff --cached --check
```

The independent rational oracle covers 2,048 parameterized unit economics
cases. Thirty two-state signal cases compare net expected information with
no test and a fixed test. These are software checks, not independent industrial
validation. The first browser harness attempted to select a collapsed field.
Opening the alternative before editing fixed the harness. The local PostgreSQL
and low-memory paths depend on the environment. See the pull request for CI
and the final test counts. Next evidence needed is matched, authorized quote
and outcome data. No subsequent product phase is activated here.
