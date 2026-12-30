# MD-023 Phase 5 · CRR by Nazmak

Baseline `91f293e` after PR #88. **Hold invitations and public rollout.**
The founder confirmed on 30 December 2026 that no observed sessions had run.
The following results cover synthetic data and simulated identities.

## What changed

- Correct a quantity or reading without retyping the rest of the draft.
  Results stay hidden while an edit is invalid. If two tabs conflict, copy
  the older entries from a separate panel while reviewing the newer revision.
- Follow the highlighted field on a route, plan, trial or review. Enter
  Arabic or Western digits for numeric terms. Confirm sharing again when
  correcting a trial. A conflicting submission points to existing records.
- When the browser reports offline before a guided form submission, keep
  the page open and retry after reconnecting. The script uses an exact CSP
  hash. It stores no form data and never resubmits. Native forms and server
  validation still work without scripts. A mid-request connection drop or
  expired session still requires checking the last saved revision.
- Larger controls, stronger borders and clearer navigation support phone
  and keyboard use in both directions.

## Release decision

| Evidence | English | Arabic | Outstanding |
| --- | --- | --- | --- |
| Supplier and buyer starts, saved work and recovery | Passed automated checks | Passed automated checks | Observe independent completion |
| Operator handoff, independent reviewer and revocation | Accepted example | Rejected example | Check comprehension and review reasons |
| Layout, touch height, offline, focus and contrast samples | 88 frames | 88 frames | Real touch, zoom, screen readers and Arabic language review |
| Participants observed | 0 | 0 | Five suppliers, five buyers and five reviewers across both languages |
| Field responsiveness | Unmeasured | Unmeasured | Target p75 INP at or below 200 ms per device group |

Use the [bilingual study and scoring guide](STUDY.md). The blank worksheet
returns hold with zero assessments. Review failures by role and language.
Require at least four independent successes in each group of five and zero
cases of anyone mistaking a forecast for verified savings or authorization.
Manual review remains necessary even when the study meets those thresholds.

## Reproduce the engineering checks

Use a fresh temporary directory because pytest clears its base directory.

```sh
uv run --locked --extra dev ruff check src tests scripts/check_preview.py scripts/preview_study.py
uv run --locked --extra dev ruff format --check src tests scripts/check_preview.py scripts/preview_study.py
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_preview_readiness.py tests/test_preview_study.py --basetemp=../new-md023-evidence
git diff --check
```

Open both generated `preview-*.html` files under the temporary directory in
a local browser. Never serve them or add them to the public package.
Each contains rendered responses from the isolated preview launcher using
a synthetic identity double. The 22 states per language span sign-in through
return and review at 320, 390, 768 and 1280 CSS pixels. Expect 88 frames,
700 visible control instances, 108 forms, 100 offline checks and no failures
per language in Edge. Counts can vary with browser rendering. Check collapsed
and expanded views. Contrast samples exclude gradients, translucent layers
and artwork. Simulated offline events check retention before submission.
Run the [public story harness](PHASE-1.md) separately.

## Local evidence · 30 December 2026

Windows, Edge 159.0.4402.78, Python 3.12.16, SQLite 3.53.1, uv 0.13.7,
Ruff 0.17.6, mypy 2.4.1 and pytest 9.2.0. Local commands reused the locked
environment offline. The Windows test runner used an external asyncio
wake-up pipe adapter. Ruff and format passed. Mypy passed 28 files.
The focused regression ran 2,847 tests across workspace, identity, role
inventory, security, sources, discovery, planning, public experience,
recovery and study scoring. All passed with the existing Starlette
TestClient deprecation warning.

Edge initially found short selects and a short consent label. After correction
both languages passed with 5,576 solid-background contrast samples in total.
A separate Edge keyboard harness used rendered pages and forwarded captured
forms to a local test client. After an initial browser timeout, a fresh
target completed sign-in, intake, reopening a draft, network edit, comparison,
save, opening reconciliation and logout. English ran at 1280 px and Arabic
with reduced motion at 320 px for intake and 360 px for planning. Sampled
accessibility trees reported no unnamed buttons, text boxes, combo boxes or
links in those paths. Human assistive-technology checks remain open.
The 12-file static export verified independently and the public harness passed
24 views, 384 material changes and 336 scene checks.

The initial timing loop exceeded the default 120 workspace requests per
minute. The repeat kept the limiter unchanged. The p75 values below are the
seventh ordered duration from nine sequential local FastAPI TestClient GETs
per page and language with a signed-in operator, SQLite and the synthetic
clock. They exclude browser rendering, network and provider latency.

| Surface | English p75 (ms) | Arabic p75 (ms) |
| --- | ---: | ---: |
| Supply | 9.4 | 9.3 |
| Need | 10.5 | 8.9 |
| Single road case | 14.9 | 12.5 |
| Network | 21.0 | 23.5 |
| Trial ledger | 12.7 | 12.0 |

On a **separate, empty migration database**, run Alembic `heads`, `upgrade head`,
`downgrade base`, `upgrade head` and `check`. SQLite returned a single head
`z3e4f5a6b7c8` and no pending changes. Destructive downgrade belongs only on
a throwaway database. Check both Linux jobs including PostgreSQL on the PR.

## Invitation rehearsal and rollback

1. Follow the [private preview runbook](../md022/PHASE-5.md) for the dedicated
   host, origin and isolated fixture. Keep public self-registration disabled.
   Set `CRR_INVITED_PREVIEW=1` before startup. Initialize once with
   `scripts.nazmak_preview init`, then run `check`. A stale fixture needs
   a separate fresh file. Preserve the original for rollback. Never use
   Alembic or the developer launcher on the private preview fixture.
2. The local suite rehearses separate grants, private drafts, origin checks,
   self-review denial, duplicate submissions and immediate withdrawal.
   Before invitations, separately authorize and verify the actual HTTPS
   proxy, trusted origin, restricted provider, email flow, grant and revoke
   on isolated accounts. Check that an uninvited account remains pending
   and no integration key appears.
3. After approval, observe one person per role before filling the remaining
   slots. Include Arabic-first and keyboard users. Check browser zoom at
   200% and 400%, real phone touch, VoiceOver or TalkBack and NVDA, focus
   order, long translated labels, contrast over artwork, reduced motion,
   slow connections and sign-in expiry. Require core actions without
   hover or dragging. Pause on lost edits, incorrect results, permission
   failures, inaccessible actions or misunderstood forecasts.
4. Stop invitations first. Revoke affected memberships and verify old
   sessions and writes fail. Restart the same build with the flag set to
   `0` to restore the prior interface. The flag alone does not revoke access.
   The on/off/on test checks that stale draft and plan posts fail during
   rollback and previously saved work reopens unchanged after reactivation.
   Reopen only after review and separate approval.

Public deployment, live providers, confidential data, commercial decisions,
founder acceptance and real operations remain separate decisions.
