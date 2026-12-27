# MD020C Regression Report

Final candidate: `f96729c` (+ subsequent doc commits) on `eng/md020-integrated-product`.

## Results

| Configuration | Passed | Failed | Skipped | Duration |
|---|---:|---:|---:|---:|
| SQLite only (no PG) | 710 | 0 | 35 | 467 s |
| **PostgreSQL enabled** (`CRR_TEST_POSTGRES_URL` + `CRR_PG_CONTAINER`) | **743** | **0** | **2** | 476 s |

The PostgreSQL-backed run re-executed every previously PostgreSQL-gated test
against the Docker PostgreSQL 16 environment.

## Skip reconciliation (all 35 -> 2)

| Cause | Count | Disposition |
|---|---:|---|
| PostgreSQL-gated (`test_postgres_foundation` 26, `test_cloud_durable` 6, `test_genesis_md018` 1, `test_phase1_conformance_closure` 1) | 34 | **Executed and passed** with `CRR_TEST_POSTGRES_URL` (+ `CRR_DATABASE_URL` for the conformance test, matching CI); 1 passed separately |
| Laya hardware-blocker path (`test_intelligence_g04:226`) | 1 | Remains skipped by design: it exercises the < 8 GB blocker, which cannot be safely simulated on a 16 GB host |

No test was weakened, removed, or given an artificial timeout.

## Quality gates (at the last CI-verified commit `6f7d940`; re-checked locally this session)

- `ruff check src tests`: clean (verified again this session)
- `ruff format --check`: clean
- mypy (CI scope, 28 files): clean
- GitHub Actions on PR #57: all four checks passed (`test`/`postgres` x push/pull_request)

## Notable
- 33 additional passes versus the SQLite run are exactly the PostgreSQL-backed
  tests, confirming the backend path executes real PostgreSQL semantics.
