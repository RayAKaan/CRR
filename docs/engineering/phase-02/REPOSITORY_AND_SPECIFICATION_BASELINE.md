# Programme Phase 2 repository and specification baseline

**CP1 · 2026-12-08.** Audit base `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3`, verified on `origin/main` after [#42](https://github.com/RayAKaan/CRR/pull/42) merged. Programme Phase 2 is a technical audit of the current system. Repository implementation phase labels remain historical.

## Executable inventory

The [component register](repository_component_inventory.csv) accounts for 116 tracked files across application, test, migration and developer tooling. This includes 61 files under `src`, 35 test modules, 14 revisions and their migration tooling. The [API register](api_inventory.csv) names 64 source-declared HTTP method/path pairs with handlers and literal scopes where visible. These are static inventories with observed paths and direct test-import associations. Use the [prior reviewed inventory](../../programme/BASELINE_AUDIT.md) for tested capability claims. Test-import absence does not show a behavior is untested, because API suites may import only the app factory. Package entry points, the app router and its nested includes, models, migration modules, and CI/manifests were inspected as sources. SQL constraint behavior, actual request enforcement and all test-to-requirement links are separate checkpoints.

```mermaid
flowchart TD
    Client["HTTP client"] --> App["FastAPI app and scoped routers"]
    App --> Identity["API key, active actor and tenant scope"]
    App --> Logic["Domain rules, routing and advisory"]
    App --> Store["SQLAlchemy transaction"]
    Store --> DB["Canonical records, idempotency and outbox"]
    CLI["Bootstrap and Alembic"] --> DB
```

- `src/crr/api.py` owns request setup, principal and foundation endpoints. `create_app` attaches the demand, agreement, reservation, transaction and execution routers. `src/crr/demand_api.py` attaches the capability router. `src/crr/__init__.py` attaches transformation, routing, economics, opportunity and offer to that capability router. Use the composed app when evaluating HTTP behavior.
- `src/crr/database.py`, scoped model modules and 14 revisions define configured persistence. Exact decimals use different backend representations. Mutations write selected events to `outbox_events`. Agreement creation reads offer history in the database. The existing inventory offers no evidence of a deployed outbox worker or hardware/dispatch adapter.
- `src/crr/domain` supplies typed value checks, physical/economic reasoning and commercial/execution transitions. API routers orchestrate current endpoint behavior. The routing and advisory module can return derived results. No external provider runtime or independent verification, production frontend or deployment manifest is present in the boundary inventoried. Reviewed plans remain useful design evidence.

## Specification order and reconciliation

Apply [0.1.2](../../CRR_NORMATIVE_AMENDMENT_0.1.2.md) to its explicit clarification of zero quantities, state history and allocation eligibility. Apply [0.1.1 §2](../../CRR_NORMATIVE_AMENDMENT_0.1.1.md#2-normative-precedence) and its explicit clarifications. Otherwise use [Protocol](../../CRR_PROTOCOL_SPEC.md), [Domain](../../CRR_DOMAIN_MODEL.md), [validation](../../CRR_VALIDATION_AND_INVARIANTS.md), [decision and routing](../../CRR_DECISION_AND_ROUTING_SPEC.md), [API](../../CRR_API_CONTRACT.md), [system design](../../SYSTEM_DESIGN.md), then [data-flow architecture](../../CRR_DATA_FLOW_ARCHITECTURE.md), in that order. Use the specification index and conformance matrix as orientation. Product requirements, founder programme direction and executable behavior provide an independent review layer. [Governance](../../programme/GOVERNANCE.md) defines decision owners.

The [reconciliation register](specification_reconciliation.csv) distinguishes amendments that already resolve predecessor wording, known implementation/design gaps and Phase 2 decision dependencies. Requirements for current availability and hard-constraint authority are normative. A prescriptive cross-command proof contract, cross-tenant disclosure grants and new operational authority require governed decisions. No code or contract was changed by this audit.

## Evidence and validation

- `git diff --name-status ed444bd HEAD -- src tests migrations .github pyproject.toml alembic.ini mypy.ini 'docs/CRR_*.md' docs/SYSTEM_DESIGN.md` returned exactly `tests/test_reservation_api.py` and `tests/test_reservation_domain.py`. Source, persistence, migration, CI, dependency and normative findings carry forward from the pinned Directive 001 review with their original scope.
- [Closure CI](https://github.com/RayAKaan/CRR/actions/runs/48064057440) passed both jobs. Existing suite and PostgreSQL receipts remain baseline evidence. CP1 made no changes to those inputs and ran no new runtime suite locally. Commands/results from CP0 are in the [closure](../../product/phase-01/PHASE_01_CLOSURE.md).
- Parsed every tracked Python file in the inventory with the Python AST. Extracted method/path declarations and verified stable unique keys. Paths and handler references are pinned to the audit base. No selected import string by itself warrants a tested classification.

**Next CP2.** Join all Phase 1 functional requirements, workflow/field/acceptance records to the observed app endpoints, domain/services, persistence and applicable actual tests. Use named test scenarios and set differences, carry scope/authority gaps forward, and record unverified, blocked or deferred implementations separately.
