# MD009 Checkpoints 02–05 — technical assurance, security/compatibility review, discovery limitations, predecessor disposition

**Branch:** `research/mvp-09-market-validation`. **Predecessor reviewed:** MVP-8 @
`52a95c770c8a2619660bbde14df860b4bdfe1432` (accepted per MD009-A; acceptance reference NOT moved).

## Checkpoint 02 — PostgreSQL validation: BLOCKED (no fabricated results)

- Local PostgreSQL binaries were removed earlier for workspace-budget reasons and are
  **not** re-provisioned (standing constraint). No PG results are claimed for MVP-8 commits.
- **Authoritative path:** the repository CI `postgres` job (`.github/workflows/ci.yml`,
  `postgres:16` service) runs `alembic upgrade head`, `alembic downgrade base`, rebuild,
  `alembic check`, a PG conformance test, and the full PG-gated suite
  (`tests/test_postgres_foundation.py`, 27 tests currently skipped locally). These run on
  the PR created by the integration package (Checkpoint 01).
- **Local reproducible procedure (for a machine with Docker):**
  ```bash
  docker run -d --name crr-pg -e POSTGRES_USER=crr -e POSTGRES_PASSWORD=crr \
    -e POSTGRES_DB=crr_test -p 127.0.0.1:5432:5432 postgres:16
  CRR_DATABASE_URL=postgresql+psycopg://crr:crr@127.0.0.1:5432/crr_test alembic upgrade head
  CRR_DATABASE_URL=... alembic downgrade base && alembic upgrade head && alembic check
  CRR_DATABASE_URL=... CRR_TEST_POSTGRES_URL=postgresql+psycopg://crr:crr@127.0.0.1:5432/crr_test \
    pytest tests/test_postgres_foundation.py tests/test_migrations.py -q
  ```
- **Migration `h1a2b3c4d5e6` inspection (static, plus SQLite behavior tests):**
  - adds nullable `api_keys.expires_at`; existing rows get NULL = non-expiring → **existing
    keys remain valid** (verified by `test_key_lifecycle…` on SQLite and by the SQL
    semantics: nullable, no default, no backfill of a value);
  - expired keys fail closed (`401 KEY_EXPIRED`) — tested; revoked keys fail closed —
    tested; rotation is attributable (`rotated_from`, old key revoked) — tested;
  - `alembic check` clean (models match migrations); downgrade drops the column (data in
    it is lost — documented rollback implication: rotation/expiry metadata only, no
    credential secrets are ever stored, so rollback loses only expiry metadata);
  - PG-specific validation (concurrent authorization-sensitive behavior, index/constraint
    behavior under PG) remains **blocked pending CI** — recorded as external dependency.
- MVP-7's earlier PG run (326 passed / 1 skipped) is **not** treated as evidence for MVP-8
  functionality (per directive).

## Checkpoint 03 — focused security and compatibility review

| Area | Finding | Classification / action |
|---|---|---|
| `EconomicsStatus.PARTIAL` enum addition | Additive enum value in assessment responses. Tolerant clients (ignore unknown enum) unaffected; strict clients that whitelist enum values could reject. Response schema (`contracts/assessment_response.schema.json`) already includes PARTIAL; contract doc updated at `cccd515`. | **Documented limitation** (additive; disclosed). No request schema changed; no existing field removed/narrowed — proven by `tests/base_api_paths.json` + contract tests. |
| Existing request/response schemas | No breaking changes: no path/method removals; new endpoints additive; new response fields optional/additive. | **Confirmed correct** (additive-only, tested). |
| Error semantics | New codes `KEY_EXPIRED`, `PAYLOAD_TOO_LARGE`, `RATE_LIMITED` are additions to the same error envelope; existing codes unchanged. | **Confirmed correct** (additive). |
| Auth changes | API-key auth unchanged; added fail-closed expiry. Workspace cookie: `HttpOnly`, `SameSite=Lax`, `max_age=8h`, deleted on logout. Lax blocks cross-site POST cookie sending, which mitigates CSRF on the state-changing workspace forms; no separate CSRF token exists. | **Documented limitation** (CSRF mitigated by SameSite=Lax, not by token; a stricter `Strict` or Origin-check could be added later if evidence requires). Session expiry = cookie max_age 8h + server-side key validity check on every request. |
| Workspace unsafe input rendering | All interpolated values pass through `_esc()` (html.escape quote=True); tested pages contain no forbidden claims; stored XSS requires a user-controlled field rendered unescaped — none found in review of `workspace_api.py`. | **Confirmed correct** (reviewed); keep `_esc` mandatory. |
| Synthetic intake | Workspace entry requires an authenticated key with `assessments:compute` or `admin:*`, writes only into the caller's tenant, provenance-marked; duplicate ids → safe 400; idempotent dataset loading; demo seeder refuses non-SQLite **and now refuses an existing non-empty SQLite file** (defect fixed this checkpoint: previously an arbitrary existing SQLite DB could be migrated+seeded). | **Confirmed defect → fixed** (`scripts/demo_seed.py` + negative test; engine type alone ≠ disposable). |
| Body-size cap | Enforced via `Content-Length` header only; chunked transfer-encoding without Content-Length bypasses the pre-read check. | **Documented limitation** (single-process reference deployment behind a proxy that sets Content-Length; note for production). |
| Rate limiter | Process-local fixed window; per-process counters, resets on restart; not shared across replicas. | **Documented limitation** (already disclosed). |
| Demo environment | `demo_run.py` uses a temp dir and 127.0.0.1 only; `demo_seed.py` now refuses existing non-empty DBs. | **Confirmed correct after fix.** |

## Checkpoint 04 — benchmark and discovery limitations

- The n=1000 benchmark scanned 50 of 1000 demands (`records_available=1000`,
  `records_scanned=50`, `truncated=true` — disclosed since `cccd515`). It is **not**
  represented as exhaustive evaluation of 1,000 opportunities.
- Ordering: demands scanned `ORDER BY Demand.id LIMIT max_demands`; sources likewise. A
  commercially valuable candidate whose id sorts beyond the window is **not discovered**;
  the API discloses this via `records_available_for_consideration` vs `records_scanned` and
  `completeness.truncated`, and the ranking note states it is not network-wide. The engine
  never claims an undiscovered opportunity does not exist.
- Reference case: `test_assessment_provenance_discloses_available_vs_scanned_records`
  demonstrates a known candidate outside the scan window being excluded while truncation is
  flagged. Classification: **documented limitation** (bounded scan). No new search
  infrastructure built (per directive: none without evidence); if commercial evidence later
  requires controlled continuation, the smallest correction would be a safe offset/
  continuation parameter on the existing disclosed scan — not built now.

## Checkpoint 05 — predecessor disposition (classification of all findings)

| Finding | Classification |
|---|---|
| MVP-8 acceptance at `52a95c7…` recorded; GOV-008-SF-01 expired; Directive 008 closed with preserved open items | **Confirmed correct** (recorded, MD009-A) |
| Publication of MVP-7/MVP-8 branch | **External dependency** (no write access; integration package prepared; not claimed) |
| 27 PG-gated tests for MVP-8 commits | **External dependency — blocked locally**; CI postgres job is the authoritative path; procedure prepared; no results fabricated |
| Demo seeder could seed into an existing non-empty SQLite DB | **Confirmed defect → fixed** (this branch) + regression test |
| PARTIAL enum / new error codes | **Documented limitation** (additive, disclosed, schema-documented) |
| CSRF token absent (SameSite=Lax mitigation) | **Documented limitation** |
| Body cap via Content-Length only | **Documented limitation** |
| Rate limiter process-local | **Documented limitation** |
| Bounded scan may exclude valuable candidates; disclosed | **Documented limitation** (no engine change without evidence) |
| Catalogue/knowledge activation | **Confirmed correct** (default-disabled; NOT ADMITTED; tested) |
| Held normative decisions (P3-N01/N03/N05) | **Unchanged** — not adopted |

No corrections materially changed the accepted MVP-8 scope: the only code change on this
branch so far is the demo-seeder safeguard (demonstration reliability), which does not alter
any accepted contract; therefore **no updated founder acceptance statement is required** and
the acceptance reference remains `52a95c7…`.
