# Phase 4 foundation evidence

The independent foundation is locally verified. GitHub publication, remote checks and the merge record are tracked in [status](STATUS.md). Phase 3 contract disposition remains [partial](PHASE_03_RATIFICATION.md).

## Reproducible environment and dependency policy

Reference target is Ubuntu 24.04 x86-64 in CI with CPython 3.12.16, uv 0.13.13, setuptools 80.10.2 and PostgreSQL major 16. The local verification used Debian 13 x86-64, glibc 2.41, C.UTF-8, UTC, PostgreSQL and client utilities 16.2, and psycopg and psycopg-binary 3.3.10. CI's PostgreSQL image tracks the latest patch for major 16. The server patch is a verification variable. Windows reproduction of the historical 34 API failures remains open because this environment has no Windows runtime. Use Linux for development and verification.

[pyproject.toml](../../../pyproject.toml) declares package compatibility. [uv.lock](../../../uv.lock) pins the resolved runtime and development packages with published artifact hashes. The verified build uses FastAPI 0.166.0, Pydantic 2.14.4, Starlette 1.10.0, HTTPX 0.29.0, Alembic 1.20.1, SQLAlchemy 2.1.10 and Uvicorn 0.56.0. To change dependencies, use a focused lock update, inspect dependency and license metadata for changes, run an advisory scan and rerun both CI jobs. The 2026-12-09 locked `uv audit --locked --python-version 3.12` run reported no known advisories or adverse project statuses for 41 packages. Technical evidence does not substitute for approval of licenses for a particular deployment or AI model.

From the checkout root, run:

```sh
uv --version
uv lock --check
uv sync --locked --extra dev
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest -q
```

The second isolated environment used `UV_PROJECT_ENVIRONMENT=../crr-md5-clean`. It installed 40 packages, passed Ruff and mypy (25 source files), passed **257 tests** with 12 expected PostgreSQL skips, and loaded application and packaged `CRR-UNITS-0.1` data. The installation verified `crr-bootstrap --help` and synthetic bootstrap on migrated SQLite with enforced foreign keys. An earlier synthetic bootstrap failed its foreign key check. The bootstrap now flushes the organization before the actor and the actor before the key inside the same transaction. The HTTPX TestClient deprecation warning is tracked as a compatibility concern. Proposed Phase 3 command JSON Schema and register shape checks run in ordinary CI. Schema validation preserves the distinction between a schema that is structurally valid and a contract that has been ratified.

For local application development, use a fresh synthetic SQLite file, with `CRR_DATABASE_URL=sqlite:///./crr.db` or an explicit local database URL. See the [bootstrap instructions](../../../README.md#running-the-reference-api). Keep the bootstrap token outside Git and logs. For PostgreSQL integration, provision a local PostgreSQL 16 server bound to loopback with a disposable database named with the suffix `_test`. Match the client utilities to the server major. The test role needs schema creation and, for the recovery drill, database creation. Restrict these grants to an isolated test instance. Use a synthetic account in automated CI and separate credentials and targets for any future staging or production.

## PostgreSQL, recovery and integration

Set `CRR_TEST_POSTGRES_URL` to the synthetic local `postgresql+psycopg` URL. For the existing migration round trip and successor test, also set `CRR_DATABASE_URL` to that same disposable target. Run the PostgreSQL job in [CI](../../../.github/workflows/ci.yml) or reproduce it locally:

```sh
uv run --locked --extra dev alembic upgrade head
uv run --locked --extra dev alembic downgrade base
uv run --locked --extra dev alembic upgrade head
uv run --locked --extra dev alembic check
uv run --locked --extra dev pytest tests/test_phase1_conformance_closure.py::test_postgresql_parallel_successor_creation_has_one_winner tests/test_postgres_foundation.py -q
```

Run the downgrade sequence only on a newly provisioned disposable database. The 16.2 run passed all migration steps with no pending model differences at head `n5c6d7e8f9a0`. Its tests passed **12 of 12**. Each new test migrates a fresh UUID-named schema, sets READ COMMITTED and bounds DB waits. Competing requests use independent sessions with a common start barrier and assert both permissible serialized orders where appropriate. The tests verify persisted outcomes; they do not imply coverage of every lock interleaving. See the [PG3 register](postgres_evidence.csv).

The recovery test uses real version 16.2 `pg_dump` and `pg_restore` on the synthetic schema. It restored into a newly created separate database, checked the migration revision, exact Reservation record, idempotency record and outbox row, and removed the generated archive and restore database. Restore credentials were passed via subprocess environment. This single-schema exercise does not establish production recovery time or points, encrypted archival retention, failover, PITR, or backup privileges. An operational release requires a separately owned recovery rehearsal and retention decisions.

The synthetic integration started from a seeded agreement and actual mutation endpoints. It reserved exact quantities, scheduled the covered transaction, opened execution and created a pickup plan without an occurrence or physical quantity. Competing allocations and revoked replay are guarded by dedicated negative cases. No actual dispatch, regulator integration, independently verified physical outcome or change to Jev was involved.

## Exact integrity, security, and compatibility

- CI-01 and CI-02 code on main is preserved. Four conversion round-trip edge cases exercise exact recovery under a deliberately low decimal precision. CI-03 source/output allocation and any backfill remain held by P3-N02.
- The existing tenancy, object, scope and authorization suites ran in the ordinary job. The live database test verifies revocation also denies a request which previously committed. Existing reservation lookup is tenant-scoped and returns the current object. The P3-N03 proposed immutable and actor-bound receipt is a distinct contract.
- Competing holds, hold/release, state successor, and transaction coverage returned coherent serialized outcomes. The rollback test flushes writes in the transaction before injecting a failure, then checks that stock, idempotency and outbox counts all remain unchanged. This evidence covers those tested paths.
- Test fixture setup now respects real PostgreSQL foreign keys, including the demand referenced by its opportunity. This is a test-only adjustment and does not affect production storage models. No migration revisions, normative protocol, or v1 business request shapes were changed.

## Bounded timing observations

On the Debian x86-64 reference host described above, the final cached clean environment's ordinary suite reported 19.25 seconds for 257 passes and 12 PostgreSQL skips. The subsequent PostgreSQL run reported 14.13 seconds for 12 passes, including migrated fixtures and the recovery exercise. Each is one wall-clock observation. Neither measures request latency or throughput, and the executor did not expose a reliable physical CPU model or quota. Keep the larger [Phase 3 benchmark workloads](../phase-03/benchmark_workloads.csv) unmeasured pending a controlled comparative run.

## Local operational diagnostics

`GET /health` keeps its liveness response. `GET /ready` probes database reachability and returns a generic 503 if the probe raises a database error. An operator must still verify migrations separately. For any future deployment, set database connection budgets and a probe timeout in the approved runtime and restrict the diagnostic endpoints to the intended audience.

`crr.requests` emits status, route template, duration, and a server-generated trace ID. Existing response and event request IDs stay compatible. The new log excludes request bodies, raw paths and queries, credentials, caller-supplied IDs, and database exception details. Migration logging preserves existing application loggers when Alembic runs in-process. To collect these records, configure application INFO logging and an approved structured sink. Review infrastructure and server access logs separately for raw URLs, and use Uvicorn's `--no-access-log` when local requests may expose fixture identifiers. Test-only PostgreSQL credentials, migration tooling, and fixtures must remain separate from any future deployed service.
