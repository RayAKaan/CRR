# CRR MD014 Final Report — Integrated Production-Engineering Baseline

Date: 2026-12-10 (Asia/Calcutta). Branch: `feat/mvp-14-production-engineering`,
HEAD `d65b136` (commits `9d26068`, `e871d57`, `e42667e`, `d65b136` over `fe55036`), rooted at MD013 tip
`fe550360d152b9baa0a4abec7cd9bb7a9f239705` (tree `0338dbf4…`).
Scope: GOV-014-SF-01. **Development acceptance ≠ production acceptance.
Production activation is NOT authorized. Founder acceptance is NOT claimed —
it is requested separately against the exact final SHA (§82). Commercial
discovery is separate.**

## 1. Baseline (CP00–CP04)

- CP00 PASS: branch created from `fe55036`; MD013 recovery bundle
  `/home/user/mvp13-recovery` re-verified **6/6 sha256 OK** (before and after
  the JuiceFS mount incident — see §9).
- CP01 PASS: `git diff f8fcfdd..4272c72` docs-only (+199); `4272c72^`=f8fcfdd;
  `730df15`="MD011 assurance corrections"; MD013 commits `fc8f05f, 3972fd2,
  434306f, fe55036`.
- CP03 PASS: `pytest tests -q` → **460 passed / 27 skipped / 0 failed**
  (78s, `/home/user/.venv`); reproduced earlier in a disposable `/tmp` clone
  at 442 passed before the MD014 patches. Skips = PG-env-gated tests
  (`CRR_DATABASE_URL`/`CRR_TEST_POSTGRES_URL`). `ruff check src tests` clean;
  `mypy` (mypy.ini, 28 files) clean; OpenAPI 72 paths.
- CP02/CP04: carried from MD013 records; no new claims.

## 2. Real Laya gate (CP06–CP17) — honest verdict

- CP06 PASS: pins re-verified — `model.safetensors` 842,609,210 B sha256
  **891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c** OK;
  weights identical at `main` ed6524f5… and SDK pin 55cf4c4e…; SDK laya 0.6.0
  PINNED_REVISIONS; Apache-2.0.
- CP07 PARTIAL: license + upstream source reviewed (VegaML/torch coupled, no
  server components; adapter uses `vegaml=False`); **PyPI wheel-vs-source
  provenance review NOT completed** (open item, not claimed).
- CP08 PASS: isolated env `/home/user/.cache/laya-env` + pinned HF snapshot
  `/home/user/.cache/hf-laya` (no re-download; `HF_HUB_CACHE` set).
- **CP09 BLOCKED — NOT completed**: kernel OOM-kill
  (`anon-rss:1280828kB` vs MemTotal 1,982 MB) during Classic EN load; bf16 did
  not help; multilingual probe result UNKNOWN. **No inference completion is
  claimed anywhere in this report or the code.**
- CP10 BLOCKED (parity needs real inference both sides). CP11 PASS (real
  tokenizer, no model): classic vocab 50,368, tokenizer.json 3,583,228 B sha256
  `6c8aaa9a…`; multilingual vocab 256,000; Arabic tokenizes (normalization
  noted; **no completed-localization claim**). CP12 PASS A–F (mechanism tests
  with a local stub; no weights loaded; startup never imports `laya`; unknown
  provider key fails closed; kill switch never touches the deterministic
  core). CP13/CP14/CP16 BLOCKED (no real inference → no real eval,
  calibration, or benchmark; archived upstream numbers NOT reported as CRR
  results). CP15 structure-only (no fine-tuned checkpoint exists or is
  claimed). **CP17: NOT QUALIFIED beyond synthetic dev; Laya models remain
  PROPOSED/ADMITTED_DEV.**

## 3. Intelligence security audit (CP18–CP22) — fixed + tested

Commit `9d26068`; 12 new tests (`tests/test_md014_security_fixes.py`).
Defects found and fixed: (1) body cap checked Content-Length only → now
enforced on the actual stream (chunked bypass closed, 413 measured on the
stream); (2) session cookie without `Secure` → Secure on HTTPS or
`CRR_COOKIE_SECURE=1`; (3) SameSite=Lax alone insufficient → cross-origin
Origin check 403 `CSRF_BLOCKED` on state-changing `/workspace/*`; (4) kill
switch global-only → now **tenant-scoped, audited (bounded 1000-entry log,
`audit_tail` in metrics, no raw prompts), honestly in-memory/single-process**,
`CRR_INTELLIGENCE_DISABLED=1` fails safe at startup; (5) cache keys now digest
every result-affecting field incl. knowledge revision + provider + inference
settings, tenant separate (cross-tenant hits tested = 0); (6) limits really
enforced: per-call wall-clock timeout (`metrics.timeouts`), tracemalloc peak +
`memory_limit_breaches` fail-closed, bounded retries, explicit rejections
never retried.

## 4. Product integration (CP23–CP29)

Carried from MD013: real Workspace integration (`/workspace/coordination`),
bounded intelligence API (5 paths), deny-by-default; unreviewed knowledge
NOT ADMITTED (draft research compilation stays unloaded); held decisions
packaged for the founder, never adopted to fake completion. No new product
claims in MD014.

## 5. Computational assurance (CP30–CP33)

No global-optimality claims; deterministic authority preserved (canonical
classification/assessment stay authoritative; intelligence is advisory-only,
`authorization="NONE"` enforced by envelope invariant, tested).

## 6. PostgreSQL (CP34–CP37) — BLOCKED

Host has PG17 **client only**; no server binaries, no docker, no root.
**SQLite never substituted.** 27 PG tests remain env-skipped; CP34–CP36
reported BLOCKED, not passed.

## 7. Security / performance / reliability / deployment (CP38–CP61)

- Security CP38–45: prior MD008-F hardening stands; MD014 adds the CP18–22
  fixes above. Full suite green.
- Performance CP46–50 (measured this run, deterministic provider only — no
  real-model inference numbers exist and none are claimed):
  `benchmarks/mvp13_intelligence_benchmark.py` →
  `benchmarks/results/mvp13_intelligence_results.json`: cold start 2.474 ms;
  warm latency n=200 p50 0.2349 ms / p95 0.3698 ms / mean 0.264 / max 5.5006;
  batch 16 → 4,506.56 req/s (identity preserved); cache hit path 4.594 ms/100;
  fallback 0.099 ms; memory within 512 MB limit; kill switch DISABLED leaves
  deterministic core unaffected. n=200, so percentiles are from a real n.
- Reliability CP51–56: fail-closed paths tested (timeout, memory breach,
  unknown provider, circuit breaker, disabled). CP09-class host failure
  (OOM) is reported, not hidden.
- Deployment/recovery CP57–61: **MD014 recovery bundle created and
  disposable-import-verified**: `/home/user/mvp14-recovery/`
  (`crr-md014.bundle` `--all`, `patches/md014-commits.patch`, `README.md`,
  `SHA256SUMS` 3/3 OK). Verification: cloned the bundle to a disposable dir,
  checked out the branch, tree `c84948d4…` matches `/home/user/CRR` HEAD tree.
  MD013 bundle re-verified 6/6. No untested recovery promises.

## 8. Demos and regression (CP62–CP68)

- CP66 unified demo: `python scripts/demo_md014_run.py` →
  **8/10 passed, 0 failed, 2 blocked** (steps 9–10 = CP09 RAM-block and
  CP34–36 PG-block, reported as BLOCKED). MD013 demo re-run: 23/24 (step 1
  fails only because it asserts the MD013 branch name — expected on the MD014
  branch; not modified).
- CP67 negative demo: blocked steps are reported blocked in the same demo;
  deny-by-default/malformed-input/cross-tenant cases covered by
  `tests/test_md014_security_fixes.py` and the MD013 security suites.
- CP68 full regression with actual commands (recorded):
  `pytest tests -q` → 460 passed / 27 skipped / 0 failed;
  `ruff check src tests` → clean; `mypy` → no issues (28 files);
  `python scripts/demo_md014_run.py` → 8/10, 2 blocked;
  `python benchmarks/mvp13_intelligence_benchmark.py` → results JSON above.

## 9. Incident record

2026-12-10 ~20:45 the JuiceFS fuse mount of `/home/user` went down
("Transport endpoint is not connected"); `arena-runner renew` needs root-held
credentials unavailable in-session; the platform remounted it later the same
day. Interim work was done in a verified disposable clone
(`/tmp/crr-md13-verify`, branch recreated from `fe55036`, fresh venv, CP03
reproduced 442/27/0 before the CP18–22 patch) and synced back via `git am`
(commit `9d26068`); the full suite was then re-run in the real workspace.

## 10. Readiness verdict (CP71–CP73) — dimensions kept separate (A–J)

- A Code quality/tests: READY (dev) — 460/27/0, ruff/mypy clean.
- B Security: READY (dev) with the CP18–22 fixes; PyPI provenance review
  open (CP07 partial).
- C Real-model intelligence: **NOT READY** — CP09 OOM-blocked; no real
  inference, eval, calibration, or benchmark exists; nothing faked.
- D PostgreSQL assurance: **NOT READY** — no local PG server; BLOCKED.
- E Performance: deterministic-path numbers measured (above); model-path
  numbers do not exist.
- F Reliability: fail-closed paths tested; host OOM honestly recorded.
- G Deployment/recovery: bundle + patches + sha256 + disposable-import
  verified.
- H Product integration: synthetic/dev scope as MD013; unreviewed knowledge
  not admitted.
- I Saudi-first gates: unchanged; Arabic tokenizer support verified, no
  completed-localization claim.
- J Publication: **BLOCKED** — GitHub auth absent (401 on api.github.com);
  no remote publication claimed; local git only.

## 11. Delivery (CP74–CP76)

- Consolidated recovery: `/home/user/mvp14-recovery/` (3/3 sha256 OK,
  disposable-import verified). MD013 bundle intact (6/6).
- Publication: no real GitHub credentials exist → the 401 blocker is
  preserved; nothing is claimed as published. No external transfer mechanism
  is available in-session; the bundle is the real transfer artifact.

## 12. Founder acceptance request (§82)

The acceptance target is the exact final commit on
`feat/mvp-14-production-engineering`; its SHA and tree are recorded
post-commit in `/home/user/mvp14-recovery/DELIVERY.txt` (a SHA cannot name the
commit that contains the text naming it). Content identity is the tree hash
recorded there and in the bundle's SHA256SUMS.

Requested against the exact final commit on branch
`feat/mvp-14-production-engineering`. **No founder acceptance is claimed or
assumed.** Blocked items (CP09, CP10, CP13, CP14, CP16, CP34–36, CP07-partial,
publication) are stated as blocked, not as complete.
