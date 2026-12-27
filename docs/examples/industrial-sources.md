# CRR Phase 4 · From an industrial source to a reviewed comparison

An operator can now record an industrial use or a recipient request, ask a
second person to review it, and check a lot without preparing API requests.
This walkthrough uses invented copper offcuts. No site is contacted.

## Start locally

From the repository root with Python 3.12 and uv installed, run

```sh
uv run --locked --extra dev python scripts/recipient_demo.py --keep
```

Open http://127.0.0.1:8396/workspace/login in two separate browser profiles.
Use the operator key in one and the reviewer key in the other. Copy only the
key value from the terminal. The keys expire after two hours. Do not share
them or capture them in screenshots. Open **Industrial sources** on each
dashboard.

With `--keep`, the loopback demo stores synthetic records in
`~/.crr-source-demo/workspace.db`. Stop it with Ctrl+C and restart with the
same command. Sign in with the new keys. The old keys stop working. Run one
instance at a time. Omit `--keep` for a fresh disposable rehearsal that
leaves the saved workspace alone. This is a local development database,
without production backup, retention or migration guarantees.

## Try a complete decision

1. **Operator** · Open **Import a CSV or try two examples** and select
   **Load copper examples**. Alternatively download the sample and load
   it with the file picker. The dates are generated relative to today.
   Choose **Preview records**. Check the two source references and dates.
   Confirm that the data is synthetic and shareable within the organization.
   Submit for independent review. Both records start pending.
2. **Reviewer** · Refresh the inbox and select **Awaiting review only**.
   Open **Check source and conditions** for each entry. Inspect the issuer,
   material code, grade, form, date and stated evidence. Record a reason for
   each decision. Accept both invented examples for this rehearsal.
3. **Operator** · Search for copper. Under **Wire feedstock**, enter 10
   tonnes and choose **Check my lot**. Decorative sheet stock is a possible
   use with a research question. Only Example Cable Works has a request.
   Its declared range is 2–12 tonnes. Try 13 tonnes to see the exclusion.
4. Return to 10 tonnes. Check **What to ask this site**. Use the synthetic
   values below. Do not send an inquiry. Select the site and enter the
   terms. A blank cost is unknown. Use 0 only for a confirmed zero.
5. Submit the quote and report. The operator sees no financial leader yet.
   In the other profile open **Compare quotes** and the latest comparison.
   Verify the batch and test against T1. The reading minus uncertainty is
   98.6 percent, above the declared 98 percent minimum. Enter a reason and
   confirm the report. This review is separate from accepting the source.
6. Refresh the operator result. The modelled net is SAR 7,400, an improvement
   of SAR 1,400 over the declared baseline. Gross proceeds are SAR 8,000
   less SAR 200 handling, SAR 300 freight and SAR 100 QA.
7. Keep the comparison URL. Restart if testing persistence. As reviewer,
   find IN-102 in **Industrial sources**, enter a withdrawal reason and
   select **Withdraw from discovery**. Reopen the old comparison. It now
   abstains because the only request is unavailable. The use idea remains.

| Input | Rehearsal value |
| --- | --- |
| Capacity, price and handling | 10 t, SAR 800/t, SAR 20/t |
| Freight, QA, quote validity | SAR 300, SAR 100, tomorrow |
| Lot batch and current net | LOT-4, SAR 6,000 total |
| Issuer, report reference, report batch | Test lab, R1, LOT-4 |
| Method, property code and unit | P1, purity, percent |
| Value and absolute uncertainty | 99 and 0.4 |
| Observed and valid through | Today and tomorrow, UTC |

## Maintain a source

Use **Enter one source** for an individual declaration. Use the downloadable
template for batches up to 25 rows and 64,000 UTF-8 bytes. The importer checks
the entire file and rolls back a conflicting batch. Preserve the column order.
Each row needs an issuer, reference, positive integer revision, observation
date, validity date, exact material codes, application and evidence question.

- **USE** describes something worth investigating. Leave all request columns
  blank. Matching ideas never create demand, recipients, prices or approvals.
- **REQUEST** records a site's explicit direct-intake requirement. Supply
  all recipient fields including one measurable threshold, method, unit,
  minimum and requested tonnes. The request quantity is the upper bound.
  Confirm physical capacity separately when entering terms.
- Use ISO dates and decimal strings. Validity includes the last UTC day.
  An expired request cannot support a ranking. Rejection and withdrawal are
  recorded with the reviewer's reason. Start each reference at revision 1.
  Reject or withdraw the prior revision, or wait for expiry, before importing
  the next number. Replaying identical current input by the same operator
  returns the original IDs. Changing a reference can create a distinct record,
  so check for duplicates by issuer, site and material before review.
- The inbox searches by material, issuer, use, site, recipient or reference.
  Follow **Older records** for further pages. Discovery shows up to 25 matching
  reviewed ideas and paginates demand separately. Only exact structured
  matches can proceed. A lack of matches is not evidence of absent demand.

## Advisory and access boundaries

The optional Jev preview checks only the first row's material code. It
does not set fields, issue a decision or create a source. A permitted check
records an advisory run and consumes the tenant's call budget. An unavailable
task, budget or provider leaves manual review usable. Default tasks remain
in their configured lifecycle. In an already evaluated synthetic development
configuration, the demo provisions a 25-call budget once. The deterministic
fallback is a rule check. Local Laya requires an explicitly allowlisted,
admitted, pinned and already loaded adapter. This workflow never downloads
weights or enables a hosted provider.

For integration, use the existing [recipient development gates](recipient-comparison.md)
and set both tenant IDs to the same synthetic organization. Requests are
authenticated and tenant-scoped. Read access requires assessments:compute,
knowledge:read, qualifications:read and demands:read. Submission additionally
requires knowledge:write. Review requires qualifications:review and demands:write,
a configured reviewer, and an actor different from the submitter. Admin scope
does not remove separation of duties. Advice also requires intelligence:advise.

| Operation | Interface |
| --- | --- |
| List, search and filter | GET /v1/industrial-sources with optional q, pending and after |
| Submit the template | POST /v1/industrial-sources with csv_text and confirm_synthetic_sharing set to true |
| Decide a record | POST /v1/industrial-sources/{record_id}/review with decision accept, reject or withdraw and a reason |
| Check a lot | [Recipient discovery and comparison endpoints](recipient-discovery.md) |

The source history uses the existing knowledge entries and transactional
outbox. Retain those receipts. An approved synthetic request enters the
existing demand lifecycle. Manage changes from the inbox. An out-of-band
demand edit invalidates the original link and can require reconciliation.
This workflow does not verify an issuer, fetch live industry data, certify a
lab, authorize shipment, reserve capacity or establish actual savings.

## Recheck this build

```sh
uv run --locked --extra dev pytest -q tests/test_industrial_sources.py tests/test_recipient_discovery.py tests/test_recipient_comparison.py
```

The browser rehearsal uses separate login contexts. A local PostgreSQL 16.2
exercise additionally covers concurrent duplicate submission and review.
The original demo omitted the advisory budget table on a fresh process.
The startup script now registers those models before building the database.
