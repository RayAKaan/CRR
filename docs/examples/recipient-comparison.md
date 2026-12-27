# Which recipient leaves the supplier with more money?

If you have a lot but no quotes yet, [start with recorded demand](recipient-discovery.md).

Compare one indivisible lot against up to 25 quoted direct uses. This opt-in
exercise follows [application discovery](application-discovery.md). Each quote
also creates a synthetic discovery profile. An interesting use alone cannot
enter the financial ranking.

## Try it locally

From the repository root, run the following command.

```sh
uv run --locked --extra dev python scripts/recipient_demo.py
```

1. Open http://127.0.0.1:8396/workspace/login in two separate browser profiles.
   Use the operator key in one and the reviewer key in the other. The keys
   printed in the terminal expire in two hours. Keep both private.
2. As operator, select **Compare recipient quotes**, then **Load three example
   quotes**. Inspect the lot, declared report and CSV. Submit for review.
   No quote should have a financial ranking yet.
3. As reviewer, open **Compare recipient quotes** and the latest comparison.
   Check the batch, report, method, measurement and recipient terms.
   The synthetic moisture reading of 7 ± 0.2 percent meets the maximum of 8.
   Enter a reason and confirm Mill B, then Mill A. Mill C cannot take the lot.
4. Refresh the operator page. Mill A wins despite its lower price. The baseline
   for 10 tonnes is SAR 6,000 after costs. The following amounts are illustrative.

| Recipient | Price SAR/t | Handling SAR/t | Freight SAR | QA SAR | Net SAR | Change SAR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mill A | 780 | 20 | 400 | 100 | 7,100 | +1,100 |
| Mill B | 820 | 20 | 1,100 | 100 | 6,800 | +800 |
| Mill C | 920 | 20 | 200 | 100 | Excluded | Capacity 4 t |

Net proceeds equal tonnes × (price − handling) − freight − QA. Mill A ties
the baseline at SAR 1,500 freight. An empty freight field blocks the quote.
A confirmed zero must be entered as 0. Reuse the quotes to try a new lot.
The report and reviews do not transfer. Stop with Ctrl+C to remove the
temporary SQLite database.

## Integration

In an isolated synthetic app, configure the same nonempty development org
for `catalogue_development_tenant` and `verification_development_tenant`.
Set `synthetic_reviewers` to the permitted reviewer actor IDs. Both routers
are absent by default. The demo uses generated bearer keys and binds to loopback.

- POST `/v1/recipient-comparisons` accepts a JSON object with `lot`, optional
  `report` and `recipients_csv`. Use decimal strings and YYYY-MM-DD UTC dates.
  Identical normalized input from the same actor and tenant returns the same
  comparison ID. A revised submission starts a separate review.
- `lot` requires batch, family, subfamily, grade, physical_form, tonnes and
  current_net_sar. Use a negative total for a net disposal cost.
- Supply all report fields together or omit the report. Fields are issuer,
  reference, batch, method, property_code, unit, value, uncertainty, observed
  and valid_through. Uncertainty is absolute. Apply the upper end to a maximum
  and the lower end to a minimum. Validity includes the last day.
- The UTF-8 CSV limit is 64,000 bytes. Keep this exact header and column order.
  Use one row per unique recipient, site and application. Use min or max for bound.

```csv
recipient,site,application,specification,family,subfamily,grade,physical_form,capacity_t,price_sar_t,handling_sar_t,freight_sar,qa_sar,quote_through,property_code,unit,method,bound,limit
```

- GET `/v1/recipient-comparisons/{id}` recomputes eligibility as of today.
  Read access requires assessments:compute, knowledge:read and qualifications:read.
  Submission additionally requires knowledge:write and qualifications:write.
- POST `/v1/recipient-comparisons/{id}/reviews/{qualification_id}` accepts
  `{"decision":"accept","reason":"Checked the batch and site specification"}`
  or a rejection with decision `reject`. Review requires read access and
  qualifications:review. Admin scope covers scopes only. The reviewer must
  be listed and different from the submitter, including for admins.
- Outcomes are ABSTAIN, KEEP_CURRENT, TIE or HIGHER_NET. Only comparable
  quotes participate. Inspect blockers and the count before interpreting
  a leader. A pending quote could change the result after review.

## Boundaries and verification

Synthetic inputs only. The issuer and quote details are manually declared.
There is no external certificate authentication, real buyer search, freight
quotation service, processing or split-lot optimization. The reviewer checks
one declared property per quote. No outcome authorizes trading or shipping.
The comparison depends on retained outbox records and current synthetic
revisions. It is a live screen, unsuitable for use as a permanent financial
statement. No schema or dependency changes are required.

Run `uv run --locked --extra dev pytest -q tests/test_recipient_comparison.py`
for the API, Workspace and calculation checks. The local development run
used Python 3.12.16, SQLite 3.55.0, pytest 9.2.0, Ruff 0.17.6 and mypy 2.4.1.
Separate disposable PostgreSQL 16.2 checks exercised concurrent duplicate intake,
review replay and evidence changes. A two-session Chromium exercise covered
CSV download and upload, submission, review and the operator's result.
These are internal checks with invented inputs. Actual demand, report
authenticity and real savings remain unverified.
