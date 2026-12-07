# Baseline test execution

Date 2026-12-08 Asia/Kolkata. Shell clock sampled 2026-12-07T22:19:06Z. Baseline ed444bd37af42b605b828b0988539cc7b29e7d00. Linux Python 3.12.16. Commands ran from CRR with an isolated venv one directory above. No production code, tests, dependencies, migrations or CI definitions were edited.

| Command | Result |
|---|---|
| uv venv ../crr-audit-venv --python "$(command -v python)" | Success |
| UV_HTTP_TIMEOUT=15 UV_HTTP_RETRIES=0 uv pip install --python ../crr-audit-venv/bin/python -e '.[dev]' | 35 packages installed. Key resolutions pytest 9.2.0, ruff 0.17.6, mypy 2.4.1, FastAPI 0.165.2, SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg 3.3.9. Resolution could change because dependencies use ranges. |
| ../crr-audit-venv/bin/ruff check src tests | Exit 0, all checks passed |
| ../crr-audit-venv/bin/ruff format --check src tests | Exit 0, 95 files already formatted |
| ../crr-audit-venv/bin/mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py | Exit 0, 25 source files clean |
| ../crr-audit-venv/bin/pytest | Exit 1, **206 passed, 18 failed, one skipped** (225 collected). Starlette/httpx warning. Skip is PostgreSQL-only successor contention test. |
| CRR_DATABASE_URL="sqlite:///$PWD/../crr-audit-migration.sqlite" with ../crr-audit-venv/bin/alembic heads, upgrade head, downgrade base, upgrade head, check | All exit 0, head n5c6d7e8f9a0, model alignment reports no upgrade operations |
| CRR_DATABASE_URL=postgresql+psycopg://crr@localhost/crr ../crr-audit-venv/bin/alembic upgrade head --sql | Exit 0, 711 lines generated. Offline output only. |
| UV_HTTP_TIMEOUT=15 UV_HTTP_RETRIES=0 uv pip install --python ../crr-audit-venv/bin/python --only-binary :all: 'pgserver==0.1.4'; pgserver.get_server on a temporary directory | Binary installed outside checkout. Runtime startup failed before DB connection with AF_UNIX PermissionError. Live PostgreSQL migration, alignment and concurrent successor test blocked in this environment. |

## Date-dependent integration findings

All 18 ordinary failures are in tests/test_reservation_api.py. That fixture fixes agreement and opportunity expiry to 2026-12-01 UTC but drives workflows from datetime.now(UTC). The real-clock reservation rejects these expired agreements with AGREEMENT_WINDOW_CLOSED. Several negative tests fail before reaching their intended branch, and transaction/execution tests fail in setup. Preserve production time checks and repair deterministic fixtures after authorization.

One diagnostic rerun used the file below passed to pytest in-process. A frozen-clock first attempt passed 18/19 and exposed equality on a correction timestamp that must increase. A second run with the ticking diagnostic passed **19/19**. The ordinary CI-equivalent result remains red. The diagnostic was scratch-only and only alters module clocks in its own process.

```python
from datetime import UTC, datetime, timedelta
from time import monotonic
import pytest

start = monotonic()

class AuditClock(datetime):
    @classmethod
    def now(cls, tz=None):
        stamp = datetime(2026, 11, 20, 12, tzinfo=UTC) + timedelta(seconds=monotonic() - start)
        return stamp.astimezone(tz) if tz else stamp.replace(tzinfo=None)

class ClockPlugin:
    def pytest_collection_modifyitems(self, items):
        import crr.api, crr.reservation_api, crr.transaction_api, crr.execution_api
        for module in (crr.api, crr.reservation_api, crr.transaction_api, crr.execution_api):
            module.datetime = AuditClock
        for item in items:
            item.module.datetime = AuditClock

raise SystemExit(pytest.main(
    ["tests/test_reservation_api.py", "-q", "--tb=short"], plugins=[ClockPlugin()]
))
```

Re-run on PostgreSQL 16 where runtime startup is permitted. Apply upgrade/downgrade/rebuild/check on an isolated empty test database, then run the PostgreSQL successor test named in .github/workflows/ci.yml. Expand concurrency coverage to reservations/transactions before live operation in an approved engineering phase.
