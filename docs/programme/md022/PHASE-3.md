# MD-022 Phase 3 · Customer workspace and design system

Baseline `db9962d` includes the merged Nazmak account work. This change
reuses the authenticated FastAPI application. No new API, database revision,
dependency, public deployment or change in commercial authority is involved.

## What to review

- Open `/workspace` with a synthetic operator. Choose a resource, a requirement
  or network planning. A basic assessment workspace offers data entry, samples
  and assessments. Disabled features have no corresponding dashboard action.
- Collapse the sidebar or open More tools. Existing data entry, coordination,
  qualification and knowledge workflows remain available. Account mode uses
  the Phase 2 settings page and POST sign-out.
- Switch language and appearance on Overview. These preferences use cookies
  scoped to the workspace. Check light, dark and system modes. The dashboard and
  navigation support Arabic RTL. Older English-only forms retain their original
  language and reading direction. Changing language on a pilot record now keeps
  that record open instead of moving to the network planner.
- With no saved work, open the synthetic example. With saved work, reopen up
  to three recent assessments and three active watches. A watch shows its
  original plan estimate in SAR. It does not report a realized saving.
  A designated reviewer can go directly to pilot review.
- Expand organization records to browse 25 entries per category per page.
  Saved work queries filter by both actor and organization. Inventory remains
  organization-scoped. Original services authorize all destinations independently.

## Implementation

`src/crr/workspace_ui.py` provides a shared shell, role-sensitive navigation,
dashboard and presentation context. The context holds display flags and route
information only. `workspace.css` and `horizon.svg` ship inside the Python
package and render inline. There are no new scripts or external asset requests.
The public story and account pages keep their own layouts. Reverting the PR
requires no data migration.

## Verification

Run the following commands in the locked environment. In PowerShell expand
the workspace test files with Get-ChildItem.

```sh
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_workspace*.py tests/test_nazmak.py tests/test_md014_security_fixes.py tests/test_industrial_sources.py tests/test_recipient_comparison.py tests/test_recipient_discovery.py tests/test_showcase.py tests/test_md022_routes.py
git diff --check
```

The five workspace regression tests cover links, display preferences,
escaping, actor separation, disabled features, watch estimates, pilot links
and pagination across 26 test records. The first navigation test incorrectly
expected all tools to be script-free. The existing quotes page uses a local
CSV reader. The test now checks script-free rendering on the new dashboard
and the shared navigation on each linked page.

Local runs used Python 3.12.16, SQLite 3.53.1, pytest 9.2.0 and the external
Windows asyncio wakeup shim for TestClient. CI runs standard pytest and
PostgreSQL. The isolated offline uv build cache lacked setuptools. A clean
temporary build using cached setuptools 80.10.2 verified byte-for-byte
inclusion of both assets and the renderer in the wheel.

Headless Edge rendered server responses for the English and Arabic dashboard,
network planning and resource discovery. The previews included 325 and 390
pixel mobile frames and desktop layouts. This is layout inspection and
server-side workflow verification. Live Supabase, assistive technology
certification and field validation remain outside that evidence.
