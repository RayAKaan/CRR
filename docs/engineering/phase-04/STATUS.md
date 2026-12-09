# Programme Phase 4 engineering ledger

Directive 005 authorizes independent foundation work. Entry on 2026-12-09 was main `3ea7eb09fffd00380185aa7b9b2f9a15dc8f7e6a`, with both [main CI jobs](https://github.com/RayAKaan/CRR/actions/runs/48152542778) passing and no open PRs. The previous Phase 1 worktree remains intact. Use the separate `engineering/phase-04` worktree and protected main merge workflow.

| Checkpoint | Disposition and evidence |
|---|---|
| CP0 | Verified. PRs #38, #39 and #41–#46 occur on main. Phase 1 trees for #40 and #41 match. No main drift after #46 at entry. |
| CP1 | [Partial acceptance](PHASE_03_RATIFICATION.md). Specific normative and activation approvals remain open. |
| CP2–CP4 | Verified locally. Locked clean environment, working bootstrap, preserved quality checks, structural design validation, live migrated PostgreSQL. |
| CP5 | Existing concurrency and integrity verified for tested paths. [PG3 register](postgres_evidence.csv) records partial and held cases. |
| CP6 | Existing CI-01/CI-02 preserved and exactness tests pass. CI-03 held. |
| CP7–CP8 | Existing security suite and live revocation/replay and atomicity checks pass. Immutable actor-bound replay, new locking and retry semantics held. |
| CP9 | Readiness and request telemetry verified, with operational configuration and deployment dependencies documented. |
| CP10 | Local PostgreSQL 16.2 backup and restore verified for synthetic data. |
| CP11 | Synthetic reservation, scheduling, execution and planning rehearsed; no physical activity. |
| CP12 | Local acceptance and [evidence](FOUNDATION.md) recorded. Remote CI, review eligibility and main verification remain publication gates. |
| CP13 | [Handoff prepared](PHASE_05_HANDOFF.md). Phase 5 entry is held pending separate authorization and applicable decisions. |

Continue with CP12: verify the published head and check runs against the locally tested tree, obtain any required reviews, inspect merge eligibility, and record the exact merged main SHA if eligible. Route unresolved Phase 3 decisions to their owners in parallel. Live operations and external provider activation require separate approval.

## Publication checkpoints

[PR #47](https://github.com/RayAKaan/CRR/pull/47) targets `main`. Compare the current PR head and its checks with the published commit metadata before merging.

| Checkpoint | Published commit |
|---|---|
| CP0–CP1 | `793c5a80244fa60f7fcfa04ddb8527b02e483d51` |
| Independent environment, PostgreSQL and operations implementation | `4886613ef31a89bae78f9b16d0a8962c0ad154c0` |
| Acceptance evidence and gated handoff | `7c3981c534280845bb467e73f08bebc2ed14889e` |
