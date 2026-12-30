# MD-023 Phase 3 · Guided intake

Baseline `31e63bb` on main after PR #86. This feature is restricted to the
[invited synthetic preview](PHASE-2.md). Public pages and API contracts
stay unchanged.

## Try the workflow

Use the [dedicated preview launcher](PHASE-5.md) with a fresh, disposable
fixture. Set `CRR_INVITED_PREVIEW=1` on the configured Nazmak host.
Never point Alembic at that fixture. Use a separate empty migration
database to verify head `z3e4f5a6b7c8`.
An invited operator with an active organization grant can start at Home.
The reviewer role retains read-only discovery.

- At `/workspace/paths`, enter “I have 8000 kg of crushed concrete”.
  Save, check the quantity and choose the matching example. Change fine
  particles from 8 to 14. Both example uses now fail their limits. Clear
  the reading to see missing evidence. The original report stays unchanged.
- At `/workspace/market`, try the buyer example. CRR screens by function,
  quantity and declared requirements. A preliminary match does not establish
  available supply or a price.
- Use Add more for CSV. Paste the header `name,amount,unit,batch` and up to
  25 distinct batches with positive amounts in kg or t. All rows must pass
  before saving. A rejected paste stays in the form.
- For recorded demand, choose the material, grade and form by name. Check
  site criteria and exclusions. If the same batch and exact lot fields have
  eligible prior terms, load them for editing. Check the terms and evidence
  before submitting for independent review. Loading never submits.

## Data and advisory boundaries

The JEV intake task uses local rules in `src/crr/intake.py`. No model has
been qualified here for these extraction tasks, so there is no LAYA call.
The rules retain the source text, identify exact name spans, label report
lines and normalize decimal digits. English “tons” stays ambiguous.
Quantities are exact to a kilogram. Manual edits take precedence.
Profiles are explicit scenario assumptions. Corrections stay on the draft.
Pasted readings cannot certify a report or authorize an operation.

Drafts are private to an organization and actor. Identical retries of a
browser submission resolve to the original draft even after an edit. A
fresh form can create a new batch. Both the request revision check and
the database update reject obsolete edits. After a session expires, sign-in
can return to a saved draft through a constrained reference with a fresh
authorization check. Unsaved keystrokes are lost. Notes, prices and reports
stay out of return URLs. Drafts persist in the disposable database.
Downgrading this migration drops the drafts table.

Profile choices use the existing bounded catalogue. Named demand lookup
examines the first 100 active records and keeps only supported, explicitly
shared descriptions. Quote reuse checks the last ten comparisons by the
same actor for an unchanged eligible request and matching lot, current
evidence and unexpired terms. The original comparison and advanced search
remain available.

## Verification

Python 3.12.16, SQLite 3.53.1, uv 0.13.7, Ruff 0.17.6, mypy 2.4.1 and
pytest 9.2.0. Windows runs used the existing environment offline and an
external asyncio wake-up pipe shim for TestClient.

```sh
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_guided_intake.py
git diff --check
```

SQLite passed upgrade, single-revision downgrade and re-upgrade. The final
local regression selection passed 2,828 tests including submission retries.
It covered workspace, account, recipient, source, planner, network, resource
path, showcase and route inventory tests. Starlette emitted its existing
TestClient deprecation warning. Ruff, formatting and scoped mypy passed.

Edge checked 40 layouts across English and Arabic at 320, 390, 768 and
1280 CSS pixels. A keyboard harness routed requests through TestClient
with a synthetic identity double. After browser startup timeouts, fresh
targets passed sign-in, sentence entry, example selection, reopening and
sign-out at 360 px Arabic with reduced motion and 1280 px English.

Review CI for the full suite and PostgreSQL. Remaining decisions include
retention outside a disposable preview, human comprehension testing and
qualification of optional model tasks by language. The next phase covers
the broader comparison experience. No deployment or acceptance is implied.
