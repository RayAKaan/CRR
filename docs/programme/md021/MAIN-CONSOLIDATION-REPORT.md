# Main Consolidation Report — MD-021

Integration candidate: `H:\CRR-MD021`, commit `82eccfc` (`integration/md021-main-consolidation`).
Pull request base: `main`. Pull request head: `integration/md021-main-consolidation`.

## Consolidation summary

The integration branch contains:

1. **Complete GitHub integrated product** (`de34239`, Phases 1-9) — recipient discovery,
   commercial intelligence, network planning, operations, pilot outcomes, industrial
   journey experience (PR #74), and all associated tests and documentation.

2. **Local MD020-C engineering** (46 local-only commits) — durable workspace assessment
   persistence, 1000-case economic validation, 100 persona attempts, browser journey
   tests, accessibility audit, founder START HERE guide, accelerator package, Saudi
   regulatory register, recovery evidence, and related quality fixes.

3. **Obsolete components removed** — Value Scan engine/API/workspace/frontend, old
   routing UI, database binaries. Per directive: superseded UI not restored.

4. **Migration chain fixed** — `x1c2d3e4f5a6_workspace_runs.py` down_revision corrected
   from removed `w1b2c3d4e5f6` to `v0a1b2c3d4e5`. Single alembic head verified.

5. **API imports fixed** — Removed `crr.value_scan_model` import and Value Scan router
   mounts from `src/crr/api.py`. Removed unused `os` import.

## Starting references (revalidated)

| Reference | SHA | Status |
|---|---|---|
| Original GitHub main | `a03544a` | PR #57 merge, Dec 15 2026 |
| Original GitHub integrated product | `de34239` | PR #74 merge, Dec 27 2026 |
| Original local branch HEAD | `4c25ee2` | 46 local commits ahead of integrated |
| Final candidate SHA | `82eccfc` | Integration candidate |
| PR #74 (industrial journey) | `5171b0d` | Contained in candidate ✓ |

## Ancestry verification

| Check | Result |
|---|---|
| `origin/main` is ancestor of `de34239` | PASS |
| `de34239` is ancestor of `82eccfc` | PASS |
| `5171b0d` (PR #74) is ancestor of `82eccfc` | PASS |
| `82eccfc` tree == integration candidate tree | PASS (clean tree) |

## Test outcomes

| Category | Result |
|---|---|
| Focused product tests | 539 passed |
| Full test suite | 3432 passed, 4 failed (date-sensitive), 35 skipped |
| Ruff check | All checks passed |
| Ruff format | 259 files formatted |
| Mypy | No issues in 28 source files |
| SQLite migration upgrade | PASS (single head `x1c2d3e4f5a6`) |
| PostgreSQL migration upgrade | NOT_VERIFIED (no PostgreSQL available) |
| Browser verification | PASS (English, Arabic, network calc, workspace login) |

## Known limitations

1. PostgreSQL verification not available (no Docker, no local PostgreSQL installation)
2. 4 date-sensitive test failures in `test_offer_api.py` (offer validity window exceeds
   opportunity hardcoded expiry of 2027-01-01 after Dec 22, 2026)
3. W4 monitoring has no dedicated browser UI (API-verified only)
4. W6 cross-tenant browser limited by single demo-key setup

## Operational activation

**UNCHANGED.** No production infrastructure activated. No real industrial operations.
Synthetic data only. AI advisory only. No paid providers. No unauthorized external
services. No publication without authorization. Founder acceptance NOT GRANTED.
B1-B6 remain BLOCKED_DECISION. MD021 not initiated as commercial operation.

## Branch retirement recommendations

| Branch | Recommendation |
|---|---|
| `eng/md020-integrated-product` | Retire after verified merge into main |
| Merged experience branches | Eligible for retirement |
| Merged phase branches | Eligible for retirement |
| `phase5-resource-paths` / `phase5-discovery-workspace` | Superseded by PR #67 restore — eligible |
| `phase7/evidence-verification-plan` | Preserve pending decision (unique doc) |
| Local recovery branches | Preserve |
