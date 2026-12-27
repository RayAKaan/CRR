# MD020 Workspace Acceptance

Browser verification through actual Playwright + Microsoft Edge automation against a running
server (`http://127.0.0.1:8390`), synthetic demo tenant, SQLite. Every assertion is an observed
browser interaction with real backend requests and persisted outcomes, not rendered-text claims
alone.

## Environment

| | |
|---|---|
| Browser | Microsoft Edge (Chromium), headless, via Playwright |
| Server | `uvicorn crr.api:app` @ 127.0.0.1:8390 |
| Database | SQLite demo (`crr-demo.db`), seeded by `scripts/demo_seed.py` |
| Harnesses | `scripts/lc14_browser_test.py` (W1), `scripts/lc15_browser_w2_w6.py` (W2-W6) |
| Evidence | `browser_acceptance_results.json`, `w2w6_browser_acceptance_results.json` |

## Consolidated browser verification table

| Journey | Assertions | Result | Evidence | Defects | Disposition |
|---|---|---:|---|---|---|
| W1 discovery | 12 | 12/12 PASS | `browser_acceptance_results.json` | none | PASS |
| W2 economically directed investigation | 14 | 14/14 PASS | `w2w6_browser_acceptance_results.json` | harness selector fix | PASS |
| W3 direct commercial coordination | 7 | 7/7 PASS | `w2w6_browser_acceptance_results.json` | none | PASS (commercial execution BLOCKED_DECISION — B1–B6; held surface + denial asserted) |
| W4 monitoring / rediscovery | 7 | 7/7 PASS | `w2w6_browser_acceptance_results.json` | none | PASS |
| W5 failure / recovery | 10 | 10/10 PASS | `w2w6_browser_acceptance_results.json` | harness selector fix | PASS |
| W6 confidential collaboration | 10 | 10/10 PASS | `w2w6_browser_acceptance_results.json` | harness fixture gap (2nd org key, unit field) | PASS |

Totals: **60/60 browser assertions PASS** (W1 12/12; W2-W6 48/48).

## Journey coverage notes

- **W1**: login, dashboard, sections index, dataset load via UI, real assessment run, reload
  persistence, Arabic RTL, logout.
- **W2**: discovery session create + run, investigation budget open, budget reserve (exact
  expenditure), qualification opened DRAFT (human review required), decisions surface, reload
  persistence, logout, unauthorized redirect. Stale-revision protection is enforced by the
  canonical API version checks exercised in the regression suite.
- **W3**: the commercial and execution areas render the held BLOCKED_DECISION read-only notice;
  no offer/agreement/execution form is exposed. The full commercial chain cannot be adopted
  while B1–B6 are held. This asserts the correct held behaviour and the absence of fake controls.
- **W4**: intent creation (persistent intention), monitoring watch declaration persisted,
  monitoring surface renders fail-closed, assessment re-run path available.
- **W5**: invalid input yields a safe error page (never unavailable-as-success), unauthorized
  section access redirects to login, session recovery after re-login, browser console clean.
- **W6**: org1 writes a private resource state and sees it; org2 (separate tenant key) does not
  see org1's state; the evidence surface stays tenant-scoped.

## Defects

The only failures encountered were in the test harness, not the product: form fields with
duplicate names required form-scoped selectors, and the required `unit` field was initially left
unfilled (HTML5 validation blocked submission). Both were corrected in the harness; no product
assertion was weakened.
