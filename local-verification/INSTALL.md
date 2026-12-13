# Reproducible installation (MD018-FINAL Section 14.1, 14.5)

## Supported operating systems / runtime

- Linux x86_64 (verified on the VPS: Python 3.13.18, GCC 14.2.0). macOS/Windows
  supported in principle for the deterministic core (pure Python + SQLite/PostgreSQL);
  the Laya native runtime requires Linux x86_64 with >= 8 GB RAM.
- Python >= 3.13 (developed on 3.13.18).
- PostgreSQL 18 (verified: 18.6) for production-grade regression; SQLite for dev/tests.

## Steps

```bash
# 1. clone the delivered source (see DELIVERY manifest in the recovery bundle)
git clone <delivery> crr && cd crr

# 2. reproducible environment from the lockfile
uv sync --locked            # preferred; fails if uv.lock is stale
# alternative:
python -m venv .venv && .venv/bin/pip install -e .  # plus dev deps per uv.lock

# 3. database: install PostgreSQL 18, create role+db, then migrate
createdb crr && psql crr -c "CREATE ROLE crr LOGIN PASSWORD '<from env template>'"
# set CRR_DATABASE_URL (see ENVIRONMENT_TEMPLATE.env), then:
alembic upgrade head        # migrations are PG-verified; head = s2a3b4c5d6e7

# 4. optional Laya runtime (model host only; never required by the core):
.venv/bin/pip install -r requirements-model.txt   # pinned, sha256 recorded

# 5. run verification
python local-verification/verify.py
```

## Database migration commands

```bash
CRR_DATABASE_URL=postgresql+psycopg://crr@127.0.0.1:5432/crr alembic upgrade head
alembic current          # expect s2a3b4c5d6e7
alembic heads            # single head
```

SQLite dev: `CRR_DATABASE_URL=sqlite:///./crr.db python scripts/demo_seed.py`
