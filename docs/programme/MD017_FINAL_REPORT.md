# CRR — MASTER DIRECTIVE 017: DEFINITIVE CORE SOFTWARE ENGINEERING COMPLETION, VERSION 1 RELEASE AND PERMANENT HANDOFF PACKAGE

Date: 2026-12-10 (Asia/Calcutta). Classification: GOV-017-SF-01.
**Production activation NOT authorized. Industrial operations NOT authorized. No MD018.**

## 1. Executive verdict

The supported deterministic CRR Version 1 product is **complete and verified within its
synthetic/dev/disposable scope**: canonical infrastructure, computational kernel (forward/inverse
assessment, direct/1-step/2-step routing, exact Decimal arithmetic, economics with PARTIAL/UNKNOWN
disclosure, bounded optimization with proof classification, counterfactuals, forced-truncation
disclosure), direct commercial coordination through reconciliation, Jev provider-independent
architecture with deterministic fallback, authenticated Workspace, developer APIs with a working
independent stdlib HTTP client, real PostgreSQL 18.6 assurance (487/0/0), reproducible locked
installation, network-served staging, restart persistence, and record-level backup/restoration.
The hardened authoritative 38-stage demonstration is **36 PASS / 0 FAIL / 2 BLOCKED**.
Real Laya inference (stages 8, 33) remains **BLOCKED** on this ~2 GB host (MemTotal 2,030,376 kB)
and founder source-code delivery remains **prepared-but-inaccessible** (verified recovery bundle,
no transfer channel; GitHub publication blocked, api.github.com 403 unauthenticated).

## 2. Exact MD016 predecessor (CP00 — verified against live repo)

Branch `release/crr-rc1-integration`, HEAD `f4afae541452b60b26178b663ff8a2a15e808565`,
tree `41c2c2418d3b66b5ed77420059825296a0c62634`, parent `a8336c02fecc35f016f14ca83e691a9392128f24`,
clean tree, remote main `2a782b1ac4b81b076b277e165e7bbfd5af172ba8`, **40 unpublished commits** —
all exactly as reported.

## 3. Exact final release identity (MD017 work so far)

Branch `release/crr-v1-candidate` (created at MD016 HEAD). Current HEAD at report time:
`828bf363f93b3f5ed4bb8bd122cd814280733b8b` (independent computational client + evidence).
Earlier MD017 commits: `84b6d55a652f7e217829936e1ef7b64ca33db616` (hardened 38-stage demo).
Unpublished commits over origin/main: **43**. Working tree clean at each commit.

## 4. Complete development ancestry

MD001–MD016 history preserved unchanged (bundle `/home/user/mvp17-recovery/crr-md017.bundle`
contains `--all` branches; restore-verified: clone → checkout `release/crr-v1-candidate` → HEAD
`f4afae5...` / tree `41c2c241...` / 40 commits). No history rewritten; no unpublished commit discarded.

## 5. Founder possession (CP04/CP05/CP135)

`/home/user/mvp17-recovery/` = git bundle (all branches) + 40 ordered patches + REFS.txt +
SHA256SUMS (4/4 OK) + DELIVERY.txt. Restoration into a fresh clone verified (exact HEAD/tree/count).
Classification: **prepared-but-inaccessible** — a local path is not handoff; no authorized transfer
mechanism exists from this workspace. Required founder action: any founder-controlled channel.

## 6. GitHub publication (CP134)

**BLOCKED.** `git ls-remote` works (remote main `2a782b1a...`); `api.github.com/user` → 403
unauthenticated. No credentials may be requested via chat; no further unauthenticated attempts.
Exact founder-side command prepared in MD016_CP89 §B.

## 7. CI results

Local gate equivalent (real PG 18.6, `CRR_DATABASE_URL` + `CRR_TEST_POSTGRES_URL` set):
**487 passed, 0 failed, 0 skipped** (93.63 s). Ruff clean on all new/changed files.

## 8–10. Scope, exclusions, canonical domain

See `MD017_V1_SCOPE.md` (capability groups A–J with dispositions) and
`MD017_REQUIREMENT_EVIDENCE_MATRIX.md` (R01–R33 with classifications). Canonical domain and
invariants verified per CP06/CP07; the MD016 "1 skipped" (CP03) was resolved: the skip is
`CRR_DATABASE_URL`-gated (`test_postgresql_parallel_successor_creation_has_one_winner`); with the
env set and a migrated PG DB it **passes** — 487/0/0 reproduced, so PG assurance is fully
reproduced, not skipped.

## 11–23. Computational kernel & coordination (Packages 1–2)

Hardened CP73 demo (`scripts/demo_md016_38.py`, commit `84b6d55`): stages 4–6 now use **real
authorized POST intake commands** with persisted-field assertions (not GET-of-seed); stage 7 does
a real `PUT` catalogue definition (201) + GET (200, rev 1) + knowledge_revision in assessment
provenance; stage 13/14 assert the **UNKNOWN_QUALITY mandatory block with empty ranking and full
exclusion list** (not a permissive status check); stage 19 compares stored canonical state
before/after; stage 20 forces `truncated=true` with `max_returned=1` and asserts counts; stage 21
shows FRESH → STALE with `DEMAND_VERSION_CHANGED`; stages 24/26/28/29/30 assert stored quantities,
reported≠verified, PARTIAL determination (reported 20.000 / claimed 20 / verified 18 /
unresolved 2), correction identity, and reconciliation result fields; stage 31 uses real
`derive_observations` over tenant records with cross-tenant refusal; stage 37 verifies restored
record identities and exact quantities (res 20.000, rst 100.000, alembic head) — not just counts.

## 24–34. Transformed workflow decision package (CP28–CP35)

**BLOCKED_DECISION** — P3-N01/N03/N05 remain held (authoritative definitions recovered from
`docs/engineering/phase-04/005A_DECISION_SHEET.md`; P3-N02 adopted; P3-N04 limited to Decision E's
synthetic scope). No transformed canonical implementation was created; no hidden ledger. The
exact decision package from MD016 CP89 §transformed contracts stands; founder approval required
per contract A–F before any implementation.

## 35–37. Jev / real model (Package 3)

Provider architecture, task/model registries, qualification lifecycle, kill switch, deterministic
fallback: VERIFIED (MD013 24/24; CP73 stages 9, 31–34; independent client step 12 exercises the
TASK_NOT_QUALIFIED refusal contract). **Real Laya inference: BLOCKED_EXTERNAL** — host
MemTotal 2,030,376 kB; all load configs OOM (MD015 CP09 anon-rss 1,280,828 kB; mmap also OOMs).
Artifact provenance verified (sha256s in MD016 CP89 §C). No repeated failing configs; no paid
compute. Stages 8/33 stay BLOCKED.

## 38–46. Product & developer services (Package 4)

`examples/computational_client.py` (commit `828bf36`, ruff clean, captured run evidence):
12/12 steps over real HTTP — auth, intake, assessment (DIRECT+TRANSFORMATION, 69 candidates),
optimize, scenario (hypothetical, non-mutating), opportunity create → revalidate **FRESH**,
workflow graph (offers/agreements/reservations/transactions/executions/operations/verification),
intelligence task discovery, advise refusal contract. Zero CRR imports (stdlib only).

## 47–56. Production engineering (Package 5)

Real PG 18.6 disposable assurance, alembic head `h1a2b3c4d5e6`, concurrency single-winner test,
pg_dump→pg_restore with record-level verification, restart persistence via real uvicorn
subprocesses (8378/8379), `uv lock --check` exit 0, network-served staging — all VERIFIED in
CP73 stages 1–3, 35–38 and the 487/0/0 gate.

## 57–64. Demonstration & regression (Package 6)

Authoritative 38-stage matrix: **36 PASS / 0 FAIL / 2 BLOCKED** (8, 33 — host RAM), denominator
preserved. Assertion audit (CP115) corrected: always-true conditions, permissive status sets,
GET-substituted-for-create, boolean-only non-mutation, count-only restore — all fixed in
`84b6d55`. Whole-system regression: 487/0/0.

## 65–80. Quantitative evidence

- Branch `release/crr-v1-candidate`; HEAD at report `828bf363f93b3f5ed4bb8bd122cd814280733b8b`
- Unpublished commits over origin/main: 43 (published: 0 new; remote main unchanged `2a782b1a...`)
- Changed files this directive: `scripts/demo_md016_38.py`, `examples/computational_client.py` (+evidence), 3 docs
- New/modified migrations: 0
- Ordinary tests: 487 passed / 0 failed / 0 skipped; PG tests executed: all (incl. concurrency winner)
- 38-stage demo: 36 PASS / 0 FAIL / 2 BLOCKED / 0 N/A
- Real model configs loaded: 0 (BLOCKED); inference cases: 0 (BLOCKED); peak model memory: NOT MEASURED (host)
- Backup/restore: pg_dump exit 0, pg_restore exit 0, record identities verified
- Source delivery: prepared-but-inaccessible; GitHub publication: BLOCKED (403)
- Release-blocking defects remaining: 0 confirmed

## 81–100. Final readiness matrix

Deterministic core, knowledge (synthetic), computation, exact arithmetic, economics, optimization
(declared-model), counterfactuals, search coverage, direct coordination, execution/evidence,
verification, reconciliation, Jev architecture, Workspace, developer APIs, observations, PG,
security, performance (bounded), reliability, deployment (private), recovery: **VERIFIED
(synthetic scope)**. Transformed coordination / capacity commitment: **BLOCKED_DECISION**.
Actual model integration/replacement/qualification: **BLOCKED_EXTERNAL**. Founder possession:
**prepared-but-inaccessible**. Independent/commercial/regulatory/operational validation:
**NOT STARTED (separate workstreams, not authorized here)**.

## 101–110. Dependencies & exact founder actions

D1 transfer channel (bundle verified), D2 GitHub token outside chat, D3–D5 ≥8 GB host for real Laya,
transformed contracts A–F explicit approval. All in `MD016_CP89_FOUNDER_ACTION_PACKAGE.md` (updated
identities here) — one consolidated package; no vague blanket approval requested.

## 111. Final core software engineering closure verdict

**Deterministic engineering closure: COMPLETE** within GOV-017-SF-01 synthetic scope, subject to
bounded founder acceptance of the exact candidate above. Configuration B (intelligence-enabled)
remains **PENDING** on hardware. Source-code delivery remains **BLOCKED** pending a founder
channel. Stop condition honored: no MD018; future work only via confirmed defects, security,
approved contracts, or customer evidence.

## Addendum — CP63/CP78 increment (post-b613a08, commit bcb9c09)

- **CP63 (Workspace gap inventory, partial):** audited the integrated Workspace pages against
  committed source (`src/crr/workspace_api.py`): dashboard lists tenant-scoped resource states,
  ACTIVE demands, ACTIVE capabilities; `/workspace/enter` creates synthetic states/demands/
  capabilities with `CRR_WORKSPACE_SYNTHETIC_DEMO` provenance; `/workspace/run` executes a
  read-only assessment with disclosed economics; `/workspace/coordination` shows recomputed
  freshness verdicts + workflow object counts. Gaps closed this increment: the assessment API now
  returns the documented 64-hex `candidate_set_fingerprint`
  (`src/crr/assessment_api.py`), and the independent client no longer recomputes placeholders.
- **CP78 (client audit, partial):** `examples/computational_client.py` hardened — asserts the
  server-computed whole-set fingerprint; refuses to create an opportunity from an
  infeasible/rejected candidate (explicit FAIL, not skip); required steps fail loudly instead of
  skipping on auth errors; added demand-first (inverse) assessment and synthetic-verification
  ledger retrieval (well-formed 404 NOT_FOUND = empty ledger, not a failure). Run evidence:
  13/13 required steps pass, opportunity revalidate verdict FRESH, advise deterministic
  TASK_NOT_QUALIFIED fallback. PG regression after the change: **487 passed, 0 failed, 0 skipped**
  (92.29s). 38-stage demo unchanged: **36/38 PASS, 2 BLOCKED (stages 8, 33)**.
- New HEAD: `bcb9c09da802e8c54cc45e7465e2564f7a3060d2`, tree
  `b8f574d1d44f1885787512b6961dc6122512531f`, **44 unpublished commits** over origin/main.
  Recovery package refreshed and restore-verified at this HEAD.
