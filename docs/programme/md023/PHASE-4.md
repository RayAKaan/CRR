# MD-023 Phase 4 · Decisions, allocation and trial reconciliation

Baseline `1053483` after PR #87. This builds on the [invited synthetic preview](PHASE-3.md).
Use the Phase 3 schema and configuration. There are no new dependencies, tables,
API routes, permissions or external services.

## Reproduce a decision

1. Sign in as an invited operator. On Home, open Network. Inspect the selected
   combinations, retained batches, plant intake and buyer output. Expand a
   rejected option to see its limits and source readings.
2. Save the sample plan. Open the capacity editor and change P1 from 24 to 10 t.
   Compare. The 12 t concrete batch cannot fit there. The proposal changes
   from B + C to C. At the 26 December 2026 fixture date the conservative gain
   falls from 4,508 to 2,254 SAR. The original is still available.
3. Save a separate version. Expand saved inputs and history to open the prior
   active version, inspect the frozen allocation or download the saved report.
   Reimporting a document discards its report and computes again with current
   profiles and dates. Inspect a previous export as a historical record.
4. In the single concrete case, follow the capacity link. A 12 t input yields
   10.8 t at the base yield and 10.2 t under the downside assumptions. The
   optimizer checks shared demand against the base output. The headline uses
   the downside output and gains. Changing dispatch from 0 to 1,000 SAR
   changes the combined downside gain from 2,254 to 1,254 SAR.
5. On a saved plan, choose **Reconcile a trial**. For the single no-fee
   forecast, try supplier net 2,400 to 3,300 and buyer cost 6,936 to 6,000.
   The changes are +900 and +936, giving 1,836 gross and a variance of −418
   from the forecast. Review cost 100 and simulated fee 50 leave 1,686 SAR.
   Use a distinct synthetic evidence reference and explicitly share the summary.
   A separate configured reviewer checks the arithmetic and records a reason.
   The ledger counts an accepted record once. A rejected or pending record
   contributes nothing. Internal acceptance never establishes customer savings.

## Boundaries and recovery

- The server runs the existing solver for every proposed plan. The projection
  in `plan_review.py` groups its results, computes remaining capacity, and
  identifies conflicts with the selected combination. A binding limit is
  an explanation of feasibility alongside that selection. It does not prove
  that removing the limit alone would change the optimum.
- Whole batches, exact decimals, quotes, qualification rules and tenant
  boundaries remain in force. Corrections to a draft stay separate from
  original route profiles. A forecast cannot authorize dispatch.
- New invited watches append the solver result to the existing private
  watch payload. A new revision can point to its owner’s earlier active
  watch. Identical plans resolve to their existing watch. Stopping a watch
  closes its prior-version link. Older watches retain their original total
  and selection, with no invented historical evidence.
- The owner can inspect and export saved plan evidence. Independent reviewers
  receive only the explicitly shared trial figures and evidence reference,
  never access to the owner's watch through that submission. Existing
  preview limits, active membership checks and separate review authority apply.
- Home checks the three most recent active watches for changes. The network
  screen lists up to 50. Monitoring, complete quote replacement, existing
  exports and the advanced planner remain accessible. No background service
  is activated by this change. Turn off `CRR_INVITED_PREVIEW` to return to the
  existing screens. No data migration is required.

## Verification

Python 3.12.16, SQLite 3.53.1, uv 0.13.7, Ruff 0.17.6, mypy 2.4.1 and
pytest 9.2.0. Local checks used the existing offline Windows environment
and external TestClient wake-up pipe shim.

```sh
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_decision_workspace.py tests/test_nazmak.py
git diff --check
```

An initial account regression caught the missing reviewer shortcut on Home.
The action was restored in the returning-user view. The local regression
selection passed 2,834 tests across accounts, workspace, network, catalogue,
intake, routing, recipient review, showcase and inventory. Six focused tests
passed again after clarifying base and downside output. Starlette reported
the existing TestClient deprecation warning. CI covers Linux and PostgreSQL.

Edge checked seven screens at 320, 390, 768 and 1280 CSS pixels in English
and Arabic. A keyboard harness with a synthetic identity double exercised
sign-in, capacity change, comparison, save, opening reconciliation and
sign-out at 1280 px English and 360 px Arabic with reduced motion.
After one Edge timeout, the harness was also corrected to post forms with
no explicit action to their current URL. Both journeys passed.

See [Phase 5](PHASE-5.md) for release evaluation and the pending user study.
No live providers, confidential data, production deployment or operating
authority are included.
