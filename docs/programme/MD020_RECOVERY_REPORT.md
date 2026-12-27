# MD020 Recovery Report

## Bundle

| | |
|---|---|
| Bundle | `H:\CRR-recovery\crr-md020-final.bundle` |
| Type | git bundle (complete history, branch `eng/md020-integrated-product`) |
| Integrity manifest | `H:\CRR-recovery\md020-restore.manifest.json` (relative path, size, SHA-256 per file) |
| Restore location | `H:\CRR-recovery\md020-restore` (isolated, not the working directory) |

Excluded: credentials, secret configuration, model weights, logs, scratch databases, and
unrelated files. Nothing outside the tracked source tree is included.

## Restoration stages

| Stage | Result | Evidence |
|---|---|---|
| Archive extraction | PASS | `git clone --branch` from the bundle succeeded |
| Manifest integrity | PASS | 622 files, 0 missing, 0 extra, 0 checksum mismatch |
| File count | PASS | 622 files, 6,073,845 bytes |
| File checksums (SHA-256) | PASS | every file matches the recorded digest |
| Source identity | PASS | restored HEAD = `71488bc`; tree equals the original tree hash |
| Dependency reconstruction | PASS | `uv lock --check` resolves 42 packages offline from the committed lockfile (a fresh venv install was not performed) |
| Database initialization | PASS | alembic upgrade head: 24 migrations, 47 tables, head `v0a1b2c3d4e5` |
| Application startup | PASS | restored source imported from the restored `src`; `/health` 200; `/ready` 200 |
| Smoke tests | PASS | `test_bootstrap`, `test_migrations`, `test_security_api`: 9 passed (re-run subset after the final docs commit: 8 passed) |
| Persistence behaviour | PASS | wrote an organization, reopened in a new session/connection, read it back |

## Limitations

An isolated restoration performed by the same engineering agent is **not** independent external
validation. Dependency reconstruction verified lockfile consistency offline; a full fresh
virtualenv install was not performed in this session.
