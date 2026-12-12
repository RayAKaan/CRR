# CRR — MASTER DIRECTIVE 015: RELEASE CANDIDATE COMPLETION AND FINAL PRODUCT ASSURANCE PACKAGE

Date: 2026-12-11 (Asia/Calcutta). Branch: `release/crr-rc1`, HEAD at report time
`565687b` (see `/home/user/mvp15-recovery/DELIVERY.txt` for the exact final SHA/tree).
Classification: GOV-015-SF-01. **Production activation NOT authorized. Founder
acceptance NOT claimed — requested at §42 against the exact final SHA.**

## 1. Executive verdict

The integrated CRR system is a **reproducible, recoverable, secure-at-dev-level,
PostgreSQL-assured release candidate** for the deterministic core
(Configuration A: READY at synthetic/dev scope), with the intelligence layer
(Configuration B: NOT verified — real Laya inference remains environment-blocked
and is reported as blocked, never as success). All 27 PostgreSQL-gated tests now
execute and pass against a real PG 18.6 server. Publication to GitHub remains
blocked (no write auth) with exact founder commands prepared. Delivery is via a
verified consolidated recovery package; founder-side download channel is the
remaining transfer blocker (CP02/CP47).

## 2. Exact MD014 predecessor

HEAD `6c625ea2a91f80db6570ad6cc380c3f32ff94b10`, tree
`7ec41b12ae5f1eec615b526dae985b39e03457a6`, branch
`feat/mvp-14-production-engineering`, clean tree — agrees with
`/home/user/mvp14-recovery/DELIVERY.txt` (CP00 PASS).

## 3. Exact final candidate

Branch `release/crr-rc1`; exact SHA/tree recorded post-commit in
`/home/user/mvp15-recovery/DELIVERY.txt` and `SHA256SUMS`.

## 4. Complete history verification

Remote main `2a782b1ac4b81b076b277e165e7bbfd5af172ba8` (verified via
`git ls-remote`). Unpublished ancestry: **33 commits** (MD007–MD015), recovered
from `crr-rc1.bundle` into a disposable clone with HEAD matching exactly
(CP01 PASS).

## 5. Recovery package

`/home/user/mvp15-recovery/`: `crr-rc1.bundle` (`--all`), ordered
`patches/unpublished-history-2a782b1-to-HEAD.patch` (29,506 lines),
`MODEL_ARTIFACTS.md`, `README.md` (install/migrate/test/restore/publication
instructions + known limitations), `SHA256SUMS` (4/4 OK), `DELIVERY.txt`.
Disposable restore verified (clone → checkout → identical HEAD `80ea043…` at
build time). MD014 package intact (6/6).

## 6. Founder artifact access

No download link exists in-session (no connected apps, no outbound channel to the
founder); an internal filesystem path is NOT delivery. **Transfer blocker:
founder must fetch `/home/user/mvp15-recovery/` from the agent environment or
receive it through an authorized channel; alternatively publish to GitHub per §7.**
Reported immediately per CP02; no links invented.

## 7. GitHub publication

BLOCKED: `api.github.com/user` → 401 (no write credential in session; credentials
never requested via chat nor stored). Public read verified (ls-remote). Exact
commands for an authorized environment in the package README. Publication
outstanding until independently observable on GitHub.

## 8. Environment inventory

See `docs/programme/MD015_ENVIRONMENT_AND_BLOCKERS.md`: 1.98 GB RAM, 2 vCPU
Xeon, no GPU, no docker, PG client-only system + PG 18.6 server via pip wheel,
JuiceFS-persisted `/home/user`, HTTPS egress OK, GitHub auth absent.

## 9. Environmental blockers resolved

- PostgreSQL: **RESOLVED** (real 18.6 server, disposable).
- Laya RAM: **NOT resolved on this host** — two distinct configs attempted
  (direct load; zero-copy mmap from local-disk copy), both OOM-killed
  (anon-rss 1,280,828 kB and 1,026,724 kB). Stopped per directive; environment
  requirement package issued (§10 of the environment doc): ≥4 GB RAM (est.),
  ≥4 cores (est.), exact artifact + commands + expected evidence.

## 10. Model artifact verification

CP06 re-verified: `model.safetensors` 842,609,210 B sha256
`891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c` OK on disk;
tokenizer.json 3,583,228 B sha256 `6c8aaa9a…` re-verified 2026-12-11 (vocab 50,368);
identical weight oid at main `ed6524f5…` and SDK pin `55cf4c4e…`; SDK laya 0.6.0
Apache-2.0. Manifest: `/home/user/mvp15-recovery/MODEL_ARTIFACTS.md`.

## 11. Actual Laya inference

**BLOCKED — NOT executed, NOT claimed.** OOM evidence in §9. A tokenizer test is
not inference; no stub is reported as inference.

## 12. Adapter parity — 13. Native context behavior — 14. Real model replacement

BLOCKED downstream of §11 (parity needs both sides running). CP12-style
config switching (A–F) verified with the deterministic provider + stub; real
checkpoint switching (CP11 of MD015) remains blocked with §11. Custom
fine-tuned checkpoint: **not tested, not claimed** (no fake checkpoint).

## 15. Fine-tuning preparation

Export interface exists (`training_export.py`) and is covered by tests; no
training run performed (would need the §9 environment and authorized data);
preprocessing dry-run not executed here — recorded honestly.

## 16. Model task evaluation — 17. Calibration — 18. Intelligence qualification

BLOCKED (no real inference). Synthetic-harness eval with the deterministic
provider exists but is never reported as model performance. Laya models remain
PROPOSED/ADMITTED_DEV; **no task is qualified by a real model**.

## 19. Runtime resource assurance

MD014 protections reviewed and tested (timeout via executor future, tracemalloc
peak + breach counter, bounded retries, queue/semaphore bounds). Honest limits
recorded: caller timeout does not kill the worker thread (cooperative cancel);
tracemalloc does not measure native/accelerator memory; actual process RSS
measurement is the CP05 environment package's expected evidence on a resourced
host. Deterministic capacity protection verified (kill switch leaves core intact).

## 20. PostgreSQL tests

Real PG 18.6 (embedded binaries), `CRR_TEST_POSTGRES_URL` + `CRR_DATABASE_URL`
set, `pg_dump` 18.6 first in PATH: **487 passed / 0 failed / 0 skipped**
(all 27 previously skipped now execute). One test-env defect fixed and committed:
`CRR_DATABASE_URL` was silently redirecting alembic in the migration test
(monkeypatch delenv added).

## 21. Concurrency assurance

PG-gated concurrency tests pass on real PG: transaction coverage one-winner,
expiry recheck after lock contention, parallel successor single-winner
(`test_postgres_foundation.py`, `test_phase1_conformance_closure.py`). No
double allocation under race (asserted by the one-winner tests).

## 22. Migration assurance

On real PG: fresh DB → `upgrade head` 2.5 s → `downgrade base` 2.5 s →
`upgrade head` 2.2 s → `alembic check` clean ("No new upgrade operations"),
27 tables, head `h1a2b3c4d5e6` (16 revisions). Destructive-limitation: full
downgrade to base drops the schema (documented in runbook/README).

## 23. Database backup and restoration

Real `pg_dump --format=custom` (0.064 s, 115,524 B) of the migrated PG DB and
`pg_restore` (0.119 s) into a separate disposable DB: identical table count (27)
and `alembic_version` (`h1a2b3c4d5e6`). Plus the in-suite
backup/restore-of-canonical-data test passes on PG (487-suite).

## 24. Product requirement matrix

MD010–MD014 criteria were reconciled in MD014 docs; MD015 adds: every previously
"blocked by environment" PG item reclassified to **implemented and verified**;
Laya items remain **blocked by environment**; publication **blocked by auth**.
No requirement was marked complete merely because a module exists.

## 25. Workspace

Authenticated Workspace pages present and tested: login/logout, dashboard,
`coordination`, `datasets`, `enter`, `run`, `runs/{id}` (+ JSON/CSV export) —
`tests/test_workspace_api.py` passes (in the 487). No new frontend architecture
added (per directive). Standalone example HTML is not claimed as integrated
functionality.

## 26. Held architectural decisions

Unchanged and still held for the founder (transformed reservations, capacity
commitments, transformed commercial execution, canonical transformation
accounting, generalized reconciliation, production verification, P3 items):
unsupported transformed execution remains blocked; definitions recovered in
`docs/programme/SOLO_FOUNDER_DECISION_006.md` and DECISIONS docs. Not adopted.

## 27–29. Security

CP25: the six MD014 fixes re-verified on rc1 by actual behavior (36 targeted
tests pass with PG env; demo steps 4–7). CP26: CSRF origin check, secure cookie
flag, HttpOnly/SameSite, logout/revocation covered by workspace+security tests.
CP27: process-local items documented honestly (kill switch, rate limit, caches,
audit log are single-process in-memory — enforced by design for the supported
single-process deployment; no distributed consistency claimed). CP28:
`uv.lock` IS present and consistent (`uv lock --check` exit 0; see
`docs/programme/MD015_CLOSURE.md` Task 3 — corrects this line); separate model-runtime
lock `requirements-model.txt`; production hardening review still outstanding; secrets never in repo; recovery bundle
contains no credentials. CP29: authority tests pass (tenant isolation,
cross-tenant kill-switch denial, deny-by-default, envelope `authorization=NONE`
invariant).

## 30–32. Performance

Whole-system synthetic workloads (measured 2026-12-11, git `80ea043`):
depth-1 routing median 2.178 ms (10 demands) / 10.458 ms (100 demands); depth-2
3.687 / 18.531 ms; optimization 0.116 / 0.367 ms; hypothetical scenario 3.775 /
18.581 ms; truncation flags recorded (100-demand depth-2 and optimization
truncated=True — coverage disclosed, no exhaustive-scalability claim).
Intelligence deterministic-path benchmark (n=200): p50 0.2349 ms, p95 0.3698 ms,
4,506 req/s batch-16, fallback 0.099 ms — **fallback throughput is not model
inference throughput**; no Laya latency exists (blocked).

## 33. Reliability

Fail-closed paths tested (timeout, memory breach, unknown provider, circuit
breaker, kill switch, restart-safe in-memory semantics documented). App restart
and DB interruption covered by the suite; backup recovery measured (§23).

## 34. Deployment

Reproducible install documented (README runbook: venv, `pip install -e ".[dev]"`,
PG provisioning, migrations, env vars, tests, backup/restore). Private disposable
staging demonstrated in-environment: PG server + app TestClient + full suite;
public exposure NOT performed (not authorized).

## 35. Developer integration

`examples/` stdlib clients + contract tests pass; demos consume the HTTP API only.

## 36–37. Demonstration

MD011 demo 15/15, MD012 demo 17/17, MD013 demo **24/24** (branch assertion fixed
per CP40 — now asserts descent from `fe55036` instead of a hard-coded branch
name), MD014 demo 8/10 with 2 blocked (CP09 RAM, CP34–36 — now resolved; the demo
still reports the historical block), base journey demo complete. Blocked stages
reported as BLOCKED.

## 38. Full regression

With real PG 18.6: `pytest tests -q` → **487 passed / 0 failed / 0 skipped**;
`ruff check src tests` clean; `mypy` (config scope) clean; OpenAPI 72 paths;
all four demos as above; benchmarks recorded in `benchmarks/results/`.

## 38–40. Release configurations

- **Configuration A — CRR Deterministic Core: READY (synthetic/dev scope)** —
  does not depend on Laya; 487/487 with PG; secure-at-dev-level; deployable to
  private staging.
- **Configuration B — Intelligence Enabled: NOT verified** — actual inference,
  parity, qualification absent (environment-blocked); intelligence remains
  optional/replaceable; kill switch tenant-scoped and audited.
- Neither configuration is production-authorized.

## 39. Remaining blockers (executable)

1. Laya inference (CP08–CP15 of MD015): run on ≥4 GB host per environment package;
   blocks Config B only. Owner: founder/authorized compute. Next action: execute
   the exact command in MD015_ENVIRONMENT_AND_BLOCKERS.md §CP05.
2. GitHub publication: founder runs the README push commands with a PAT; blocks
   repository publication only. Next action: `git push origin release/crr-rc1`.
3. Founder artifact access: deliver `/home/user/mvp15-recovery/` via an authorized
   channel; blocks handoff only. Next action: founder downloads the package or the
   GitHub branch once pushed.
4. Dependency lockfile: add `pip freeze`/uv lock before any production staging.
   Blocks production only.

## 40. Commercial handoff

Supported today: deterministic assessment/routing/optimization/scenarios,
commercial workflow (opportunity→offer→agreement), reservations, workspace,
developer API, advisory intelligence (deterministic; real model pending §39.1).
No customer contact, no compliance/qualification claims; Saudi-first gates
preserved.

## 41. Final readiness matrix (dimensions kept separate)

Computational correctness: VERIFIED (synthetic, oracle tests). Commercial workflow:
VERIFIED (synthetic). Physical execution support: blocked on held decisions.
Verification/reconciliation: implemented, synthetic-verified. Intelligence
architecture: VERIFIED. Actual model integration: BLOCKED (env). Model
qualification: NOT QUALIFIED. PostgreSQL assurance: VERIFIED (18.6, 487 tests).
Security: dev-level VERIFIED, lockfile open. Performance: measured (deterministic).
Reliability: fail-closed VERIFIED. Deployment: private-staging VERIFIED.
Database recovery: VERIFIED (measured backup/restore). Developer integration:
VERIFIED. Repository publication: BLOCKED (auth). Independent validation: PENDING.
Commercial validation: PENDING. Regulatory readiness: NOT CLAIMED. Operational
authority: NOT AUTHORIZED.

## 42. Exact founder acceptance request

Requested against the exact final candidate on `release/crr-rc1` — SHA and tree
recorded post-commit in `/home/user/mvp15-recovery/DELIVERY.txt` (a SHA cannot name
the commit containing the text naming it). Acceptance, if granted, covers:
engineering implementation and tested synthetic functionality of Configuration A;
Configuration B remains unqualified pending §39.1. Production readiness,
independent validation, commercial validation and operational authorization are
separate and NOT requested here. **No founder acceptance is claimed.**
