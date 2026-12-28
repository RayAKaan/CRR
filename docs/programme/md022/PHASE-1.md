# MD-022 · Core reliability and integration

Nazmak owns CRR (Computational Resource Routing). This engineering review starts at
`a605d3a`. The two independent changes cover operator entry (#78) and workflow
contracts. Review both before handing off to customer identity work.

## What the application exposes

[The route inventory](ROUTES.md) covers 242 CRR method and path combinations
mounted by the synthetic demo. The integration test builds the real application,
rejects duplicate registrations and compares the complete handler map.
The inventory includes development surfaces. It is neither a public API allowlist
nor evidence that every possible input has been tested.

| Check | Workflow and owner | Contract and evidence |
| --- | --- | --- |
| P1.01 | Product and QA · public story | The demo at `/` uses computed examples. Keep industrial claims synthetic. `test_showcase.py` separates joint gain, downside, fees and trial results. |
| P1.02 | API and UI · entry points | `test_md022_routes.py` checks the registered mapping. The default application and the explicit demo have different mounts. |
| P1.03 | Workspace · operator entry | #78 removes retired Value Scan navigation and signed-in controls from login. Invalid credentials do not echo the key. Offer, need and network choices use fixed destinations. See `test_workspace_entry.py` on that branch. |
| P1.04 | Domain · material to use | `/workspace/paths` explores resource alternatives. `/workspace/market` covers input needs. Preserve missing information and conflicting evidence. Check `test_resource_paths.py` and `test_saudi_market.py`. |
| P1.05 | Discovery · demand to recipient | `/workspace/sources` previews and reviews inputs. `/workspace/recipients` calls discovery and comparison services. Check stale or withdrawn evidence and scoped access in `test_industrial_sources.py`, `test_recipient_discovery.py` and `test_recipient_comparison.py`. |
| P1.06 | Economics · allocation | `/workspace/planner` previews opportunities. `/workspace/network` compares feasible allocations. For the fixed synthetic example, B + C gives SAR 4,508 versus SAR 4,162 largest first. The difference is SAR 346. See `test_network_planning.py` for capacity, ties, expiry and no double counting. |
| P1.07 | Persistence · reproducibility | Fresh SQLite upgrade reached single head `x1c2d3e4f5a6`. `test_migrations.py` checks history protections. Replaying a watch or an identical pilot entry must not duplicate records. Conflicting pilot entries fail. Require PostgreSQL migration and foundation CI before merging. |
| P1.08 | Security · organization and actor | The HTML form regression uses separate operator, same-organization outsider and other-organization credentials against one database. Both nonowners receive 404 on read, quote preview and stop. Test permissions on the server with every request. |
| P1.09 | Operations · monitoring and outcomes | W4 has an HTML watch view at `/workspace/network?ref=…`. The sweep records changes and suppresses repeats. Expiry can reduce value. Quote refresh previews a revision without replacing the baseline. `/workspace/pilot` separates the forecast, recorded result and reviewer acceptance. Background sweeps are scoped to the configured development tenant. |
| P1.10 | API and UI · invalid state | Load accepts a raw plan or an exported plan/report pair and recomputes against current data. Unknown actions, missing fields and invalid quote tables return 422. Wrong origin returns 403. Watch history labels are localized. |
| P1.11 | Performance · bounded computation | The scaling probe below measures local work. Keep the generation bound and report truncation alongside latency. |
| P1.12 | Architecture · next integration | Keep FastAPI as the application boundary. Bind a verified Nazmak identity to a CRR actor and organization before calling existing services. Keep integration keys separate. Never treat an imported report, UI role or AI suggestion as authority. |

## Verification

Run at repository root with the locked development environment. Use a disposable
database and set `CRR_DATABASE_URL` to its fresh SQLite URL before migration.

```sh
uv run --locked --extra dev alembic upgrade head
uv run --locked --extra dev alembic current
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_md022_routes.py tests/test_showcase.py tests/test_industrial_sources.py tests/test_migrations.py tests/test_recipient_discovery.py tests/test_recipient_comparison.py tests/test_network_planning.py tests/test_resource_paths.py tests/test_saudi_market.py
node --check src/crr/showcase.js
uv run --locked --extra dev python scripts/p20_performance.py
```

The workflow branch passed 632 focused tests. Local Windows TestClient runs used an
external named-pipe wakeup shim for the sandbox. CI runs standard pytest. A separate
Node check exercised 12 control combinations per language with simulated DOM elements.
These checks do not measure rendered accessibility or layout in a real browser.

The performance script writes `p20_performance_local.json` in the working directory.
It avoids overwriting the tracked historical report and returns a failure status
on measured errors. In-memory SQLite, 20 samples per operation at each of 10, 100,
1,000, 10,000 and 100,000 records, zero measured errors. At the largest scale:

| Operation | Median ms | p95 ms |
| --- | ---: | ---: |
| First page of resource states | 0.98 | 1.06 |
| Demand count | 5.57 | 5.72 |
| One source and up to 25 demands | 7.96 | 9.14 |

The last row returned 25 candidates without truncation. This measures bounded
generation, not optimization across 100,000 simultaneous demands. Do not use it
as a hosted service latency promise.

## Release boundary

No schema changes. Each PR can be reverted independently. Preserve watch snapshots
and their original quote dates. No automatic renewal of expired evidence.
Continue to use synthetic records. Existing operator key cookies are temporary
developer access. Customer authentication, hosting, real industrial validation,
founder acceptance and operational authorization remain separate decisions.
