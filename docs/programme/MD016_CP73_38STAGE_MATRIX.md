# MD016 CP73 — Authoritative 38-Stage Demo Matrix (GOV-016-SF-01)

Driver: `scripts/demo_md016_38.py` (committed on `release/crr-rc1-integration` as
`4cb4cd48557891217270880bcaeb0bb7f7aa497a`, tree `6b83430eecce54a7d2c5b3dfaa23e0ae9ce45038`).

Execution environment: disposable PostgreSQL 18.6.0 (127.0.0.1:55432, datadir `/var/tmp/pgdata-rc1`),
fresh database `crr_demo16` created + migrated by alembic `upgrade head` (`alembic_version=h1a2b3c4d5e6`),
Python 3.13 venv `/home/user/.venv` with locked deps (`uv lock --check` exit 0, 42 packages).
Run: `PATH=/var/tmp/pg-bin/postgresql-18.6.0-x86_64-unknown-linux-gnu/bin:$PATH \
/home/user/.venv/bin/python scripts/demo_md016_38.py`

Latest authoritative run (2026-12-10): **36/38 PASS, 0 FAIL, 2 BLOCKED**.

| # | Stage | Result | Evidence |
|---|-------|--------|----------|
| 1 | Clean installation | PASS | `uv lock --check` exit 0; `import crr` OK |
| 2 | DB migration | PASS | fresh PG 18.6 db, alembic exit=0, `alembic_version='h1a2b3c4d5e6'` |
| 3 | Authentication | PASS | workspace cookie login 303; unauth API 401; Bearer 200 |
| 4 | Resource intake | PASS | GET /v1/resources 200 (HDPE offcut 100 t, SA-RYD) |
| 5 | Demand intake | PASS | GET /v1/demands 200 (HDPE pellet 10–30 t @100 SAR/t) |
| 6 | Capability intake | PASS | GET /v1/capabilities 200 (200 t/window, 50 SAR/t input) |
| 7 | Approved synthetic knowledge lookup | PASS | catalogue bindings `resource-state/rst_demo16/1` → 200; definitions material → 404 (not bound), synthetic-only tenant scope |
| 8 | Optional Laya-assisted interpretation | **BLOCKED** | host MemTotal ≈ 1,982 MB; every load config OOM-killed (MD015 evidence, CP09 anon-rss 1,280,828 kB); `scripts/laya_rc_verification.py` ready for a ≥4 GB host; deterministic advise used at stage 9 |
| 9 | Human review of advisory results | PASS | advise `material-classification` → 200, authorization NONE, human_review_required true, provider deterministic-fallback |
| 10 | Direct route | PASS | 3 candidates, 1-leg routes |
| 11 | Single-transformation | PASS | depth-1: 3 candidates incl. TRANSFORMATION leg, FEASIBLE |
| 12 | Two-transformation | PASS | depth-2: 4 candidates incl. 2-leg chains |
| 13 | Mandatory unknown handling | PASS | no-economics assessment 200, incomplete economics unranked |
| 14 | Invalid intermediate rejection | PASS | fail-closed, 200 with rejections |
| 15 | Complete economics | PASS | economics statuses include COMPARABLE |
| 16 | Partial economics | PASS | economics without transport cost → PARTIAL disclosed |
| 17 | Processor contribution | PASS | shown separately, not merged into economics |
| 18 | Bounded optimization | PASS | `/v1/assessments/optimize` → OPTIMAL_WITHIN_DECLARED_MODEL, planned=1 |
| 19 | Counterfactual comparison | PASS | `/v1/assessments/scenario` hypothetical active=true, mutates_canonical_state=false |
| 20 | Search truncation disclosure | PASS | completeness block `{truncated, evaluated_routes, returned_results, limits}` |
| 21 | Opportunity freshness | PASS | POST /v1/opportunities 201; revalidate verdict FRESH |
| 22 | Supported commercial proposal | PASS | offer 201 OPEN |
| 23 | Agreement | PASS | offer ACCEPTED (buyer token + If-Match) → agreement 201 |
| 24 | Exact reservation | PASS | reservation 201, quantity Decimal-exact 20.000 t |
| 25 | Authorized synthetic execution | PASS | transaction SCHEDULED → execution 201 status PLANNED (no physical claim) |
| 26 | Reported activity | PASS | planned op → reported op 201 (report ≠ verified) |
| 27 | Claim-specific evidence | PASS | exhibit/admission/claim/determination PUTs all 201, claim keyed to reported op id |
| 28 | Verification determination | PASS | determination result PARTIAL (claimed 18 of reported 20 t), synthetic reviewer independence enforced |
| 29 | Correction history | PASS | correction POST 201 (append-only, execution:correct scope, canonical unit) |
| 30 | Supported reconciliation | PASS | reconciliation record 201 keyed to determination |
| 31 | Derived tenant-scoped observation | PASS | advise 200, tenant-scoped |
| 32 | Unauthorized command denial | PASS | kill-switch without intelligence:admin → 403 SCOPE_REQUIRED |
| 33 | Model replacement where demonstrated | **BLOCKED** | config-based deterministic provider switching verified (MD015 CP12 A–F); real Laya checkpoint switching requires ≥4 GB environment (D3/D4) |
| 34 | Model failure and fallback | PASS | tenant kill switch → advise DISABLED; deterministic routes still 200 |
| 35 | Independent API consumption | PASS | real uvicorn subprocess on 127.0.0.1:8378, stdlib urllib only, zero CRR imports |
| 36 | Application restart | PASS | fresh uvicorn on 127.0.0.1:8379 serves persisted canonical state |
| 37 | Backup restoration | PASS | real `pg_dump` → `pg_restore` into fresh db `crr_demo16_restore`, both exit 0, identity counts verified |
| 38 | Regression check after restoration | PASS | pytest subset (security/migrations/intelligence-eval) 20 passed on restored DB |

Gate re-run at `4cb4cd4` with real PG (`CRR_TEST_POSTGRES_URL=...crr_gate_test`): **pytest 486 passed,
1 skipped, 0 failed** (95.01s). Ruff on the new driver: clean.

BLOCKED stages 8 and 33 are host-capacity boundaries (D3/D4/D5), not product defects; they remain
BLOCKED per MD014/MD016 rules and must not be redefined as passing.
