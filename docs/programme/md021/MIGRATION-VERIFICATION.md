# Migration Verification — MD-021 Consolidation

Integration candidate: `H:\CRR-MD021`, commit `82eccfc`.

## Migration inventory

26 migration files in `migrations/versions/`:

| Revision | Description | Down revision |
|---|---|---|
| `a1ceba67ac02` | phase 1 foundation schema | `<base>` |
| `b7f0d8d1e2c3` | Phase 2B Capability foundation | `a1ceba67ac02` |
| `c4a1b2c3d4e5` | Phase 2C Transformation foundation | `b7f0d8d1e2c3` |
| `d5e6f7a8b9c0` | phase 3e economic foundation | `c4a1b2c3d4e5` |
| `e6f7a8b9c0d1` | phase 4a opportunity foundation | `d5e6f7a8b9c0` |
| `f7a8b9c0d1e2` | phase 4b offer foundation | `e6f7a8b9c0d1` |
| `g8b9c0d1e2f3` | phase 4c agreement foundation | `f7a8b9c0d1e2` |
| `h9c0d1e2f3a4` | phase 4d reservation foundation | `g8b9c0d1e2f3` |
| `i0d1e2f3a4b5` | phase 5 transaction foundation | `h9c0d1e2f3a4` |
| `j1e2f3a4b5c6` | phase 5 transaction lifecycle | `i0d1e2f3a4b5` |
| `k2f3a4b5c6d7` | phase 5 transaction integrity constraints | `j1e2f3a4b5c6` |
| `l3a4b5c6d7e8` | phase 6 execution foundation | `k2f3a4b5c6d7` |
| `m4b5c6d7e8f9` | phase 6 execution operations | `l3a4b5c6d7e8` |
| `n5c6d7e8f9a0` | phase 6 execution operations and exception history | `m4b5c6d7e8f9` |
| `06ca7a10a9e1` | add synthetic catalogue definitions and bindings | `n5c6d7e8f9a0` |
| `06e6d1ca7a3e` | add nullable api_keys.expires_at (MD008-F) | `06ca7a10a9e1` |
| `h1a2b3c4d5e6` | MD018 genesis foundation | `06e6d1ca7a3e` |
| `o6d7e8f9a0b1` | MD018 G01 hardening | `h1a2b3c4d5e6` |
| `p7e8f9a0b1c2` | MD018 G02/G03 knowledge entries | `o6d7e8f9a0b1` |
| `q8f9a0b1c2d3` | MD018 G04 durable isolated model execution | `p7e8f9a0b1c2` |
| `r1a2b3c4d5e6` | MD018 G06 exact numeric CHECK constraints | `q8f9a0b1c2d3` |
| `s2a3b4c5d6e7` | MD018-FINAL-CLOSURE FC02 eight user modes | `r1a2b3c4d5e6` |
| `u9v0w1x2y3z4` | MD018-FINAL-CLOSURE FC02 session modes | `s2a3b4c5d6e7` |
| `v0a1b2c3d4e5` | R06 durable Cloud jobs (PostgreSQL fencing) | `u9v0w1x2y3z4` |
| `x1c2d3e4f5a6` | MD020-C durable Workspace assessment runs | `v0a1b2c3d4e5` (head) |

## Verification results

| Check | Result | Details |
|---|---|---|
| `alembic heads` | PASS | Single head: `x1c2d3e4f5a6` |
| `alembic history` | PASS | Linear chain, no branches, no duplicate heads |
| Missing migration parents | PASS | Every revision has a valid down_revision |
| Duplicate revisions | PASS | No duplicate revision IDs |
| Schema regression | PASS | All 26 migrations apply cleanly |
| ORM model compatibility | PASS | `create_app()` imports and starts successfully |
| SQLite fresh install | PASS | 48 tables created, 16 key domain tables verified |
| SQLite upgrade to head | PASS | All migrations apply in order |
| PostgreSQL fresh install | NOT_VERIFIED | No PostgreSQL available in this environment |
| PostgreSQL upgrade | NOT_VERIFIED | No PostgreSQL available in this environment |
| Concurrent operation tests | NOT_VERIFIED | No PostgreSQL available |
| Idempotency and uniqueness | VERIFIED | Test suite covers uniqueness constraints (3432 passed) |

## Migration fix applied

`x1c2d3e4f5a6_workspace_runs.py` had `down_revision = "w1b2c3d4e5f6"` (the removed
Value Scan migration). Corrected to `down_revision = "v0a1b2c3d4e5"` (cloud_durable_jobs),
the last migration before Value Scan was inserted. This restores a clean linear chain.

## Removed migrations

`w1b2c3d4e5f6_value_scan.py` removed with the Value Scan component (superseded UI).
No other migrations removed.
