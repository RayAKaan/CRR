# MD020 Final Engineering Report (incremental)

Status: **PARTIAL** - all independently actionable requirements completed in this
session are recorded; remaining requirements are listed with exact next actions.
Updated at commit `382e09a` on `eng/md020-integrated-product`.

## A. Executive verdict

Engineering is **partially complete**: the Cloud authority is unified and
verified, the process-level worker experiments pass, W1 browser journey passes,
and deterministic performance scaling is measured to 100,000 records. Remaining:
browser journeys W2-W6, the scientific A-G programme, and final acceptance.

## B. Repository identity

| | |
|---|---|
| Branch | `eng/md020-integrated-product` |
| HEAD | `382e09a` |
| Starting commit (this directive) | `78cc85d` |
| Migration head | `v0a1b2c3d4e5` |
| Working tree | clean |

## C. Requirement accounting (MD020 acceptance register summary)

| Package | Status |
|---|---|
| P20-00 Repository baseline | PASS |
| P20-01 Inherited MD019 closure | PARTIAL |
| P20-02 Integrated architecture | PARTIAL (Cloud authority closed; Workspace journeys pending) |
| P20-03 Workspace | PARTIAL |
| P20-04 Browser journeys W1-W6 | PARTIAL (W1 PASS 12/12; W2-W6 pending) |
| P20-05 Genesis operational | PARTIAL (coordinator + sequential engine exist) |
| P20-06 Cloud operational | PASS (process-level 7/7) |
| P20-07 Monitoring network | PARTIAL (resource-change trigger done; other classes pending) |
| P20-08 Knowledge/Qualification usability | NOT_RUN |
| P20-09 Deployment/onboarding | PARTIAL |
| P20-10 Reliability/performance/science | PARTIAL (performance done; science pending) |
| P20-11 Final acceptance | PARTIAL |

## D. Checkpoint results

- **P20-02**: duplicate router mounts removed (48 duplicate operation IDs -> 0,
  157 paths unchanged, `9434c4a`); Cloud tenant-leak in `claim_next_job` fixed and
  API-key scope-escalation guard added (`1bdf121`).
- **P20-06**: 7/7 process-level worker experiments pass against PostgreSQL
  (`2ca98bf`): two workers compete (one claim), lease recovery, reclaimed
  completion, stale-attempt rejection, queued cancellation, retry exhaustion,
  restart persistence.
- **P20-04**: W1 browser journey 12/12 (`bf5bae9`) - UI dataset load, real
  assessment, reload persistence.
- **P20-10**: performance scaling 10..100000 records, 0 errors (`814d9fc`).

## E. Browser verification

W1: PASS (12/12). W2-W6: NOT_RUN (exact journey definitions to be encoded as
browser assertions; the workspace supports assessment, sections, dataset load,
Arabic RTL).

## F. Workspace verification

Covered sections/dataset/assessment flows pass in the browser; remaining
workflows (investigation, decision receipt, commercial, developer) require
browser assertion extensions.

## G. Worker verification

Genuine separate worker processes over PostgreSQL; see `p20_worker_experiments.json`.
At-least-once execution with fencing (not exactly-once) is the actual contract.

## H. Scientific evaluation

A-G: NOT COMPLETED. Arms A,B,E,F,G execute deterministically; C pilot 5/5 with
Qwen2.5-1.5B; D partial; full generative E/F/G not established. Research
hypotheses remain INCONCLUSIVE.

## I. Performance

SQLite, deterministic only: at 100,000 records retrieval ~1.1 ms, demand count
~5.6 ms, bounded Core generation ~12 ms, 0 errors. See `p20_performance_results.json`.

## J. Security

Tenant isolation and scope escalation corrected and regression-tested. Internal
engineering assurance only; no independent penetration test.

## K. Intelligence and Genesis

Genuine local inference verified (Laya, Qwen2.5-1.5B, multilingual-e5-small).
Advisory-only invariants enforced (`authorization == NONE`, human review always
required). Learned policy is research-only shadow.

## L. Regression

Full suite at `382e09a`-era tree: 672 passed, 1 failed (the date-fragile offer
fixture, since corrected), 35 skipped. Re-run after the fix: `test_offer_api.py`
6/6. Final full-suite run pending.

## M. Defects

- Fixed: duplicate router mounts; Cloud tenant leak; key scope escalation;
  date-fragile offer fixture; crr_ctl worker-kind registry mismatch.
- Open: none critical/high known; remaining packages are unfinished work, not defects.

## N. Recovery

Git bundle `H:\CRR-recovery\crr-md019-final.bundle` was verified earlier
(restored clone matched HEAD/tree). A fresh MD020 bundle is to be regenerated at
final acceptance.

## O. Remaining blockers

- B1-B6: BLOCKED_DECISION (founder).
- Machine resource contention affects some long runs (not a permanent external blocker).

## P. Founder decisions

- B1-B6 remain BLOCKED_DECISION.
- Publication of commits after the last authorized push requires authorization.

## Q. Acceptance recommendation

**Conditional**: substantial engineering is verified, but MD020 acceptance
requires W2-W6, the scientific A-G programme and a final full regression.

## R. Authorization state

- Founder acceptance: NOT GRANTED.
- Independent validation: NOT PERFORMED.
- Production authorization: NOT GRANTED.
- Publication: last authorized push at `78cc85d`; later commits are local.
- MD021: NOT AUTHORIZED / not initiated.
