# CRR MD014 — Baseline Dispositions (CP00–CP09) and Security Audit Record (CP18–CP22)

Date: 2026-12-10 (Asia/Calcutta). Branch: `feat/mvp-14-production-engineering`
(base `fe550360d152b9baa0a4abec7cd9bb7a9f239705`, tree
`0338dbf4e75e4dbb9e623f97e4aeeb7f2134db95`). Scope: GOV-014-SF-01.
**Development acceptance ≠ production acceptance. Founder acceptance is NOT
claimed and is requested separately (§82) against the exact final SHA.**

## CP00 — Baseline recovery verification: PASS

- Branch `feat/mvp-14-production-engineering` created from MD013 tip `fe55036`
  (tree `0338dbf4…`), remote `RayAKaan/CRR` unchanged.
- Recovery bundle `/home/user/mvp13-recovery/`: `sha256sum -c SHA256SUMS`
  → **6/6 OK** (bundle + patches 0001–0004 + README), re-verified after the
  JuiceFS mount incident of 2026-12-10 ~20:45 (mount recovered; verified again
  post-recovery).

## CP01 — Reconciliation MD008–MD013: PASS (docs-only delta confirmed)

- `git diff f8fcfdd..4272c72` → docs-only (+199, `MD012_COMPLETION_PACKAGE.md`);
  `4272c72^` = `f8fcfdd`; `730df15` = "MD011 assurance corrections".
- MD013 commits over `4272c72`: `fc8f05f`, `3972fd2`, `434306f`, `fe55036`.
- No code drift between MD012 code state and MD013 tip beyond MD013's own
  commits.

## CP02 — Reproduction: N/A (reproduced as CP03).

## CP03 — Test reproduction: PASS

- `pytest tests -q` in the branch (both in `/home/user/CRR` with
  `/home/user/.venv` and in a disposable `/tmp` clone with a fresh venv):
  **454 passed / 27 skipped / 0 failed** (170.5s in `/home/user/.venv`;
  76s in the `/tmp` venv). The 27 skips are PostgreSQL-env-gated tests
  (`CRR_DATABASE_URL` / `CRR_TEST_POSTGRES_URL`;
  `tests/test_phase1_conformance_closure.py:253`,
  `tests/test_postgres_foundation.py:66-68`) — see CP34–CP36 BLOCKED.
- `ruff check src tests` → clean. `mypy` (mypy.ini scope, 28 files) →
  no issues. OpenAPI paths: 72 (unchanged). Prior MD013 gates
  (demos 12/12+15/15+17/17+24/24) remain recorded in MD013 docs.

## CP06 — Pinned artifacts: PASS (carried, re-verified)

- HF `convaiinnovations/laya`: `model.safetensors` 842,609,210 B, sha256
  **891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c**
  VERIFIED against the local snapshot `/home/user/.cache/hf-laya`.
- Weights identical at `main` (`ed6524f5…`) and SDK pin `55cf4c4e…`
  (paths-info returned the same weight oid). Multilingual 643,835,514 B
  (sha256 `9d628fd9…`); typed-decisions 842,609,220 B (`4fa56de7…`);
  tokenizer.json 3,583,228 B. SDK `laya` 0.6.0, `PINNED_REVISIONS`
  laya=55cf4c4e…, multilingual=e4e9ddf2…, typed-decisions=1a793eb5…;
  `load(..., revision, expected_sha256, vegaml=False, device="cpu")` supported.
- GitHub `NandhaKishorM/laya` HEAD `a3f64e75…` v0.6.0, Apache-2.0;
  PyPI `laya` 0.6.0 requires_dist matches the GitHub v0.6.0 metadata.

## CP07 — Supply-chain review: PARTIAL / BLOCKED items recorded

- License Apache-2.0 confirmed (raw LICENSE at `a3f64e75`).
- Upstream `laya/agent.py` is VegaML/torch coupled (imports torch,
  `._compile`, `.calibrate`); no server components by default — CRR uses the
  adapter with `vegaml=False` and does not execute unreviewed remote code.
- **PyPI package provenance review NOT completed** (no time/network window to
  fully audit the published wheel vs the GitHub source); recorded as an open
  item, not claimed as done. torch CPU wheels are installable from
  `download.pytorch.org/whl/cpu/` (HTTP 200).

## CP08 — Isolated environment: PASS

- Dedicated venv `/home/user/.cache/laya-env` (never `/home/user/.venv`);
  HF snapshot pinned at `/home/user/.cache/hf-laya` with
  `HF_HUB_CACHE=/home/user/.cache/hf-laya` to prevent re-download of 842 MB.

## CP09 — Direct upstream smoke: **BLOCKED — NOT completed (reported as blocked)**

- Platform RAM: MemTotal 1,982 MB; 2 CPUs; no root; no docker.
- Classic EN load was OOM-killed by the kernel:
  `dmesg`: `Out of memory: Killed process 10800 (python) total-vm:3691276kB,
  anon-rss:1280828kB` (≈1.28 GB anon RSS vs 1,982 MB total).
- bf16 default dtype did not save it. The multilingual (643 MB) probe result
  is UNKNOWN (process killed under load; leftovers killed). No inference
  output was produced; **no inference completion is claimed anywhere**.
  Real-Laya inference on this host is therefore BLOCKED, and CP10–CP17,
  which depend on real inference, are blocked downstream unless a larger
  host is provided.

## CP34–CP36 — PostgreSQL assurance: **BLOCKED — real PG only**

- Host has the PostgreSQL 17 **client only** (`psql` 17.12); no
  `postgres`/`initdb`/`pg_ctl` server binaries in `/usr/lib/postgresql/17/bin`,
  no docker, no root. A local PG server cannot be started.
- **SQLite is never substituted for PostgreSQL concurrency evidence.**
  The 27 PG-gated tests remain skipped (env-gated), and CP34–CP36 are
  reported as BLOCKED, not passed.

## CP18–CP22 — Intelligence security audit: FIXED and tested (commit `9d26068`)

Real defects found and fixed; 12 new tests
(`tests/test_md014_security_fixes.py`); full suite **454 passed / 27 skipped**,
ruff clean, mypy (config scope) clean.

1. **Body-size cap checked Content-Length only** → chunked-transfer bypass
   possible. FIX: the middleware now reads the actual request stream for
   body-bearing methods with a hard byte cap (413 `PAYLOAD_TOO_LARGE` measured
   on the stream) and replays the buffered body downstream.
2. **Session cookie set without `Secure`** (`workspace_api.py` set_cookie).
   FIX: `secure=True` when the request is HTTPS or `CRR_COOKIE_SECURE=1`
   (TLS-terminating proxy); HttpOnly + SameSite=lax always; `path="/"` on set
   and delete.
3. **CSRF**: SameSite=Lax alone is not universal. FIX: state-changing
   `/workspace/*` requests carrying an `Origin` that does not match the Host
   are rejected 403 `CSRF_BLOCKED`.
4. **Kill switch was global-only, not tenant-scoped, not auditable.** FIX:
   `/v1/intelligence/control/kill-switch` is now **tenant-scoped**
   (`scope: TENANT_ONLY`, caller's organization only), audited (bounded 1000-
   entry in-memory log with actor, exposed as `audit_tail` in
   `/v1/intelligence/metrics` with no raw prompt text), honestly described as
   in-memory/single-process. `CRR_INTELLIGENCE_DISABLED=1` fails safe at
   startup. Deterministic core unaffected in all cases.
5. **Cache keys** now digest every result-affecting field: exact payload
   (question/option order), task id+version, model revision, provider id,
   knowledge revision, and inference settings; tenant remains a separate key
   component (cross-tenant reuse impossible; tests assert zero cross-tenant
   hits). Knowledge-revision change invalidates cached results (tested).
6. **Limits actually enforced**: per-call wall-clock timeout via executor
   future (`metrics.timeouts`), tracemalloc peak tracking with
   `memory_limit_breaches` failing closed, bounded retries (`metrics.retries`),
   explicit provider rejections (unsupported/disabled/unavailable) never
   retried. The semaphore bounds concurrency; the timeout bounds each call.

## Incident note (workspace availability)

On 2026-12-10 ~20:45 the JuiceFS fuse mount of `/home/user` went down
("Transport endpoint is not connected"); platform-owned remount was required
(`arena-runner renew` needs root-held credentials not available in-session).
Work continued in a verified disposable clone at `/tmp/crr-md13-verify`
(branch recreated from `fe55036`, fresh venv, CP03 reproduced 442 passed /
27 skipped before the CP18–22 patch, then 454 passed after). The mount
recovered later the same day; all changes were synced back into
`/home/user/CRR` via `git am` (commit `9d26068`) and the full suite was
re-run in the real workspace: **454 passed / 27 skipped / 0 failed**.

## CP10–CP17 — Real Laya gate: honest dispositions (2026-12-10)

CP09 (direct upstream smoke) is BLOCKED by RAM (see above), so every gate
that requires real model inference is reported as **BLOCKED / NOT completed**,
never as success. What could be verified without loading the 842 MB weights
was verified for real; mock/deterministic results are never reported as real
model functionality.

- **CP10 adapter parity (upstream vs CRR adapter): BLOCKED** — requires real
  inference on both sides; no parity numbers are claimed.
- **CP11 native input/tokenizer verification: PASS (real tokenizer, no model)** —
  pinned snapshot `55cf4c4e…` tokenizer loaded with `tokenizers` 0.23.3 in the
  isolated laya-env: classic `tokenizer.json` 3,583,228 B sha256
  `6c8aaa9a542084f2457eab775d4eeb51f92a70c0fd9de28d5edb0ddec3c08d30`,
  vocab 50,368; English probes tokenize and round-trip exactly
  (`roundtrip_ok=True`). Multilingual tokenizer 34,363,188 B sha256
  `609d8f4c067cd395…`, vocab 256,000; Arabic-script probes tokenize to valid
  ids (decode differs from input due to tokenizer normalization — expected
  BPE behavior, recorded honestly; **Arabic/RTL readiness is preserved as
  "tokenizer handles Arabic script", NOT as completed localization**).
- **CP12 config-based interchangeability A–F: PASS (mechanism tests only)** —
  `tests/test_md014_cp12_interchangeability.py` (6 tests, local stub provider;
  no weights loaded, no inference claimed): A default provider is the
  deterministic fallback; B `default_provider_key` / per-call `provider_key`
  selects any registered provider; C unknown key fails closed to fallback
  (no crash, no fake success); D service startup never imports `laya` and
  never downloads models (asserted via `sys.modules`); E `LayaAdapter.load()`
  raises `ModelUnavailableError` when the runtime is absent (fail safe);
  F the intelligence kill switch never disables the deterministic core and
  envelopes always carry `authorization="NONE"`.
- **CP13 frozen-dataset eval with a real model: BLOCKED** — the eval harness
  exists and runs on synthetic data with the deterministic provider, but no
  real-model macro-F1 vs `TARGET_MACRO_F1_LOW_RISK=0.80` can be measured here;
  archived upstream numbers (Classic EN 0.652898/0.411186 etc.) are NOT
  reported as CRR results.
- **CP14 calibration/qualification: BLOCKED** — no real inference → no real
  calibration; `calibration_status` stays `UNCALIBRATED`/`NOT_QUALIFIED`.
- **CP15 fine-tune export readiness: STRUCTURE ONLY** — the export path exists
  (`training_export.py`); **no fine-tuned checkpoint exists and none is
  claimed**; export readiness is not training.
- **CP16 real inference benchmark: BLOCKED** — no percentiles from tiny n and
  no benchmark without real inference; none reported.
- **CP17 gate disposition: NOT QUALIFIED for anything beyond synthetic dev** —
  the Laya models remain `PROPOSED`/`ADMITTED_DEV` (synthetic scope only);
  no production or hosted-inference activation (not authorized).

Full suite after CP12 tests: **460 passed / 27 skipped / 0 failed**, ruff clean.
