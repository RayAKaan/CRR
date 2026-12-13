# Acceptance criteria (Section 14.20)

A stage PASSES only if its explicit criteria hold; otherwise it is FAILED or BLOCKED
(with reason). Never is a blocked stage reported as passed.

| Stage | Acceptance criteria |
|---|---|
| PREREQ | venv present, uv.lock present, python >= 3.13 |
| INSTALL | `import crr; create_app()` succeeds; version printed |
| MIGRATE-SQLITE | fresh seed+alembic head succeeds on empty SQLite |
| REGRESSION-SQLITE | all non-PG test files: 0 failed (skips must be explained; currently 2 known skips) |
| REGRESSION-PG | test_postgres_foundation + test_migrations pass against CRR_PG_URL |
| FROZEN-CASES | 200 scale cases + 2 base cases all pass; leak scan clean |
| BENCHMARKS | A,B,E,F,G EXECUTED; C BLOCKED; D PARTIAL; suite digest stable across runs |
| ASSURANCE | 7/7 in-process checks pass |
| JOURNEYS | B 11/11, C2 14/14, G07 7/7, G12 9/9, A/F/G/H/I/J/K/L 16/16 against a live server |
| LAYA-01/02 | BLOCKED on < 8 GB host; on a qualifying host: provider loads, inference completes, revision pinned, fallback deterministic |
| GEN-01 | BLOCKED without approved provider; with one: real inference recorded with cost accounting + provenance |
| PERF | 64 parallel reads complete; p95 within declared budget (recorded, not asserted to a fabricated number) |
| BACKUP-RESTORE | bundle sha256 matches SHA256SUMS; restored HEAD == REFS HEAD; spot tests pass |

## Expected output schemas
- API envelope/error: `contracts/envelope.schema.json`, `contracts/error.schema.json`
- Assessment: `contracts/assessment_response.schema.json`
- Benchmark record: `benchmarks/arms_A_G_frozen_record_v1.json` (schema in the record itself)
- Verification results: `local-verification/results.json` (`{stages: {name: {status, detail, ...}}, summary}`)
