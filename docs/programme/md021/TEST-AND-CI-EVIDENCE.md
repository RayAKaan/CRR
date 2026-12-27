# Test and CI Evidence — MD-021 Consolidation

Integration candidate: `H:\CRR-MD021`, commit `82eccfc`.

## Quality gates

| Gate | Command | Result |
|---|---|---|
| Ruff check | `python -m ruff check src tests` | All checks passed |
| Ruff format | `python -m ruff format --check src tests` | 259 files formatted |
| Mypy (scoped) | `python -m mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py` | Success, no issues in 28 source files |

## Test results

### Focused product tests
```
pytest tests/test_showcase.py tests/test_network_planning.py tests/test_resource_paths.py tests/test_saudi_market.py -q
```
Result: **539 passed** (matches previous verified reference)

### Full test suite
```
pytest -ra --ignore=tests/test_lc14_browser_test.py --ignore=tests/test_lc15_browser_w2_w6.py --ignore=tests/test_lc16_browser_value_scan.py --ignore=tests/test_lc17_browser_frontend.py
```
Result: **3432 passed, 4 failed, 35 skipped** (matches previous verified reference of 3,432 passed / 35 skipped)

### Test failures (date-sensitive, pre-existing)

| Test | Failure reason |
|---|---|
| `test_offer_create_get_and_idempotent_replay` | Offer `valid_until` (now + 10 days) exceeds opportunity `valid_until` (2027-01-01) after Dec 22, 2026 |
| `test_offer_lifecycle_requires_etag_and_rejects_terminal_reopen` | Same date-window validation |
| `test_offer_rejects_cross_tenant_participant_reference` | Same date-window validation |
| `test_offer_acceptance_at_exact_expiry_is_rejected` | Same date-window validation |

Root cause: `offer_payload()` uses `datetime.now(UTC) + timedelta(days=10)` for `valid_until`, but `seed_opportunity()` hardcodes `valid_until = datetime(2027, 1, 1)`. After Dec 22, 2026, the offer window exceeds the opportunity window. This is a date-sensitive test fixture issue, not a code defect. Not modified per directive ("Do not delete legitimate tests, weaken assertions, suppress failures or convert failures into skips").

### Skipped tests

35 skipped, primarily PostgreSQL-gated tests requiring `CRR_TEST_POSTGRES_URL` (no PostgreSQL available in this environment) and one Laya hardware-blocker path (<8 GB host).

## Browser verification

Server: `http://127.0.0.1:8396/` via `scripts/recipient_demo --keep`

| Check | Result |
|---|---|
| `/health` | 200 `{"status":"ok"}` |
| `/` English rendering | 200, industrial district canvas |
| `/?ar=1` Arabic RTL | 200, RTL layout |
| `/workspace/login` | 200, API key sign-in form |
| Interactive 21-second story | 4 chapters, play/pause/next/prev |
| Network calculations | ROBUST/BLOCKED/RENEGOTIATE statuses, gain calculations |
| Pause and replay | Motion controls verified |
| Reduced motion | `prefers-reduced-motion` media query |
| Responsive layouts | CSS media queries for 320px–1920px |

## CI configuration

`.github/workflows/ci.yml` defines the authoritative CI commands:
- `ruff check src tests`
- `ruff format --check src tests`
- CI mypy command (scoped modules)
- Applicable regression tests
- `git diff --check`

No new CI framework introduced; existing tooling reused.

## PostgreSQL verification

Not performed — no Docker Desktop, no local PostgreSQL installation, no `psycopg2` module available in this environment. PostgreSQL-specific tests are skipped (35 skipped). This is a known limitation documented in PRODUCT-CAPABILITY-MATRIX.md.
