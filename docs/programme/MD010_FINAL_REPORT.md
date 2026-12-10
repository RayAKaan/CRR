# CRR — MASTER DIRECTIVE 010: INTEGRATED COMPUTATIONAL PRODUCT COMPLETION AND ENGINEERING ACCEPTANCE PACKAGE

**Date:** 2026-12-10 (Asia/Calcutta) · **Branch:** `feat/mvp-10-core-product` ·
**Baseline:** `5df3f1068aa311092effc48ffc95e6f58fdd08d2` (MD009 accepted) ·
**Remote main:** `2a782b1ac4b81b076b277e165e7bbfd5af172ba8` (unchanged; GitHub /user → 401)

## 1. Executive verdict

The integrated computational product is **coherent, tested and demonstrable within its
synthetic, read-only boundary**. MVP-10 added the smallest missing capabilities (hypothetical
scenario primitive, actionable blocker remediation, knowledge-revision provenance,
indexed transformation retrieval), corrected **one confirmed defect** (supplier net
recovery), and added a 17-case independent reference oracle plus a seeded 10–10000
benchmark. Full suite: **364 passed / 27 skipped** (PG-gated skips preserved, not claimed
as passing). Commercial validation, independent validation, production readiness and
operational authorization remain **not established** — acceptance here is development
acceptance only.

## 2. Founder decision records

- MD009 accepted as completed preparation (A.1); MD009 State B retained as historical
  status, not evidence of value (A.4). MVP-8 acceptance at `52a95c7…` preserved, synthetic
  scope only (A.2); 27 PG skips remain outstanding.
- Engineering/commercial workstream separation recorded (MD010 §1): this agent builds the
  product; outreach/discovery belongs to the separate workspace; handoff in
  `MD010_COMERCIAL_HANDOFF.md`.
- GOV-009-SF-01 consumed by MD009 acceptance; MD010 executed under the bounded engineering
  governance established at Checkpoint 00 (recovery verified first; no unreviewed main
  changes; no new authority assumed).

## 3. Verified repository baseline

cwd `/home/user/CRR`; branch `feat/mvp-10-core-product`; HEAD verified per commit below;
remote main `2a782b1…`; ancestry: main is ancestor of HEAD; working tree clean at each
commit; GitHub authentication 401 (no write access); CI config `.github/workflows/ci.yml`
(test + postgres jobs) inspected.

## 4. Programme reconciliation

DECISIONS.md / STATUS.md / governance records inspected; MD009 records consistent with
commits `449b967`–`5df3f10`; no contradictions found between founder decisions, local
history and documentation; historical records preserved (P00–P22 not replaced).

## 5. Architecture audit

30-dimension capability matrix with per-item evidence in `MD010_ARCHITECTURE_AUDIT.md`.
Summary: discovery, transformation (single-hop), economics, blockers, APIs, workspace,
security = implemented (some with documented limitations); optimization, network
intelligence, physical execution, commercial coordination = outside boundary/deferred;
PG assurance and publication = blocked by external dependency.

## 6. Product capability matrix

See §5 and `MD010_ARCHITECTURE_AUDIT.md`; customer-facing truthful matrix (implemented /
limitation / synthetic-only / dependent / not implemented) is mirrored in the handoff doc
for the commercial workstream.

## 7. Implemented changes (this milestone)

1. `POST /v1/assessments/scenario` — read-only hypothetical/counterfactual assessment
   (overrides: `additional_quantity`, `established_quality_keys`, `transport_cost_per_unit`;
   in-memory copies only; 422 on empty overrides or transport-without-economics; response
   marked `hypothetical` with `mutates_canonical_state=false`).
2. Blocker `remediation` hints (advisory, category-level) in domain + API + response schema.
3. `knowledge_revision` (`synthetic-fixtures-2026-12-10-r1`) cited in every assessment
   provenance; third synthetic material family (`synthetic_occ_bales`) added.
4. Transformation input-state index (`_transformations_by_input_state`) — identical
   semantics, removed repeated per-source scans.
5. **Confirmed defect fix:** supplier net recovery now subtracts processing/transport/fixed
   per contract (was returning gross material price); regression test added.
6. `tests/test_mvp10_reference_oracle.py` (17 hand-derived oracle cases).
7. `benchmarks/mvp10_assessment_benchmark.py` + results JSON.
8. Schema additive updates (`remediation`, `hypothetical`); base API surface test passes
   (no path/method removed; additive only).

## 8. Canonical domain findings

Industry-agnostic core confirmed (OCC oracle works with zero core changes); canonical /
declared / derived / hypothetical / verified / unknown remain distinct; exact arithmetic
preserved; no wholesale rewrite; no representation defect found.

## 9. Knowledge infrastructure findings

Versioned revision now cited in provenance; synthetic fixtures remain clearly marked and
NOT ADMITTED; MD008-G/MD009 proposals stay NOT ADMITTED; catalogue API default-disabled;
no external claims promoted to normative knowledge.

## 10. Deterministic reasoning findings

FEASIBLE/INFEASIBLE with rejection codes; mandatory unknowns block ranking; UNKNOWN
economics blocks ranking; PARTIAL disclosed but unranked; unimplemented conditions exposed
as limitations. No silent passes found.

## 11. Resource discovery results

Both directions share one evaluation path; tenant isolation enforced (oracle test);
bounded scan disclosed (60 demands / max 50 → scanned 50, API completeness truncated);
index retrieval identical results (full suite unchanged).

## 12. Transformation routing results

Direct + single-transformation verified incl. yield-driven ranking flip (hand-derived
2100/1440/1900 SAR oracle cases). Multi-hop: design + founder decision package
(DP-MD010-1), not implemented (consequential contracts).

## 13. Economic reasoning results

Buyer/Supplier perspectives exact-arithmetic; supplier-net defect corrected and
regression-tested; PARTIAL/UNKNOWN/INCOMPARABLE excluded from ranking with disclosed
`missing`/`not_included`/`reasons`; no zero-filling; no global optimality claims.
PROCESSOR perspective deferred (DP-MD010-2).

## 14. Blocker intelligence results

Categories + quantified shortfalls (incl. source-unit, e.g. kg) + new remediation hints;
scenario endpoint demonstrates blocker resolution *hypothetically* (90 t available vs 80 t
min) with canonical non-mutation proven by re-query.

## 15. Computational API results

Three assessment endpoints + existing surface; versioned contracts; scoped auth
(`assessments:compute`); envelope v1/0.1; stdlib example client passes end-to-end over
live HTTP; scenario response validates against the response schema.

## 16. Integrated product experience

Workspace audited: complete workflow present (intake → datasets → run → results/blockers/
completeness → export JSON/CSV); demo journey 12/12 via `scripts/demo_run.py`; synthetic
marking preserved; no unnecessary UI changes made.

## 17. Mathematical reference evidence

`tests/test_mvp10_reference_oracle.py`: 17 cases, every expectation derived by hand in
the test from contract semantics — the engine is not its own oracle.

## 18. Computational benchmarks

`benchmarks/results/mvp10_benchmark_20261210T171026Z.json` (seed 11, commit recorded):
n=10 → 3.4 ms resource-first; n≥100 → flat ≈14–17 ms resource-first / ≈8–9 ms
demand-first because scans are bounded by limits (50/50/500) with `truncated=true`
disclosed; index build ≈0.02 ms at n=10000. Bounded search is not represented as
exhaustive; no performance-superiority claims made.

## 19. Security findings

Re-review per CP14: fail-closed credential lifecycle, tenant-scoped object authorization,
deny-by-default, validated inputs, body cap (Content-Length only — documented), HttpOnly/
SameSite=Lax cookie + logout invalidation, process-local rate limit, safe error envelope,
escaped workspace rendering, seeder safeguards (non-SQLite + existing non-empty SQLite
refused). No new defect; nothing weakened; assessment services remain read-only
(negative tests pass).

## 20. PostgreSQL assurance

**Blocked (external dependency), preserved honestly:** 27 PG-gated tests skipped locally;
no PG binaries re-provisioned (workspace budget); CI `postgres` job is the authoritative
path once a PR exists; reproducible Docker procedure in `MD009_TECHNICAL_ASSURANCE.md`.
MVP-7 PG results are not used as evidence for MVP-8/10 functionality. Not claimed as
passing.

## 21. Complete test results

`pytest -q`: **364 passed, 27 skipped** (all skips are PG-gated `CRR_TEST_POSTGRES_URL`
guards), 0 failed. `ruff check src tests scripts benchmarks`: clean. `ruff format
--check src tests scripts`: 127 files clean. `mypy` CI scope (26 files): clean.
`alembic upgrade head` + `alembic check` on SQLite: clean. Demo journey: 12/12 steps.

## 22. Deployment reproducibility

Clean-install → test → migrate → seed (fresh file) → demo journey reproduced in this
session; recovery package (`/home/user/mvp10-recovery/`) verified by import into a
disposable repository (identical SHAs and tree IDs). Production blockers documented
(§19/§20 above + no public deployment authorized).

## 23. Demonstration instructions

```bash
uv sync --locked --extra dev
CRR_DATABASE_URL=sqlite:////tmp/demo.db python scripts/demo_seed.py   # fresh file only
python scripts/demo_run.py                                            # 12-step journey
# API: python examples/assessment_client.py  (resource, demand, scenario)
```

## 24. Remaining defects

None open in scope. Known documented limitations (not defects): Content-Length-only
body cap; process-local rate limiter; SameSite=Lax without CSRF token; single transport
leg; label-based regulatory/safety; value-level quality matching unimplemented; bounded
scan; single-hop routing.

## 25. Remaining architectural decisions

DP-MD010-1 (multi-hop routing), DP-MD010-2 (PROCESSOR perspective), DP-MD010-3
(publication authority) — consolidated in `MD010_ROADMAP.md`; none implemented without
approval.

## 26. Repository delivery status

Branch `feat/mvp-10-core-product`, commits over `5df3f10` (see commit log); working tree
clean; remote main unchanged; **not published** (401); consolidated recovery package at
`/home/user/mvp10-recovery/` (bundle + 17+ patches + SHA256SUMS + README with import/test/
PR/rollback instructions), import-tested in a disposable repo.

## 27. Commercial workstream handoff

`docs/programme/MD010_COMERCIAL_HANDOFF.md`: capabilities, truthful limitations, demo
instructions, existing MD009 research (not to be repeated), unresolved hypotheses, data/
knowledge/legal boundaries, shared gap register.

## 28. Remaining engineering roadmap

`MD010_ROADMAP.md` R1–R14 with dependencies, acceptance criteria and deferral reasons;
R1 (PG) and R2 (publication) blocked externally; R3/R4 await founder decisions; R11
awaits an independent integrator.

## 29. Founder acceptance request

Requested: bounded **development acceptance** of MVP-10 on `feat/mvp-10-core-product`
(synthetic, read-only scope; supplier-net defect correction; scenario endpoint; oracle +
benchmark evidence). Acceptance explicitly does **not** establish independent validation,
commercial validation, production readiness, PG assurance, publication, regulatory
approval or operational authorization. The acceptance reference must remain the final
commit SHA of this branch and must not be silently moved.

## 30. Recommended next engineering assignment

Smallest justified package: **(1)** founder executes publication from `mvp10-recovery/`
(closes R2 and unlocks the CI postgres job → R1); **(2)** no new feature work until
DP-MD010-1/2 decisions or customer evidence arrives — the stop rule stands; **(3)** if
customer evidence later justifies it, the smallest next computational milestone is
bounded depth-2 transformation routing behind DP-MD010-1, with oracle tests and a
contract version bump. **Do not begin MD011 automatically.**
