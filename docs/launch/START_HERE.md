# START HERE

The first document to read. It explains what CRR does today, how to run it and
what can honestly be said about it.

## 1. What CRR currently does

CRR (Computational Resource Routing) is decision-support software for industrial
by-products. Given a surplus resource (material, grade, quantity, unit, quality),
a set of demands and processing capabilities, it:

- discovers feasible and infeasible route candidates;
- applies hard physical/technical constraints and reports blockers;
- computes exact-decimal economics per route (freight, processing, handling, yield);
- ranks alternatives and **recommends keeping the current arrangement when no
  alternative is better**;
- saves every assessment as an immutable run with JSON/CSV export;
- can run an AI advisory layer (Laya specialist, a generative model, embeddings)
  that is **advisory only** and never authorizes anything.

## 2. What CRR cannot currently do

- It does not trade, transport or take ownership of material.
- It has no real-world industrial qualification per material family (one generic
  engine; the HDPE Value Scan is the one specialist workflow).
- Advisory AI tasks are not production-qualified.
- Monitoring is triggered by resource changes only (no browser UI for it).
- Held commercial/transformed operations (B1-B6) are deliberately disabled.
- It is not legally cleared for commercial operation; a regulatory register
  exists for professional review.

## 3. How to start it

From `H:\CRR` (Windows):

```
python scripts/crr_ctl.py init     # seed the synthetic demo environment (once)
python scripts/crr_ctl.py start    # app + durable worker, loopback only
```

Then open `http://127.0.0.1:8390/workspace/login` and sign in with the synthetic
demo key printed by `init` (`crr_demo_synthetic_only`).

## 4. How to stop it

```
python scripts/crr_ctl.py stop
```

## 5. How to reset the demonstration

```
python scripts/crr_ctl.py stop
# delete the demo SQLite file shown by status, then:
python scripts/crr_ctl.py init
python scripts/crr_ctl.py start
```

## 6. How to select each demonstration

- **Date-processing by-products** (illustrative): load the relevant synthetic
  dataset, run an assessment on the date-seed state.
- **HDPE offcuts** (strongest, qualified workflow): load `A_hdpe_pellet`, run an
  assessment, compare direct vs transformation.
- **Aluminium** (illustrative): load `B_aluminum_contrast`.

Press "Load into my demo tenant" on `/workspace/datasets`, then run from `/workspace/run`.

## 7. How to explain the recommendation

On a run page, read: candidate status (FEASIBLE/INFEASIBLE), the economics card
(status, total, per-output-unit, components), blockers, mandatory unknowns, and
the ranking. If a route is INFEASIBLE, say *why* from the blockers - CRR never
ranks an infeasible route.

## 8. How to open saved results

Every run redirects to `/workspace/runs/<id>`. It is saved in the database and
survives restart. The dashboard and the run list link back to them.

## 9. How to export a report

On a saved run: **Export JSON** and **Export CSV** links. These are the immutable
report of that assessment.

## 10. How to present it in three minutes

See `docs/launch/MD020C_ACCELERATOR_PACKAGE.md` section 2 (time-boxed script).
Short version: problem (20s) -> current route (20s) -> CRR alternatives (25s) ->
economics (35s) -> change a constraint and reroute (30s) -> report (25s) ->
opportunity (25s).

## 11. What to do if the application fails

- Check `python scripts/crr_ctl.py status` (app, database, migration, worker).
- Logs are under `.deploy\app.log` / `.deploy\worker.log`.
- Common causes: port 8390 in use, database not migrated, Docker PostgreSQL not
  running. The error pages are deliberately generic; the logs hold detail.
- Fallback: use the offline evidence in `docs/launch/` (screenshots, reports).

## 12. Where the presentation is located

`docs/launch/MD020C_ACCELERATOR_PACKAGE.md` (script, pitch, Q&A, claims register).

## 13. Where the backup is located

`H:\CRR-recovery\md020c-final\crr-md020c-final.bundle`
(SHA-256 `56FD3945D3C04EACC7D333567C72D911F3F58D2EE78D361DEDD8B44C7AFC1CE1`).
Restore with `git clone <bundle> <dir>` then check out the branch.

## 14. Claims you can safely make

- "The economics are exact and independently cross-checked" (1,000 synthetic
  cases, 0 discrepancies).
- "Saved assessments survive a restart with identical reports."
- "The durable worker layer was process-tested" (7/7 experiments).
- "The 38-stage acceptance demonstration passes on the reference host" (38/38).
- "Tenant isolation and API-key scope escalation were corrected and tested."

## 15. Claims you must avoid

- Real customers, demand, prices or savings.
- Any specific market size as fact.
- Regulatory or legal clearance.
- Food-safety or material-specific industrial approval (beyond the HDPE workflow).
- Production readiness or commercial authorization.
- "AI decides" - AI is advisory and never authorizes.
- "100% of tests pass in every configuration" - PostgreSQL regression must be
  current; the last run was 743 passed / 2 skipped.

## 16. Decisions that remain outstanding

- B1-B6 (founder-held transformed commercial contracts).
- Publication authorization for commits after `78cc85d`.
- Whether to admit any advisory model task after qualification.
- Whether to proceed with customer discovery and a pilot (needs founder sign-off).
