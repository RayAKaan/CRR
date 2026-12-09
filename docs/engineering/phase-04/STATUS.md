# Programme Phase 4 engineering ledger

**Independent engineering foundation integrated; formal phase acceptance remains review-gated.** Directive 005 authorizes independent foundation work. Entry on 2026-12-09 was main `3ea7eb09fffd00380185aa7b9b2f9a15dc8f7e6a`, with both [main CI jobs](https://github.com/RayAKaan/CRR/actions/runs/48152542778) passing and no open PRs. The previous Phase 1 worktree remains intact. Use the separate `engineering/phase-04` worktree and the verified main merge workflow.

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
| CP12 | Local [acceptance evidence](FOUNDATION.md) and exact-head CI verified. PR #47 merged to main and the fetched tree matched the tested PR. Independent founder and technical-lead phase acceptance remains open. |
| CP13 | [Handoff prepared](PHASE_05_HANDOFF.md). Phase 5 entry is held pending separate authorization and applicable decisions. |

Directive 005A confirms the existing engineering foundation against P04. The next gate is independent acceptance of the Phase 4 record and a signed P3-N02 decision on canonical input/output basis. Review P3-N01 first for any authority changes. [Phase 5 entry](PHASE_05_HANDOFF.md) requires a subsequent directive. External and operational activation gates remain unapproved.

## Publication checkpoints

[PR #47](https://github.com/RayAKaan/CRR/pull/47) was merged to `main`. The table identifies the tested branch and merge commits.

| Checkpoint | Published commit |
|---|---|
| CP0–CP1 | `793c5a80244fa60f7fcfa04ddb8527b02e483d51` |
| Independent environment, PostgreSQL and operations implementation | `4886613ef31a89bae78f9b16d0a8962c0ad154c0` |
| Acceptance evidence and gated handoff | `7c3981c534280845bb467e73f08bebc2ed14889e` |
| Bootstrap persistence ordering and final implementation head | `d80a671eb3a1e950cb0134e2b2a025c14074602e` |
| Phase 4 foundation merge on main | `3b8968af72d57ad7aac62c9deca4cf969efff8b1` |

The [PR run](https://github.com/RayAKaan/CRR/actions/runs/48300810144) and [head push run](https://github.com/RayAKaan/CRR/actions/runs/48300798436) passed both jobs. The [main push run](https://github.com/RayAKaan/CRR/actions/runs/48301107920) provides the post-merge check receipt. The merged main tree is `412c536e9ddb1accece2407b8ab6d4def44a0b48`, matching the independently fetched PR tree. No effective main branch rules or requested PR reviewers were reported by GitHub for the compatible foundation change. The independent approval gates for Phase 3 contracts and formal programme acceptance are tracked separately.


## Directive 005A closure review, 2026-12-09

| Checkpoint | Disposition |
|---|---|
| CP0 | Verified starting main `a4c272de4fce78674a23e8b645aa3c075a6e1842`, merged #47/#48 to main, both [post-merge jobs](https://github.com/RayAKaan/CRR/actions/runs/48301596883) green, no open PRs on entry. |
| CP1–CP7 | [Decision sheet](005A_DECISION_SHEET.md) and [remaining work](005A_REMAINING_WORK.csv) reviewed in directive order. Found a current Opportunity mixed-unit mismatch, kept the linked commercial quantity change behind P3-N02, and did not change normative files. |
| CP8–CP9 | No additional production foundation defect requiring an independent change was demonstrated. Added discovery boundary coverage without modifying the v1 implementation. See the final validation receipt below. |
| CP10–CP12 | The integration PR records the exact tested head, merge and post-merge checks. Phase 3 remains partially accepted and Phase 4 foundation is engineering-complete. Required independent phase sign-off remains open. The [Phase 5 handoff](PHASE_05_HANDOFF.md) governs the next entry. |

### Operational foundation acceptance

Existing `/health` indicates process liveness; `/ready` probes database reachability with a generic 503 on SQLAlchemy failure. Neither measures lane readiness. Application request logs use a server-generated trace, route template, status and duration; review proxy, access logs and credential handling separately before deployment. Bootstrap flushes dependencies before their foreign-key consumers inside one transaction. The locked v1 baseline, SQLite and PostgreSQL migrations, PostgreSQL stock/transaction contention, revocation, rollback and synthetic backup/restore are evidenced in [FOUNDATION](FOUNDATION.md). The recovery exercise establishes no deployment RTO/RPO. Existing ordinary negatives for tenant isolation and malformed quantities remain in force.

No foundation blocker was identified in the reviewed Linux reference environment. The inherited TestClient deprecation warning is compatibility debt. The PostgreSQL CI image tracks major 16; local measurements cite patch 16.2, and patch parity with CI is not assumed. Deployment probe/connect budgets and log sinks require target configuration and rehearsal. Windows parity, scope-specific SLA, recovery policy and real activation remain outside this engineering closure. P3-N01–N05 remain technical approval gates and P3-X01–X03 remain external gates.

### Final validation receipt

- `uv lock --check` and `uv sync --locked --extra dev` passed in the existing Linux/Python 3.12.16 environment; the previously verified clean installation and pinned dependency audit remain applicable. API construction and packaged CRR-UNITS-0.1 import passed.
- The repository Ruff lint and format checks and scoped mypy passed. Ordinary pytest passed 259 tests with 12 expected PostgreSQL skips and one inherited TestClient warning. The isolated quantity experiment passed 13/13. The two new direct-discovery cases are included in 259.
- Existing verified PostgreSQL evidence comprises the 12 live checks and migration/restore receipts in [FOUNDATION](FOUNDATION.md). Current exact-head PostgreSQL and migration checks are tracked on the [Directive 005A integration PR](https://github.com/RayAKaan/CRR/pulls?q=is%3Apr+head%3Aengineering%2Fdirective-005a).
- Matrix row coverage, documentation links and Git whitespace verified. Approved normative files, production application code, dependencies and migration revisions are unchanged.
