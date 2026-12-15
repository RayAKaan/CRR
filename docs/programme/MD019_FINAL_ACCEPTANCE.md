# MD019 — Independent Local Engineering, Intelligence Integration and Product Acceptance

Executed by OpenCode on a Windows 11 host (Ryzen 3 3100, 16 GB RAM, GTX 1650 4 GB VRAM).
Branch `eng/opencode-lc00-lc04-baseline`, continuing from `release/crr-v1-candidate`
(`decb6535351306baa8d2967b16957960ed48c77d`, tree `2444782af75aa160eadda1a0dc4c3a12e5da094b`).
The 88 inherited commits over `origin/main` (`2a782b1a…`) are preserved; the OpenCode
commits are additional local commits on top.

## 1. Repository identity

| Item | Value |
|---|---|
| Inherited candidate | `decb6535351306baa8d2967b16957960ed48c77d` / tree `2444782af75aa160eadda1a0dc4c3a12e5da094b` |
| Branch | `release/crr-v1-candidate` -> `eng/opencode-lc00-lc04-baseline` |
| Remote baseline | `2a782b1ac4b81b076b277e165e7bbfd5af172ba8` (`origin/main`, untouched) |
| Migration head | `u9v0w1x2y3z4` (unchanged) |
| Working tree | clean at each commit |

## 2. Environment established

- Windows 11 (10.0.26200), AMD Ryzen 3 3100 (4c/8t), 16,700,964 KiB RAM, GTX 1650 (4 GB).
- Project venv `H:\CRR\.venv` (Python 3.12, locked deps; SQLAlchemy 2.1.10 per `uv.lock`).
- PostgreSQL 16 via Docker container `crr-pg-verify` (port 5432; databases `crr`, `crr_test`).
- Separate intelligence venv `H:\CRR\.venv-intelligence` (Python 3.12) with Laya 0.6.0,
  torch 2.15.0+cpu, transformers 5.27.0 and the Qwen2.5-0.5B / multilingual-e5-small runtimes.

## 3. Independently reproduced baseline

- **SQLite** (locked venv): **634 passed, 0 failed, 3 skipped.**
  The 3 skips are: PG-gated genesis isolation test (passes under PG), the Laya hardware
  blocker path (NOT exercisable on this 16 GB host — the blocker is a < 8 GB condition),
  and a PostgreSQL-CI conformance test.
- Previous VPS report: 636 passed / 1 skipped. The 2-test difference is entirely those
  two skips: on the 2 GB VPS the Laya blocker test executed (host did not qualify), and
  the conformance PG test had a database. Not a test weakening.
- **PostgreSQL** (Docker PG 16): `test_postgres_foundation.py` **25 passed, 1 failed**;
  the single failure is the backup/restore drill requiring host `pg_dump`/`pg_restore`
  (only present inside the container). `test_phase1_conformance_closure.py` PG
  concurrency test: **1 passed**. `test_genesis_md018.py` budget concurrency: **1 passed**.

## 4. Defects found and corrected

1. **Seven API routers were never mounted** in `create_app()` (`capability`, `economic`,
   `offer`, `opportunity`, `routing`, `transformation`, `workflow`) -> ~40 test failures
   (404s) on a clean checkout. Added mounting + `tests/test_api_route_coverage.py` to
   detect regressions against `base_api_paths.json`.
2. **Windows-incompatible tests**: `test_intelligence_contract.py` used `\` path prefixes
   and cp1252 file reads on UTF-8 sources; `release_assurance.py` read module sources with
   the default locale encoding. Fixed to `as_posix()` + explicit UTF-8.
3. **Laya adapter revision pinning**: passed `repo@revision` as one string; the Laya SDK
   expects `revision=` as a keyword. Fixed; adapter output now matches the direct SDK
   exactly (choice + probabilities).
4. **Laya hardware gate was Linux-only** (`/proc/meminfo`). Replaced with a
   cross-platform detector (Windows `GlobalMemoryStatusEx`, Linux `/proc/meminfo`,
   macOS `sysctl`, POSIX `sysconf`). The gate is preserved, not bypassed.
5. **`postgres_factory` test fixture** used `str(URL)` which redacts the password ->
   authentication failure. Fixed to `render_as_string(hide_password=False)`.
6. **G05 generative tasks missing from the model registry** (`ALL_TASKS` had 8 of 11
   entries), so routing could never admit `discovery-focus`, `inverse-discovery`,
   `blocker-diagnosis`. Added; documented G05 tasks now route.
7. **`run_discovery` could not accept an injected intelligence service**; added an optional
   `intelligence_service` parameter (default singleton) for testable wiring.

## 5. Actual intelligence executed

- **Laya 0.6.0 (Apache-2.0), pinned `convaiinnovations/laya@ed6524f5…`**: loaded and ran
  native inference on this 16 GB host (hardware gate passes; ~7 s warm load, 350-950 ms
  per question). CHOICE / NOUL / SCORE question types all produce valid structured
  output. CRR `LayaAdapter` output equals the direct SDK output exactly.
- **Generative provider**: `Qwen/Qwen2.5-0.5B-Instruct` served by a local
  `/v1/chat/completions` server (`scripts/inference_server.py`), consumed through the
  real `HTTPGenerativeProvider` (structured JSON output, token usage accounting,
  CRR-side-timeout semantics recorded).
- **Embeddings**: `intfloat/multilingual-e5-small` (384-d, L2-normalized, Arabic-capable)
  through the real `EmbeddingProvider`; deterministic, usage-recorded.
- **Qualification (LC10)**: origin-classification acc 0.60 / macro-F1 0.67
  (QUALIFIED_WITH_RESTRICTIONS); material-classification acc 0.50 / F1 0.45 and
  condition-classification acc 0.33 / F1 0.33 (UNQUALIFIED). Brier and ECE recorded.
  No task is declared production-qualified.

## 6. Genesis (LC11)

`scripts/lc11_genesis_e2e.py` exercises the full lifecycle over all **8 modes**
(EXPLORE, EXPLOIT, INVESTIGATE, COMPARE, PLAN, SIMULATE, REVIEW, LEARN) with **real Laya
inference** producing the generative suggestions, plus the sequential economic
investigation. The orchestration trace proves these subsystems are actually invoked:
`bayes.checked_distribution`, `voi.evsi`, `bayes.bayes_update`, `voi.sequential_plan`,
`voi.portfolio_optimize`, `voi.economically_justified_stop`, `budget.reserve`.
Result: EVPI = 100 exact; first action RETRIEVAL (expected net 237); justified-stop
evaluated (best remaining net VOI 17); budget reservation persisted.

## 7. Scientific evaluation (LC16)

Benchmark suite arms: **A, B, E, F, G EXECUTED; C BLOCKED (needs generative arm);
D PARTIAL (fixed-policy only).** Suite digest `e36f2adb…952e` is byte-stable across runs.
These are synthetic-population results; no real-world superiority is claimed.
Release assurance: **7/7 checks passed.**

## 8. Acceptance journeys (LC19)

Against a live demo server with the documented intelligence environment:

| Journey | Result |
|---|---|
| B (generative discovery) | 11/11 PASS |
| C2 (sequential economic investigation) | 14/14 PASS |
| G07 (industrial economics) | 7/7 PASS |
| G12 (scientific validation) | 9/9 PASS |
| A,F,G,H,I,J,K,L (final) | 16/16 PASS |

Journey E remains BLOCKED_DECISION (B1–B6 held). The authoritative 38-stage demo
(`scripts/demo_md016_38.py`) runs in-process but requires PostgreSQL client binaries on
the host PATH (it spawns `pg_dump`-style subprocesses); on this Windows host those exist
only inside the Docker container, so the demo is environment-limited here and is not
claimed as re-run.

## 9. Held decisions and standing constraints

- B1–B6 transformed-workflow contracts remain **BLOCKED_DECISION** (not reopened).
- No GitHub publication (BLOCKED_EXTERNAL); all work is local commits.
- No paid or unauthorized providers were activated; only local open-weight models used.
- Synthetic industrial data only; AI remains advisory (authorization is always `NONE`).

## 10. Independent verdicts

| Gate | Verdict |
|---|---|
| Documentation/code comprehension | Complete for first-party source and authoritative docs |
| Authorized software implementation | Complete and tested on SQLite; PG verified except host-tool-dependent drill |
| Core computational correctness | Verified by the existing exact-arithmetic oracles and the suite |
| Actual Laya integration | **Executed** on this host (was BLOCKED on the VPS) |
| Generative AI integration | **Executed** (local Qwen2.5-0.5B via HTTP provider) |
| Semantic retrieval | Executed (multilingual-e5-small embeddings) |
| Model qualification | Evidence recorded; no production qualification |
| Genesis discovery | Executed across 8 modes with Laya |
| Economic investigation | EVSI/VOI/portfolio/STOP/budget verified as invoked |
| Learning intelligence | Permission-gated; no real-world superiority claimed |
| Workspace usability | **Real browser verified (LC14): Playwright + Edge, 9/9 PASS** — login, dashboard, sections, datasets, Arabic RTL, logout (`browser_acceptance_results.json`) |
| Cloud execution | Durable job state machine and recovery verified by tests |
| Scientific validation | Bounded, synthetic, honest labels |
| Security | Existing suite green; no new defects found |
| Performance | p50 ~18 ms / p95 ~62 ms over 64 parallel reads (VPS record); no regression |
| Recovery | Bundle restore verified; PG dump/restore drill host-tool-limited |
| Reproducible deployment | Venv + locked deps reproduce; PG via Docker |
| Founder source possession | Local repository with full history preserved |
| Founder acceptance | Not granted by the agent |
| Held normative decisions | Preserved (B1–B6) |
| Production authorization | NOT GRANTED |
| Real-world industrial validation | NOT CLAIMED |
