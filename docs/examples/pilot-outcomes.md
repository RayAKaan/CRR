# Phase 9 • First synthetic pilot review

This is a rehearsal of what an operator and a reviewer would measure.
No contracts, billing, actual industrial data, external assurance or customer
ROI are authorized. Use only fictional amounts and evidence references.

## Reproduce a failed economic prediction

1. Follow [network setup](network-planning.md) and use two browser profiles for
   the operator and reviewer. Use the sample only within the fictional quote
   window, or enter a complete new set of synthetic terms.
2. As operator, save a watch with a selected plan. Choose **Record outcome**.
   The baseline is the original downside forecast, even if terms later expire.
   Do not submit an outcome against a different plan.
3. Choose switch. Enter supplier net before 100, after 80. Use buyer delivered
   cost before 500 and after 450. Additional review cost is 10 and the simulated
   fee is 25 SAR. Use a unique synthetic evidence reference such as Trial A.
   Share the summary explicitly. The submission is immutable.
4. As reviewer open **Pilot records**. Confirm the evidence reference, period,
   matched usable output and costs. Record a reason to accept or reject the
   accuracy of this record. Accept a correctly documented loss.
5. As operator reopen **Pilot records**. Check supplier change −20, buyer
   change +50, joint operating change +30, program cost 35 and net −5.
   The largest fee at break-even is 20. The supplier loses even before the fee.
   The initial forecast of 4,508 differs from the operating change by −4,478.
   This is a deliberately adverse example. No customer lost or earned money.

## Measurement contract

For one fixed comparison period use total SAR, decimal strings and an equivalent
functional output. Keep internal transfers consistent on both sides. Exclude the
incremental assessment cost and subscription fee from the operating amounts.
Count them once below the joint change. The API returns net divided by incremental
program cost, rounded to four decimal places, or null when the denominator is zero.
A negative break-even fee means the case loses money even with a free subscription.
Keep and abstain require unchanged operating amounts, while review can still cost
money. A switch requires an original selection. No operational execution is enabled.

| Request | Behavior |
|---|---|
| POST /v1/pilot-outcomes/{watch} | Owner only, one submission for an active watch. Requires disposition, supplier_before, supplier_after, buyer_before, buyer_after, review_cost, fee, evidence, share_with_reviewer set to synthetic-summary. |
| GET /v1/pilot-outcomes | Latest 100 visible submissions and accepted totals for that window. Truncation is explicit. Unreviewed and rejected records contribute nothing. A missing total means no accepted evidence. |
| POST /v1/pilot-outcomes/{watch}/review | Separate configured reviewer, decision accept or reject plus a reason. Replays must match the recorded actor and contents. |

Only the submitted summary, reference and forecast are shared with the configured
in-tenant reviewers. The watch detail remains private. Retirement stops monitoring
and preserves the prior review trail. Evidence references are unique within the
tenant after trimming and case folding. This prevents repeated identifiers,
but cannot detect different labels for the same underlying transaction.
A designated reviewer is an internal control. The reference itself does not
authenticate a document. There is no automatic model update.

## Commercial gates still open

Obtain data and pilot permission before collecting real observations. Require
independent corroboration of costs, quantities, quality acceptance and economic
attribution. Preserve all eligible decisions, including rejections and losses.
Measure repeat performance over separate periods before claiming reproducible ROI.
Track purchase commitments, invoicing, collections and renewals separately.
No paid subscription or paying-customer milestone is established by this feature.
