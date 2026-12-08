# Canonical domain, quantity and conservation audit

**CP4 · 2026-12-08.** Base `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3`. Review the [declared records](domain_invariants.csv), [route authority assessment](ROUTE_AUTHORITY.md) and [normative precedence](REPOSITORY_AND_SPECIFICATION_BASELINE.md).

## Identity, state and ownership

The record register derives primary key, tenant column, typed fields and declared model constraints from 22 SQLAlchemy table declarations and associates them with observed semantics and relevant tests. DDL and engine parity require CP7 comparison. `Resource` stores identity and version. `ResourceState` has its own ID and an immutable versioned history convention. Route/candidate/advisory output is derived and not a canonical physical object. Evidence and independent claim determinations have no core tables in the pinned model. The current API does not expose canonical ResourceState deletion.

The API creates the initial state and provides the explicit predecessor-to-successor transition. It uses the resource row lock and compare-and-increment, validates the tenant and target location, checks active unexpired holds and writes the new state, transition and audit/outbox in the command. The predecessor remains intact. `PHYSICAL_CHANGE` rejects changed quantity, unit, registry or classification and creates a fresh state/location/condition record. `CORRECTION` creates another explicitly attributed row, subject to existing expected version and provenance checks. No independently verified ownership/custody balance, physical split, merge or transformed successor orchestration was observed. An execution report/correction remains an operational record and does not replace ResourceState or an independently verified fact. Existing cross-tenant tests and the PostgreSQL parallel successor test support the named boundaries only.

```mermaid
flowchart TD
    Resource["Tenant-owned Resource identity"] --> Current["Current ResourceState version"]
    Current --> Transition["Checked attributed transition"]
    Current --> Hold["Commercial reservation"]
    Transition --> Next["Immutable successor and lineage"]
    Hold --> Transaction["Exact commercial allocation set"]
    Transaction --> Operations["Planned and reported operations"]
```

## Quantity and money

The installed registry declares g, kg and t as mass in one version. Exact string/Decimal conversion and unit/dimension checks are required. Test-defined volume demonstrates incompatibility, not production volume support. Future context-dependent conversions need density, state conditions, method and version. Zero is historical and ineligible for positive allocation. PostgreSQL stores `NUMERIC` without a declared application-wide scale. SQLite stores exact decimal text. No shared audited maxima, underflow/overflow policy, exchange-rate normalization or SAR-specific precision acceptance was established. Monetary components and currency exist within typed economics; explicit rounding belongs to a named/versioned commercial policy. It cannot be reused to make authoritative physical values lossy.

| ID | Finding and effect | Classification and disposition |
| --- | --- | --- |
| CI-01 | `Quantity` accepts exact finite input, but terminating unit conversion used `Decimal.scaleb` under ambient precision and silently rounded. Under 28 digits the tested decimal result lost fractional digits. | Demonstrated defect under validation §12 and INV-QTY-001–003. Focused fix and two regression cases isolated from audit, see [#44](https://github.com/RayAKaan/CRR/pull/44). |
| CI-02 | `validate_reservation_capacity` and `active_reserved_quantity` rely on ambient Decimal arithmetic. A pure domain diagnostic with a fully reserved balance and a positive fractional addition rejected at 60 digits but admitted at 28. | Demonstrated exact-allocation defect. [PR #45](https://github.com/RayAKaan/CRR/pull/45) separately fixed active totals, physical/agreement bound checks and transaction coverage and passed CI. Broader PostgreSQL race and deployment verification remain open. See [remediation receipt](CRITICAL_REMEDIATION.md). |
| CI-03 | `opportunity_api._validate_source` validates the requested unit but compares raw magnitudes across source and demand instead of normalizing or requiring one unit. Offer and reservation separately enforce compatible represented units. | Source-observed commercial quantity defect candidate. Need a controlled mixed-unit regression and a decision on conversion representation at this boundary. No unauthorized physical effect shown. |
| CI-04 | Economics rounds according to represented policy when applied. Multiplication, summation and the stored amount range need separate audit before signed costing commitments. | Audit dependency CP5/CP7, without a claimed money defect or measured loss. |

## Holds and transformation balances

Reservation creation uses scoped Agreement and Offer lineage, current ResourceState, unit registry and expiry plus resource locking. Holds exclude released and expired rows and restrict both physical and agreement quantities. Release/expiry cannot mutate an allocation for a currently linked active transaction where the existing guard applies. Transactions require the complete set of active reservation IDs. Resource locks fence successive allocation in the guarded path; audit lock order and cross-transaction races with the actual backend. Warehouse availability, processor slot booking and resource custody are independent facts. CP7 needs PostgreSQL tests for simultaneous resource holds, hold versus successor, transaction versus release/expiry and retries. The existing CI PostgreSQL test covers only successor creation. Local PostgreSQL Docker daemon was unavailable (named pipe `dockerDesktopLinuxEngine` absent).

`Transformation` stores versioned input/output declarations, target/min/max expected yields, capacity, locations, timing and loss/residual metadata. The domain validates ordered decimal yields between zero and one. Routing uses a bounded expected calculation. A named versioned conservation model should reconcile actual attributable inputs, compatible measured outputs, by-products, retained stock, rejected disposition and explicit loss with agreed uncertainty/tolerance. Exact values are required for the authoritative ledger. Pair every tolerance with applicable process/measurement basis and a controlled reviewer. Keep expected values as estimates, observed values as claims, and reviewed outcomes independently verified. No universal restoration or automated balancing by guessed quantities is justified. Multi-input/output, split and merge need a reviewed batch lineage and allocation extension.

## Validation and continuation

Read the ResourceState public command and domain predecessor logic, locks and active hold query, unit registry and exact conversion, transformation format, quantity and conservation normative sections, and existing domain/API and CI evidence. Validated the register's 22 unique model paths and declared persistence names. Pure amount diagnostics reproduced CI-01 and CI-02 without an external action. For CI-01, both new cases failed before the fix (2 failed, 12 deselected), then passed (2 passed, 12 deselected). Ruff lint/format and scoped mypy passed. Local Windows full run reported 195 passed, 34 failed, one skipped. The first API failure (HTTP 404 from the capability endpoint) also reproduced on the unmodified baseline. GitHub Actions on Linux/Python 3.12 remains the comparable gate for the fix and PostgreSQL. The unmodified Windows baseline ran 193 passed, 34 failed and one skipped, with the same 34 failing test identities. The Linux [PR run](https://github.com/RayAKaan/CRR/actions/runs/48067001557) passed Ruff, formatting, scoped mypy and 229 ordinary tests (one skipped, one warning). PostgreSQL migration round trip and alignment and one conformance test passed (one warning). #44 merged at `9c4ebb1187ebbc6be5efc72a95aaa565026f06e4`. The source and regression diff on fetched main contains only the intended two files; no local green-suite claim.

Next CP5: compare exact authored commercial transitions with planned/reported operations, handling expiry, errors and partial outcome. Track CP10 candidates separately and preserve the pending CP3 authority decision.
