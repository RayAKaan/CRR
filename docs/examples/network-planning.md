# Phase 8 • Network planning and recurring review

Development preview for the integrated branch. One synthetic planning organization
represents several companies with local identifiers. All inputs must be synthetic.
No cross-tenant sharing, data collection, real orders, subscriptions, payment or
automatic dispatch. B1–B6 remain held. No production or founder acceptance follows.

## Walkthrough

1. Start `uv run --locked --extra dev python -m scripts.recipient_demo --keep`.
   Sign in with its temporary operator key on [loopback](http://127.0.0.1:8396/workspace/login).
   The existing demo database persists across restarts and demo keys rotate.
2. Go from the [route planner](http://127.0.0.1:8396/workspace/planner?demo=1)
   to [Network planning](http://127.0.0.1:8396/workspace/network) or
   [تخطيط شبكة الموارد](http://127.0.0.1:8396/workspace/network?ar=1).
   Switching language starts a fresh form. Export any changes first.
3. Review quotes A–D. A pools two 12 t lots. B and C take one each.
   D takes paper and competes with C for P2 input capacity. The example uses
   fictional shared processing capacity across these activities. Confirm that
   a real constraint is shared before grouping routes in a study.
4. Change P2 from 12 to 24 t and compare. Open price, date and demand controls.
   Set a supplier price to 1 SAR/t and inspect which options lose eligibility.
   Use the complete JSON editor for other network structures. Load the
   **plan** object from an export, excluding the calculated report.
5. Select **Watch this plan**. Checks run when opened. Turn on minute refresh
   or use the terminal monitor below. Stop watching to retire a snapshot.
   Stopping preserves its audit record. Submit a new quote revision for a new watch.

## Reproduce the scenario

The quotes run from 1 December 2026 through 1 January 2027 inclusive in UTC.
Outside this window the sample cannot reproduce the positive result without
new fictional terms. The profile dates also apply. Time is never advanced or
reset by monitoring. The test fixture uses 26 December 2026.

| Policy | Quotes | Downside change in SAR |
|---|---|---:|
| Keep current routes | None | 0 |
| Largest joint improvement first | A + D | 4,162 |
| Exact search under existing limits | B + C | 4,508 |
| Separate trial with 12 more t at P2 | B + C + D | 5,662 |

The 346 difference is a synthetic comparison with one heuristic. The additional
1,154 is a one-period upper bound on incremental joint benefit under the stated
terms before expansion costs. The test cannot establish actual demand, investment
returns or superiority to another product. Never add gains from separate trials.

### Boundaries

- One period, SAR, whole lots in tonnes. Up to 16 lots, 16 application needs,
  eight plants, 16 quoted bundles, six batches per bundle. The solver searches
  the supplied bundles. It does not invent unquoted combinations or split lots.
- Supply maps a profile to a supplier. A need maps one application revision
  to one buyer and an output demand cap. Plants have a shared input cap.
  Keep independent needs distinct. Never copy a single demand into multiple
  profiles. Quote references and plant IDs must be distinct within each list.
- Existing Phase 6 evidence checks and economics run on every bundle. Only
  candidates with strictly positive downside improvements for buyer and every
  supplier enter selection. Processing and QA costs are included. Processor
  profitability is not modeled separately. A positive result still requires
  independent human review and all applicable approvals.
- Search maximizes joint downside change. A suffix sum of remaining gains
  bounds each branch. Capacity uses base yield for maximum physical output.
  Batch identity prevents double counting. Ties count all optimal selections
  with one deterministic representative. Each expansion changes one shared
  plant limit while retaining quotes, demand and evidence requirements.
- Company identities are synthetic labels inside one development tenant.
  Stored profile mode uses the scoped catalogue, limited to the first 100
  current entries per kind. Missing or superseded profiles prevent evaluation.
  The user must submit revised terms explicitly. There is no live price feed.

## Integration and monitoring

Use the existing bearer credentials on loopback only. All routes below share
the prefix `/v1/network`. Numeric quantities and money use decimal strings.

| Method and suffix | Contract |
|---|---|
| GET /example | Complete synthetic Network input |
| POST /preview | Network → selection, comparator, gains, trial values, reviews and blockers |
| POST /watches | Network → private reference, idempotent for the same actor and input |
| GET /watches | Latest 50 active references and truncation flag |
| GET /watches/{ref} | Baseline, current evaluation and alerts |
| DELETE /watches/{ref} | Idempotent retirement of an owned watch |

Configure `app.state.network_plans` on the server by tenant. Missing entries use
**preview** (four quotes, no watches). **team** allows 16 quotes and watches.
Other values disable the module. Only the loopback demo opts into team here.
This is a capability switch, with no billing. All requests require the existing
assessment, knowledge and qualification read scopes. Creation and retirement
also require knowledge and qualification writes. Recheck the tenant, scopes
and owning actor on every access. Browser submissions require a matching Origin.
The existing audit/outbox stores synthetic inputs and baseline, never API keys.
No migration or third-party service is needed.

From another terminal run
`uv run --locked --extra dev python -m scripts.network_monitor`.
Enter the local operator key at the hidden prompt. Use `--once` for one pass.
The monitor polls only 127.0.0.1:8396, makes no outbound contact and emits
changes to stdout. It reports blocked options, impending quote expiry within
seven days, changed selections, downside decreases, missing profiles and
positive capacity trials. It exits on failed access or incomplete coverage.
The monitor must stay running for unattended checks. After demo key expiry
restart the demo with --keep and restart the monitor with the rotated key.
No hosted worker, notification delivery guarantee or external ERP sync is implied.

## Verification

Run `uv run --locked --extra dev pytest -q tests/test_network_planning.py tests/test_industrial_sources.py -k network`.
Tests include 100 reproducible eight-quote networks checked against all 256
subsets each, tie counts, order independence, physical limits, expiry, tenant
and actor boundaries, entitlement changes, watch replay, key rotation and restart.
External security review, native Arabic editorial review, production integrations,
real supplier consent, customer economics and pilot authorization remain open.

## Phase 8 operations update

Launch the optional scheduler with
`uv run --locked --extra dev python -m scripts.recipient_demo --keep --monitor`.
Use one loopback server. Open [/workspace/network?ar=1](http://127.0.0.1:8396/workspace/network?ar=1)
for Arabic sign-in or omit the query for English. The earlier terminal monitor
is optional. The application now checks active team watches every minute after
each pass while running, even without a browser. Watch owners need an active
actor and an unexpired write-capable key. The demo keys last two hours.
Restarting rotates the keys. The server rechecks current state on restart.
It cannot recover transient changes that occurred entirely while offline.

Each watch records the first observation and subsequent changes to its alerts or
best selection. The owner can retrieve the last 20 changes with
`GET /v1/network/watches/{ref}/history`. A stopped watch is inaccessible.
A failed or paused watch degrades the displayed sweep status. These are
single-instance, in-application alerts. External notification and production
hosting are not enabled.

Open a saved example, expand **Refresh quotes** and paste [the complete CSV](quote-update.csv).
Alternatively POST a JSON object with the key `csv_text` to
`/v1/network/watches/{ref}/reprice`. Each old reference must appear exactly
once with a new revision, ISO dates, SAR per input tonne and caps in tonnes.
Other terms stay fixed. The new limit for C in the example is 10 t, below
the 12 t lot. The revised preview selects A + D for SAR 4,162. The original
B + C plan remains at SAR 4,508. Save a separate watch only after reviewing
the complete replacement set. This file interface has not been certified
against any particular ERP. No customer credentials or files belong here.

The Arabic flow covers network sign-in, planning, monitoring and repricing.
Legacy screens outside this workflow have separate localization work.
Before deployment obtain independent security review, native-language review,
an authorized customer data contract and a supervised industrial pilot.
