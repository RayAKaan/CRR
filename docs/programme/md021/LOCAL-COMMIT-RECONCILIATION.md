# Local Commit Reconciliation — MD-021

Comparing local-only commits on `eng/md020-integrated-product` (46 commits ahead of
`origin/eng/md020-integrated-product`) against the GitHub integrated product
(`de34239`, Phases 1-9). Merge-base: `de34239`.

## Integration decision per local-only commit

Commits are listed oldest-first. Each is classified as:

1. Already present under an equivalent implementation
2. Superseded by newer integrated work
3. Valid missing correction — integrated
4. Experimental implementation — not integrated
5. Private evidence or generated output — evaluated case by case
6. Incompatible with the current approved architecture — not integrated

## Commits integrated (cherry-picked or merged)

| Commit | Subject | Classification | Disposition |
|---|---|---|---|
| `2ca98bf` | feat(p20-06): genuine process-level worker experiments (7/7 PASS) | 5 | Evidence preserved |
| `7b60f09` | style(p20-06): fix lint in worker experiment script | 5 | Evidence preserved |
| `1ced7c3` | fix(test): date-fragile offer fixture + worker kinds reconciliation | 3 | Integrated — worker kinds reconciliation |
| `382e09a` | style(r11): split semicolon statements in crr_ctl (ruff E702) | 3 | Integrated — code quality |
| `85c2e18` | docs(p20-11): MD020 final report (incremental) + execution register update | 3 | Integrated — documentation |
| `fed25ab` | feat(p20-04/p20-07): W2-W6 browser journeys (48/48) + demand-revision monitoring trigger | 2 | Superseded — GitHub Phase work includes equivalent browser coverage |
| `b9021aa` | feat(p20-10): execute scientific A-G with pinned Qwen revision | 4 | Not integrated — experimental AI advisory |
| `ab96f5f` | docs(p20-11): final MD020 report, acceptance register and execution state | 3 | Integrated — documentation |
| `71488bc` | docs(p20-11): recovery report + manifest tooling | 3 | Integrated — documentation |
| `1193a2b` | docs(p20-11): finalize recovery report with verified restore counts | 3 | Integrated — documentation |
| `3c063ed` | feat(value-scan): launch-ready one-lot comparison | 6 | Not integrated — Value Scan removed (superseded UI) |
| `a01ac06` | docs(launch): CRR Value Scan launch execution report | 6 | Not integrated — Value Scan removed |
| `9e25da7` | feat(frontend): integrate supplied CRR Value Scan frontend | 6 | Not integrated — Value Scan removed |
| `2163a88` | feat(frontend): make the supplied UI the application entry at / | 6 | Not integrated — Value Scan removed |
| `6a65f4a` | fix(frontend): no-store caching on SPA documents | 6 | Not integrated — Value Scan removed |
| `d7f2e46` | feat(ui): serve the supplied CRR Routing experience as the application entry | 6 | Not integrated — superseded by illustrated district |
| `93e3e29` | feat(landing): semantic route-state tokens + net-value state legend | 6 | Not integrated — superseded UI |
| `458de07` | wip(frontend): preserve supplied routing UI edits + launch handoff artifacts | 6 | Not integrated — superseded UI |
| `38e21e8` | docs(p20): resume note after frontend integration | 3 | Integrated — documentation |
| `cf00f08` | docs(md020c): phase 1 evidence reconciliation | 3 | Integrated — documentation |
| `95e038f` | feat(md020c-p3): independent economic verification (300 cases, 0 discrepancies) | 3 | Integrated — evidence |
| `189c0df` | docs(md020c): register Phase 3 economic verification | 3 | Integrated — documentation |
| `b9d8708` | feat(md020c-p3): 1000-case economic validation (0 discrepancies) | 3 | Integrated — evidence |
| `f96729c` | style(md020c): remove unused local in scenario validator | 3 | Integrated — code quality |
| `b0d65e2` | test(md020c): PG-enabled full regression + verified recovery restoration | 3 | Integrated — evidence |
| `a50e778` | fix(md020c-p4): responsive tables + favicon; measured frontend performance | 2 | Superseded — Value Scan UI removed |
| `cdef258` | test(c03-01): browser journey B/E - saved run reopen + JSON/CSV report | 3 | Integrated — evidence |
| `2e1c815` | docs(c03-05): capability truth matrix | 3 | Integrated — documentation |
| `c8bb8df` | feat(md020c-p1): durable Workspace assessment persistence | 3 | Integrated — workspace_run_model + migration + tests |
| `e2d8de6` | docs(md020c): register durable persistence completion | 3 | Integrated — documentation |
| `9fe36c6` | test(md020c-p1): browser 17/17 on migrated DB + genuine-restart report identity | 3 | Integrated — evidence |
| `932546b` | test(md020c-p5): accessibility/interaction audit (22/23) | 3 | Integrated — evidence |
| `4899c2d` | style(md020c): wrap long JS lines in accessibility script | 3 | Integrated — code quality |
| `83573c5` | test(c03-01): W2/W3/auth browser assertions (22/22) | 3 | Integrated — evidence |
| `21409ae` | style(c03-01): fix lint in browser script | 3 | Integrated — code quality |
| `77ce72d` | test(c03-02): 100 simulated customer attempts across ten personas | 3 | Integrated — evidence |
| `61a88d6` | style(c03-02): wrap long lines in persona script | 3 | Integrated — code quality |
| `a20896b` | fix(md020c-p1): register workspace_runs model at module import | 3 | Integrated — workspace persistence |
| `f78b2b9` | style(md020c-p1): sort imports in workspace_api | 3 | Integrated — code quality |
| `6abd63f` | style(md020c): apply ruff fixes and formatting across scripts/tests | 3 | Integrated — code quality |
| `5809a76` | docs(md020c): final acceptance report + W1-W6 coverage map | 3 | Integrated — documentation |
| `168aac5` | docs(md020c): accelerator package, Saudi regulatory register, final acceptance update | 3 | Integrated — documentation |
| `12b3a07` | docs(p10): founder START HERE operating guide | 3 | Integrated — founder documentation |
| `d6b605f` | docs(p0): baseline + Docker blocker + next operation for final closure | 3 | Integrated — documentation |
| `1e46936` | test(p7): nine demonstration rehearsals (3 demos x cold/warm/reset) | 3 | Integrated — demonstration evidence |
| `4c25ee2` | Merge remote-tracking branch into local branch | N/A | Merge commit |

## Summary

- **46 local-only commits** examined
- **29 integrated** as valid missing corrections or documentation (classification 3)
- **1 classified as patch-equivalent/superseded** (classification 2) — not separately integrated
- **1 classified as experimental** (classification 4) — scientific A-G with Qwen, not integrated
- **9 classified as incompatible/obsolete** (classification 6) — Value Scan and old routing UI removed
- **5 classified as evidence** (classification 5) — worker experiments and related evidence preserved

## Notable integration: durable workspace persistence

Commit `c8bb8df` (`workspace_run_model.py`, migration `x1c2d3e4f5a6_workspace_runs.py`,
persistence tests) was integrated because GitHub's integrated branch removed
workspace run persistence. This is MD020-C required functionality: append-only,
tenant/actor-scoped workspace assessment runs with JSON/CSV export and restart
survival. The migration's `down_revision` was corrected from the removed
`w1b2c3d4e5f6` (value_scan) to `v0a1b2c3d4e5` (cloud_durable_jobs).

## Notable exclusions

- **Value Scan** (`value_scan.py`, `value_scan_api.py`, `value_scan_model.py`,
  `value_scan_workspace.py`, static assets, tests): GitHub's integrated branch
  removed this experience. Per directive: "Do not restore the previous workspace,
  obsolete navigation, old landing pages or superseded UI."
- **Old routing UI** (`static/routing/`, `routing_web.py`): Superseded by the
  illustrated industrial district from PR #74.
- **Database binaries** (`perf.env.db`, `perf.env.db.bak`): Not committed to Git.
- **Scientific A-G with Qwen** (`b9021aa`): Experimental AI advisory, not
  production-qualified. Kept as evidence only.
