# MD020 Final Engineering Report

Status: **FINAL (engineering)** - all independently actionable requirements resolved;
founder-dependent items remain held. Updated at the MD020 continuation session on
`eng/md020-integrated-product`.

Verdicts are separate, never one percentage (master directive): development completion,
internal engineering validation, founder acceptance, independent security validation,
scientific validation, controlled beta readiness, production authorization, industrial
operational readiness, commercial validation.

## A. Executive verdict

- Development completion: **COMPLETE** for the independently actionable MD020 scope.
- Internal engineering validation: **PASS** (706 tests green; browser W1-W6; workers 7/7).
- Founder acceptance: **NOT GRANTED**.
- Independent security validation: **NOT PERFORMED**.
- Scientific validation: **PARTIAL** (deterministic arms complete; model arms bounded).
- Controlled beta readiness: **NOT CLAIMED**.
- Production authorization: **NOT GRANTED**.
- Industrial operational readiness: **NOT CLAIMED**.
- Commercial validation: **NOT CLAIMED**.

## B. Repository identity

| | |
|---|---|
| Branch | `eng/md020-integrated-product` |
| Starting checkpoint (this directive) | `85c2e18` |
| Last authorized published commit | `78cc85d37980eb0d5ab3abfae8f48655a37fd752` |
| Final commit | recorded in MD020_EXECUTION_STATE.md (local; not pushed) |
| Migration head | `v0a1b2c3d4e5` (24 migrations) |
| Working tree | clean (build artifacts excluded) |

## C. Requirement accounting

The authoritative register (`MD020_ACCEPTANCE_REGISTER.md`) tracks **12 packages (P20-00..P20-11)**
and **6 inherited MD019 obligations** = 18 tracked requirement rows. It is package-level, not an
atomic-requirement enumeration, so per-requirement counts below are the register's own
granularity; finer counts are given only where the directive itself enumerates items (journeys,
worker experiments, arms).

## D. Checkpoint results

- **P20-02**: duplicate router mounts removed (48 duplicate operation IDs -> 0, 157 paths
  unchanged, `9434c4a`); Cloud tenant-leak in `claim_next_job` fixed and API-key
  scope-escalation guard added (`1bdf121`); architecture/authority matrix documented
  (`MD020_INTEGRATED_PRODUCT_ARCHITECTURE.md`). Remaining: legacy in-memory `/v1/cloud/*`
  coexists with the authoritative durable `/v1/cloud/durable/*` (durable is what workers use).
- **P20-04**: browser W1 12/12 (`bf5bae9`); W2-W6 48/48 (`fed25ab`, `lc15_browser_w2_w6.py`).
  See `MD020_WORKSPACE_ACCEPTANCE.md`.
- **P20-06**: 7/7 process-level worker experiments against PostgreSQL (`2ca98bf`).
- **P20-07**: resource-change trigger plus demand-revision trigger (`fed25ab`); CHANGE_TYPES cover
  8 authoritative change classes.
- **P20-09**: `scripts/crr_ctl.py` status verified (application UP, migration current=head,
  component-specific health).
- **P20-10**: performance 10..100000 records (`814d9fc`); scientific A-G executed with pinned
  model revision - see section H.

## E. Browser verification

W1 12/12, W2-W6 48/48 = **60/60 assertions PASS** (Playwright + Edge). W3 commercial execution is
held (B1-B6); the held surface and denial are asserted, no held semantics adopted.

## F. Workspace verification

17 sections render role-scoped; real server-side controls per section; Arabic RTL verified;
tenant isolation verified across two orgs in W6.

## G. Worker verification

7/7 genuine separate processes over PostgreSQL: two compete (one claim), lease recovery,
reclaimed completion, stale-attempt rejection, queued cancellation, retry exhaustion, restart
persistence. Contract is at-least-once execution with fencing (not exactly-once).

## H. Scientific evaluation

Model identity pinned: `Qwen/Qwen2.5-0.5B-Instruct` revision
`7ae557604adf67be50417f59c2c2f167def9a775`, transformers 5.27.0, torch 2.15.0+cpu, CPU fp16, 16 GB
RAM, loopback inference server. Population digest `94278b7a…` matches the frozen record.

| Arm | Status |
|---|---|
| A conventional matching | EXECUTED |
| B exact Core oracle | EXECUTED |
| C general-purpose AI | PARTIAL - 50 cases, match rate 0.56, 0 errors, mean 17.8 s/case |
| D fixed policy + generative layer | PARTIAL - fixed policy EXECUTED; generative 10 cases, 0.50 |
| E VOI-sequential Genesis | EXECUTED |
| F qualification reuse | EXECUTED (cross_tenant_leak=0) |
| G reviewed learning | EXECUTED |

No numeric pass thresholds are defined by the directive for A-G; invariants achieved: frozen
suite 200/200 + 2 base leak-free, exact EVPI=20, 0<=EVSI<=EVPI, exact economics. Hypotheses are
**not** reported as confirmed. Full detail: `MD020_SCIENTIFIC_ASSURANCE.md`.

## I. Performance

Deterministic only (SQLite, Ryzen 3 3100, 16 GB). At 100,000 records: retrieval ~1.1 ms, demand
count ~5.6 ms, bounded Core generation ~12 ms, 0 errors. Bounded candidate generation, **not**
graph-wide routing. No industrial-scale claim. Detail: `MD020_OPERATIONAL_VERIFICATION.md`.

## J. Security

Final regression includes key lifecycle, expiry fail-closed, tenant scoping, cross-tenant cache
isolation, kill-switch tenant isolation, scope-escalation prevention, body/rate limits, cookie
flags, cross-origin POST blocking. Internal engineering assurance only; no independent
penetration test. The seven PostgreSQL worker experiments remain valid against the final
candidate (durable layer).

## K. Intelligence and Genesis

Genuine local inference executed for scientific arms C/D against the pinned cached revision;
advisory-only invariants enforced (`authorization == NONE`, human review always required);
learned policy remains research-only shadow.

## L. Regression (final)

| | |
|---|---|
| Unique tests collected | 708 |
| Executed | 706 |
| Passed | 706 |
| Failed | 0 |
| Skipped | 2 |
| Errors | 0 |
| Timeouts | 0 |
| Expected failures | 0 |
| Unexpected passes | 0 |

Command: `pytest tests/` with `CRR_TEST_POSTGRES_URL` and `CRR_PG_CONTAINER=crr-pg-verify`
set (SQLite + PostgreSQL in one run; 411.98 s).

Remaining skips:
1. `test_intelligence_g04.py:226` - the low-memory blocker path is not exercisable on a 16 GB
   host (the host has sufficient memory); the code path is a hardware-dependent negative.
2. `test_phase1_conformance_closure.py:253` - requires a dedicated PostgreSQL CI database
   instance beyond the loopback test database.

Both were skipped in the prior baseline too. The prior "35 inherited skips" are largely resolved:
PostgreSQL-dependent tests now run against the loopback database, and earlier inherited skips
were closed in prior sessions. No overlap is double-counted (single pytest run).

## M. Defects

- Fixed across MD020: duplicate router mounts; Cloud tenant leak; key scope escalation;
  date-fragile offer fixture; crr_ctl worker-kind registry mismatch; W2-W6 harness selector and
  required-field gaps (harness, not product).
- Open: legacy in-memory `/v1/cloud/*` remains alongside the durable lifecycle (compatibility
  surface; not a correctness defect for worker dispatch). No critical/high product defects known.

## N. Recovery

Fresh MD020 recovery bundle regenerated from the final commit with a SHA-256 integrity manifest,
restored into an isolated location and verified. Detail: `MD020_RECOVERY_REPORT.md`.

## O. Remaining blockers

- B1-B6: BLOCKED_DECISION (founder).
- Independent validation and founder acceptance are external to engineering.
- Full 495-case model-arm exhaustion is a time/resource bound, not a defect (resumable).

## P. Founder decisions

- B1-B6 remain BLOCKED_DECISION.
- Publication of commits after `78cc85d` requires authorization.
- Founder acceptance of MD020.

## Q. Acceptance recommendation

**CONDITIONAL ACCEPTANCE**: engineering is complete and internally validated for the actionable
scope; MD020 acceptance by the founder is recommended subject to (a) accepting the bounded
scientific sample, (b) resolving B1-B6 if commercial journeys are needed, and (c) independent
security validation before any production use.

## R. Authorization state

- Founder acceptance: NOT GRANTED.
- Independent validation: NOT PERFORMED.
- Production authorization: NOT GRANTED.
- Publication: last authorized push at `78cc85d`; later commits are local.
- MD021: NOT AUTHORIZED / not initiated.

## S. Final acceptance accounting

Package-level rows from the authoritative register (no atomic-requirement counts are invented):

| Checkpoint | Tracked rows | PASS | FAIL | PARTIAL | BLOCKED | NOT EXECUTED |
|---|---:|---:|---:|---:|---:|---:|
| P20-00 | 1 | 1 | 0 | 0 | 0 | 0 |
| P20-01 | 1 | 0 | 0 | 1 | 0 | 0 |
| P20-02 | 1 | 0 | 0 | 1 | 0 | 0 |
| P20-03 | 1 | 1 | 0 | 0 | 0 | 0 |
| P20-04 | 1 | 1 | 0 | 0 | 0 | 0 |
| P20-05 | 1 | 1 | 0 | 0 | 0 | 0 |
| P20-06 | 1 | 1 | 0 | 0 | 0 | 0 |
| P20-07 | 1 | 0 | 0 | 1 | 0 | 0 |
| P20-08 | 1 | 1 | 0 | 0 | 0 | 0 |
| P20-09 | 1 | 0 | 0 | 1 | 0 | 0 |
| P20-10 | 1 | 0 | 0 | 1 | 0 | 0 |
| P20-11 | 1 | 1 | 0 | 0 | 0 | 0 |

Distinct status dimensions are kept separate: implementation completion, verification
completion, requirement satisfaction, independent validation, founder acceptance and production
authorization are not the same thing. No checkpoint weights are re-scored here (the weights in the
register measure MD020 acceptance only, not commercial readiness).
