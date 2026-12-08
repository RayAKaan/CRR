# Directive 004 repository baseline

CP0 verified on 2026-12-08. Origin is RayAKaan/CRR. Fetched `origin/main` and verified `154590fa7cce1a2921a959ff1baa978ab4b4117c`. The previous clean Phase 2 worktree and older research worktree were preserved. Phase 3 started in a separate clean worktree on `engineering/phase-03`. There were no open PRs, remote Phase 3 branches, or Phase 3 records on main. The [post-merge CI run](https://github.com/RayAKaan/CRR/actions/runs/48071473348) reported both jobs passing.

| PR | Actual target | Merge commit | Content check |
|---|---|---|---|
| [#38](https://github.com/RayAKaan/CRR/pull/38) | `main` | `0478c9aba04cb64662cab48886bd567ef822da98` | Verified ancestor of main |
| [#39](https://github.com/RayAKaan/CRR/pull/39) | `main` | `dcddee54a7ab3cd69ed6f39b6a8ecd3a9fc2e8ce` | Verified ancestor of main |
| [#40](https://github.com/RayAKaan/CRR/pull/40) | `research/phase-00` | `982ccadf8dd7c802249b96f5049a30acbb1de898` | Phase 1 package matched #41 at integration |
| [#41](https://github.com/RayAKaan/CRR/pull/41) | `main` | `36625345d5336cac02d90920d1144231c837ac14` | Verified ancestor of main |
| [#42](https://github.com/RayAKaan/CRR/pull/42) | `main` | `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3` | Verified ancestor of main |
| [#43](https://github.com/RayAKaan/CRR/pull/43) | `main` | `154590fa7cce1a2921a959ff1baa978ab4b4117c` | Verified ancestor of main |
| [#44](https://github.com/RayAKaan/CRR/pull/44) | `main` | `9c4ebb1187ebbc6be5efc72a95aaa565026f06e4` | Runtime and regression files reached main |
| [#45](https://github.com/RayAKaan/CRR/pull/45) | `main` | `42244b9c25a21f764119a36b3888b9d7f019430c` | Runtime and regression files reached main |

All eight merge commits are ancestors of the baseline. `git diff --quiet 982ccad 3662534 -- docs/product/phase-01` passed. `git diff --quiet 42244b9 HEAD -- src tests .github migrations` passed at entry. Main matches the reported Phase 2 end commit exactly. Reuse the [Phase 1 closure](../../product/phase-01/PHASE_01_CLOSURE.md), [Phase 2 acceptance](../phase-02/PHASE_02_ACCEPTANCE.md), and [Phase 3 entry handoff](../phase-02/PHASE_03_HANDOFF.md). The 234 ordinary tests, one skip, one warning and one passing PostgreSQL concurrency case are inherited evidence. No local rerun was needed for CP0; broader PostgreSQL contention remains unverified.

Reviewed root [AGENTS](../../../AGENTS.md), the programme roadmap and status, specification precedence and amendment scope, the decision/gap/backlog registers, and the route handoff. Use the Phase 2 source mappings as the authoritative audit snapshot. New validations in Phase 3 concern contract or runtime deltas. The scope of the prior Phase 0 research limitations remains recorded in Phase 0.
