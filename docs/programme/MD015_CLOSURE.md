# CRR MD015 Closure Addendum — Tasks 1, 4, 5, 6 (Tasks 2–3 in commit `5e1c268`)

Date: 2026-12-12 (Asia/Calcutta, session clock). Branch `release/crr-rc1`.
Preserved candidate: `21b5114ac5f862ed7278676115dfc20bf385de40` /
tree `71c3c3d6025b75ca09325f0105e7f05e68136686` (unchanged by this addendum's
ancestor commits; final SHA in `/home/user/mvp15-recovery/DELIVERY.txt`).

## Task 1 — Secure the development assets

- Complete unpublished history preserved: 33 commits over remote main
  `2a782b1ac4b81b076b277e165e7bbfd5af172ba8`, all inside `crr-rc1.bundle`
  (`--all`) and reviewable as `patches/unpublished-history-2a782b1-to-HEAD.patch`.
- Bundle + manifest verified: `sha256sum -c SHA256SUMS` → 5/5 OK (bundle,
  patch, README, MODEL_ARTIFACTS, DELIVERY.txt). Disposable restore verified by
  cloning the bundle and checking out `release/crr-rc1` (identical HEAD).
- Transfer method: **no founder-accessible download channel exists in this agent
  session** (no connected apps; GitHub write auth absent — `api.github.com/user`
  re-checked 2026-12-12 → HTTP 401). Delivery is therefore classified
  **BLOCKED at handoff, not claimed**: the founder must either (a) fetch
  `/home/user/mvp15-recovery/` from the agent environment through an authorized
  channel, or (b) publish from an authorized environment:
  `git remote add origin https://github.com/RayAKaan/CRR.git && git push origin release/crr-rc1`
  then open PR `release/crr-rc1 → main` and verify with
  `git ls-remote origin refs/heads/release/crr-rc1` == local HEAD. No
  authentication bypass, no branch-protection bypass, no credentials in chat/repo.
- Recovery instructions (install, PG provisioning, migrations, tests,
  backup/restore, publication, known limitations) are in the package README.

## Task 2 — Executable Laya integration (commit `5e1c268`)

- `scripts/laya_rc_verification.py` written for a ≥4 GB machine. Interface
  verified against the pinned SDK source: the earlier smoke command's
  `options=` key was **invalid** — choice options are the keys of `criteria`
  (`{"type":"choice","instructions":...,"criteria":{label:desc,...}}`),
  score criteria is a list of level strings, noul takes false/true criteria
  (+optional labels), and `load(expected_sha256=...)` takes a **Dict[path, sha256]**.
  Full (non-abbreviated) digests are embedded:
  model.safetensors `891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c` (842,609,210 B),
  tokenizer/tokenizer.json `6c8aaa9a542084f2457eab775d4eeb51f92a70c0fd9de28d5edb0ddec3c08d30` (3,583,228 B).
- Script covers: artifact hash verification, dependency check, pinned load,
  choice/noul/score native outputs, process RSS (VmHWM) + load/inference
  latency, direct-SDK vs CRR-adapter parity, frozen synthetic dataset eval,
  calibration fit/eval, multilingual checkpoint replacement, deterministic
  fallback after kill switch; writes evidence JSON to `benchmarks/results/`.
- Executed here in `--artifacts-only` mode: **all artifact checks OK**
  (`benchmarks/results/laya_rc_verification_20261212T114100Z.json`). Full mode
  on this host refuses by design: `MemTotal 1982 MB < 4096 MB` → refused, no
  weight load attempted (evidence `..._20261212T114315Z.json`). Per the addendum,
  no further weight-loading attempts were made in this environment.
- **No model qualification is claimed** — inference has not succeeded anywhere yet.

## Task 3 — Dependency reproducibility (commit `5e1c268`)

- Correction: `uv.lock` **is present** at the repo root (added in `4886613`) and
  **consistent** — `uv lock --check` exits 0 (42 packages resolved). The MD015
  final report's "no lockfile exists" line was wrong; corrected here and in the
  report. App + dev deps: `uv.lock`. Optional model runtime: separate
  `requirements-model.txt` (laya==0.6.0, torch==2.15.0+cpu, …) — the core never
  imports it.
- CP07 provenance review **COMPLETED** (2026-12-12): PyPI `laya-0.6.0` wheel
  sha256 `0ecfd1cd273f2bb7945d806f8a66c48623ca68270d433b07f0677b83697d480c`;
  wheel RECORD fully verified (0 mismatches); `laya/` package inside the wheel is
  **byte-identical** to GitHub `NandhaKishorM/laya@a3f64e75…` source
  (`diff -rq` clean) and to the installed laya-env; METADATA License Apache-2.0,
  Author Convai Innovations. No unreviewed executable artifact is loaded.

## Task 4 — Product assurance gaps

### Demonstration stage matrix (no reduced denominator)

The addendum's "original 38-stage demonstration" was searched for in the programme
docs; no literal 38-stage artifact exists. The complete demonstration
denominator across the preserved programme is therefore the union of ALL demo
scripts, re-run 2026-12-12 on `release/crr-rc1`:

| Demo | Stages | Result |
|---|---|---|
| `scripts/demo_run.py` (integrated journey) | journey (login→dataset→run→inspect→export→fail-closed) | COMPLETE (synthetic only) |
| `scripts/demo_md011_run.py` | 15 | **15/15 PASSED** |
| `scripts/demo_md012_run.py` | 17 | **17/17 PASSED** |
| `scripts/demo_md013_run.py` | 24 | **24/24 PASSED** (branch assertion fixed per CP40) |
| `scripts/demo_md014_run.py` | 10 | **8/10 PASSED, 2 BLOCKED** (CP09 RAM-block, CP34–36 PG-block — historical; PG now resolved, re-run shows the demo still reports them as blocked stages) |

Every stage is classified PASS/FAIL/BLOCKED individually in the demo output;
no mocked model inference is counted as real inference.

### Network-served private staging (distinct from TestClient) — VERIFIED 2026-12-12

Real uvicorn bound to `0.0.0.0:8377` with `CRR_DATABASE_URL` → disposable real
PostgreSQL 18.6 (re-provisioned from the `postgresql-binaries` wheel after /tmp
was reaped; binaries now under `/var/tmp/pg-bin`, datadir `/var/tmp/pgdata-rc1`):

- startup: OK; `GET /health` → `{"status":"ok"}`;
- unauthenticated `/v1/organizations` → **401** (deny-by-default over HTTP);
- `GET /openapi.json` over HTTP → **72 paths**;
- seeded `org_stage` + API key in PG; `Bearer` auth → **200** with org data read
  from PostgreSQL (not SQLite);
- workspace browser flow over HTTP: `POST /workspace/login` → **303** + `crr_ws`
  cookie (HttpOnly, SameSite=lax); `GET /workspace` with cookie → 200;
  `GET /workspace/coordination` with cookie → **200**; cross-origin
  `Origin: https://evil.example` login → **403 CSRF_BLOCKED** (MD014 fix live);
- **restart**: process stopped and restarted; `/health` OK and authenticated API +
  workspace still serve from PG (session cookie valid because keys live in PG).
- Not exposed publicly (localhost binding in a disposable env; production
  exposure not authorized).

### Workspace functionality that exists only as docs/examples (not integrated)

Recorded honestly: standalone `examples/*.html`/clients are documentation-grade;
integrated authenticated Workspace covers login/dashboard/coordination/datasets/
enter/run/runs(+export) as listed in `test_workspace_api.py`. Transformed
execution remains blocked (held decision — not implemented, per Task 5).

## Task 5 — Final founder decision package (held; NOT adopted)

Normative references: `docs/programme/SOLO_FOUNDER_DECISION_006.md`,
`docs/programme/DECISIONS.md` (MD006–MD013 records), `PHASE_06_SYNTHETIC_ACCEPTANCE.md`,
`CRR_NORMATIVE_AMENDMENT_0.1.1/0.1.2.md`, `JEV.md`.

| Held decision | Normative ref | Current contract | Recommended disposition |
|---|---|---|---|
| Transformed reservations | P3-N01 authority scope; DECISIONS.md MD007-H | blocked: AVAILABILITY_UNKNOWN / fail-closed (demo dataset E proves it) | keep HELD until founder decision + physical accounting amendment |
| Processing capacity commitments | P3-N03 | no capacity commitment API; reservations are direct-only | keep HELD |
| Transformed commercial execution | P3-N01/P3-N03 | agreements/offers exist for direct flows only; transformed execution blocked | keep HELD |
| Canonical transformation accounting | P3-N02 (adopted for development, direct profile only) | exact Decimal accounting; transformed 10,000→8,000 kg counterexample excluded from direct profile | extend only via new normative amendment with oracle tests |
| Generalized reconciliation | P3-N04 (limited synthetic scope per Decision E) | synthetic verification ledger only; production verification NOT adopted | keep limited; requires independent verification decision |
| Production verification | external gates | none claimed | keep blocked |
| Outstanding P3 items | P3-N01, P3-N03, P3-N05 HELD; P3-N02 dev-adopted; P3-N04 limited | as recorded in DECISIONS.md | no change without founder decision |

Alternatives and acceptance tests for each are in the referenced decision
package (e.g. P3-N02's 20,000 kg/20 t equivalence suite). Required acceptance
tests per decision are the ones enumerated in SOLO_FOUNDER_DECISION_006.md §C.
**None of these are adopted by this addendum.**

## Task 6 — Final acceptance package (dispositions A–E)

Exact final candidate: branch `release/crr-rc1`, SHA + tree in
`/home/user/mvp15-recovery/DELIVERY.txt` (post-commit). Test evidence:
`pytest tests -q` with real PG 18.6 → **487 passed / 0 failed / 0 skipped**;
without PG env → 460 passed / 27 skipped; ruff clean; mypy clean; demos per
matrix above; staging evidence above; backup/restore measured (MD015 report §22–23).

- **A. Deterministic CRR (Configuration A): READY at synthetic/dev scope.**
  PG-assured, secure-at-dev-level, reproducible, recoverable.
- **B. Intelligence-enabled CRR (Configuration B): NOT verified.** Real Laya
  inference has never succeeded (host RAM); parity/eval/calibration unrun;
  verification script prepared for a ≥4 GB host (`scripts/laya_rc_verification.py`).
  Intelligence remains optional, replaceable, tenant-killable; no qualification claimed.
- **C. Private staging: VERIFIED** (network-served uvicorn + real PG, health,
  auth, workspace, restart — evidence above). Disposable/private only.
- **D. Production deployment: NOT authorized, NOT claimed.** Blockers: GitHub
  publication (auth), dependency lock is dev-grade for production (uv.lock present
  and consistent, but production hardening review outstanding), no production PG
  environment, no monitoring/alerting runbook sign-off.
- **E. Controlled industrial operations: NOT authorized.** Requires held-decision
  adoptions (Task 5), independent verification, regulatory gates — all separate.

Unresolved blockers & founder actions: (1) fetch/publish the recovery package or
push the branch (commands in package README); (2) run
`scripts/laya_rc_verification.py` on a ≥4 GB machine to close Config B;
(3) founder decisions per Task 5 for any transformed-execution scope.

**Founder acceptance is requested against the exact final SHA in DELIVERY.txt
and is NOT claimed.** No MD016 started.
