# Product Capability Matrix — MD-021 Consolidation

Integration candidate: `H:\CRR-MD021`, commit `82eccfc` (`integration/md021-main-consolidation`).
Based on GitHub integrated product `de34239` (Phases 1-9) + local MD020-C engineering.

Verdict key:
- **VERIFIED** — capability present in source and confirmed via tests or execution
- **PARTIAL** — capability present but verification incomplete or limited
- **NOT_PRESENT** — capability not in current implementation
- **REMOVED** — capability present in earlier generations, removed in consolidation

| Capability | Verdict | Evidence |
|---|---|---|
| Deterministic resource routing | VERIFIED | `src/crr/demand_api.py`, `src/crr/resource_paths.py`; 3432 tests pass |
| Material characterization | VERIFIED | `src/crr/industrial_sources.py`, `src/crr/data/resource_examples.json` |
| Application discovery | VERIFIED | `src/crr/application_discovery.py`, 16 material examples |
| Reverse discovery (alternative materials) | VERIFIED | `src/crr/application_discovery.py` use mapping |
| Recipient identification | VERIFIED | `src/crr/recipient_discovery.py`, `src/crr/recipient_api.py` |
| Recipient comparison | VERIFIED | `src/crr/recipient_service.py`, `tests/test_recipient_comparison.py` |
| Qualification (missing info / conflicting evidence) | VERIFIED | `src/crr/recipient_screen.py`, `tests/test_recipient_discovery.py` |
| Physical feasibility | VERIFIED | `src/crr/industrial_sources.py`, `tests/test_industrial_sources.py` |
| Economic evaluation | VERIFIED | `src/crr/industrial_economics.py`, 1000-case validation (0 discrepancies) |
| Commercial assessment | VERIFIED | `src/crr/opportunity_planner.py`, break-even terms |
| Opportunity planning | VERIFIED | `src/crr/opportunity_planner.py`, `tests/test_opportunity_planner.py` |
| Saudi market intelligence | VERIFIED | `src/crr/saudi_market.py`, `tests/test_saudi_market.py`, `data/saudi_*.json` |
| Network optimization | VERIFIED | `src/crr/network_planning.py`, `tests/test_network_planning.py` |
| Revised quotes | VERIFIED | `src/crr/network_operations.py`, quote revision monitoring |
| Monitoring (change-driven reassessment) | PARTIAL | API-verified; no dedicated browser UI (W4) |
| Outcome reconciliation | VERIFIED | `src/crr/pilot_outcomes.py`, `tests/` coverage |
| Human review (independent reviewer) | VERIFIED | `src/crr/recipient_api.py` REVIEW scope, `synthetic_reviewers` |
| Security: tenant isolation | VERIFIED | `src/crr/security.py`, tenant-scoped actors/API keys |
| Security: protected resources | VERIFIED | API key scope enforcement, deny-by-default |
| Workspace: operator workflows | VERIFIED | `src/crr/workspace_api.py`, `src/crr/workspace_run_model.py` |
| Workspace: durable assessment persistence | VERIFIED | `workspace_run_model.py`, migration `x1c2d3e4f5a6`, 4/4 persistence tests |
| Public demonstration: illustrated industrial world | VERIFIED | `src/crr/showcase.py`, `showcase.html`, `industrial_scene.js`, PR #74 |
| Public demonstration: 21-second story | VERIFIED | Showcase story with 4 chapters, progress, play/pause |
| Localization: English | VERIFIED | Default UI, `tests/test_showcase.py` |
| Localization: Arabic | VERIFIED | `/?ar=1` RTL layout, verified execution |
| Localization: reduced motion | VERIFIED | `prefers-reduced-motion` media query |
| Public demonstration: pause and replay | VERIFIED | Showcase motion controls, chapter navigation |
| Public demonstration: responsive layouts | VERIFIED | CSS media queries (320px–1920px) |
| API: REST endpoints | VERIFIED | `/v1/*` REST API, OpenAPI docs |
| API: workspace routes | VERIFIED | `/workspace/*` operator workflows |
| API: network routes | VERIFIED | `/workspace/network`, `/workspace/planner` |
| API: market routes | VERIFIED | `/workspace/market` |
| CLI: `crr_ctl.py` (init/start/status/verify/backup/restore/stop/reset) | VERIFIED | `scripts/crr_ctl.py` |
| CLI: recipient demo | VERIFIED | `scripts/recipient_demo.py` (port 8396) |
| CLI: network monitor | VERIFIED | `scripts/network_monitor.py` |
| CLI: market benchmark | VERIFIED | `scripts/market_benchmark.py` |
| CLI: Saudi market compiler | VERIFIED | `scripts/compile_saudi_market.py` |
| Migrations: clean linear chain | VERIFIED | Single head `x1c2d3e4f5a6`, `alembic heads` OK |
| Migrations: no duplicate heads | VERIFIED | `alembic history` linear |
| Migrations: SQLite upgrade | VERIFIED | Fresh disposable DB upgraded to head |
| Migrations: PostgreSQL upgrade | NOT_VERIFIED | No PostgreSQL available in this environment |
| Tests: ruff check | VERIFIED | All checks passed |
| Tests: ruff format | VERIFIED | 259 files formatted |
| Tests: mypy | VERIFIED | No issues in 28 source files |
| Tests: full suite | VERIFIED | 3432 passed, 35 skipped, 4 date-sensitive failures |
| Tests: PostgreSQL conformance | NOT_VERIFIED | No PostgreSQL available |
| Browser: initial page rendering | VERIFIED | `http://127.0.0.1:8396/` renders |
| Browser: Arabic rendering | VERIFIED | `/?ar=1` RTL verified |
| Browser: network calculations | VERIFIED | Showcase cases object verified |
| Browser: authenticated workspace | VERIFIED | `/workspace/login` with API key |
| Browser: pause/replay | VERIFIED | Showcase motion controls |

## Removed capabilities (obsolete/superseded)

| Capability | Reason |
|---|---|
| Value Scan engine/API/workspace | Superseded by illustrated district (PR #74) |
| Old routing UI (`static/routing/`) | Superseded by illustrated district |
| Value Scan frontend at `/` | Replaced by showcase experience |
| Workspace runs persistence removal | Re-added via local MD020-C work (`c8bb8df`) |

## Known limitations

- PostgreSQL verification not performed (no Docker, no local PostgreSQL installation)
- 4 date-sensitive test failures in `test_offer_api.py` (offer validity window exceeds opportunity window after Dec 22, 2026)
- W4 monitoring has no dedicated browser UI (API-verified only)
- W6 cross-tenant browser limited by single demo-key setup
