# MD020-C Accelerator Package (KAUST TAQADAM · The Garage/Bayka)

Prepared 2026-12-16. No application has been submitted and no outreach performed.
Every claim is labelled **VERIFIED** (executed in this repository) or
**ILLUSTRATIVE** (synthetic demonstration).

## 1. Thirty-second elevator pitch

Factories throw away or sell cheaply what other factories need. CRR is resource-routing
software that takes an industrial surplus, models its physical state, finds the
processes that can use it, compares the economics of every route - preparation,
transformation, freight, capacity - and recommends the best alternative, or tells you
to keep your current arrangement. It is decision-support, not a marketplace: it
explains the decision, shows its assumptions, and never trades on your behalf.

## 2. Three-minute demonstration script

| Time | Action | What to show |
|---|---|---|
| 0-20 s | State the problem | A processor has HDPE offcuts; a pellet buyer needs pellets; a sorter wants flakes. Current contract pays little. |
| 20-40 s | Current route | Existing arrangement: publish price, open a run, show current net. |
| 40-65 s | CRR reveals alternatives | Run resource-first assessment: candidates (direct + transformation) with blockers and economics. |
| 65-100 s | Economic comparison | Compare direct sale vs transformation-to-pellet: yield, processing, freight, net per output unit. |
| 100-130 s | Constraint change | Raise freight to an unrealistic level; rerun; the recommendation flips to "keep current". |
| 130-155 s | Transparency | Open the saved run; export JSON/CSV; point at the assumptions and provenance. |
| 155-180 s | Opportunity | One engine, many industries; the pilot asks what the engine says for YOUR material. |

Executed from a clean startup three times: see `scripts/lc14_browser_test.py`
(22/22 assertions, VERIFIED) and `scripts/md020c_personas.py` (100/100, VERIFIED).

## 3. One-page product brief

CRR (Computational Resource Routing) is industry-independent decision-support for
finding economically worthwhile uses of industrial by-products. Inputs: resource state
(material, grade, quantity, unit, quality), demand requirements, processing capabilities
and transformations. Outputs: feasible and infeasible route candidates, per-route
economics with disclosed assumptions, mandatory-unknown blockers (never guessed),
ranked alternatives, and an immutable saved report. It retains the existing arrangement
when no alternative is better. All arithmetic is exact decimal.

## 4. Technical architecture (summary)

- Python/FastAPI/SQLAlchemy/PostgreSQL modular monolith; exact Decimal/Fraction arithmetic.
- Core routing: candidate discovery -> hard constraints -> feasibility -> capacity/logistics
  -> economics -> optimization (exact 0/1 portfolio oracle) with optimality boundaries.
- Genesis: hypothesis generation, deterministic evaluation, VOI/EVSI sequential investigation.
- Jev intelligence: replaceable advisory providers (Laya specialist, generative, embeddings);
  AI is advisory only and can never authorize actions.
- Cloud: PostgreSQL-backed durable jobs with fencing, leases and recovery.
- Qualification Capital: scoped evidence-backed knowledge.

## 5. Accelerator eligibility comparison (researched 2026-12-16)

| Programme | Status now | Key requirements | Source |
|---|---|---|---|
| KAUST TAQADAM | Closed; annual call ~April-June; register interest | 2+ founders, functional MVP, 1 co-founder full-time, attend a week at KAUST; $40K non-dilutive after bootcamp, up to $140K | taqadam.kaust.edu.sa (checked Dec 2026) |
| The Garage (now Bayka) | Cohort-based; Intake was 11th accelerator cohort in mid-2026; registration buttons off Dec 2026 | Riyadh, KACST campus; Incubator / Bridge (16 wks) / Accelerator (needs sales); no equity or cash terms published | thegarage.sa (checked Dec 2026) |

Dates change; verify on the official site before applying. Do not assume any date from
an earlier discussion remains accurate.

## 6. Investor / accelerator questions and answers

1. **What is CRR?** - Resource-routing decision-support for industrial by-products.
2. **Who pays?** - Industrial suppliers and recipients who gain from better routing; a
   SaaS / success-fee model is a hypothesis, not a validated fact.
3. **Why not a marketplace?** - CRR computes and explains the route; it does not trade.
4. **What is validated?** - VERIFIED: the routing/economics engine (1,000-case independent
   oracle, 0 discrepancies), durable Cloud workers (7/7), saved-run persistence across restart,
   the 38-stage acceptance demonstration (38/38 on the reference host), tenant isolation.
5. **What is not validated?** - Market demand, willingness to pay, family-specific
   industrial qualifications, regulatory clearance, human usability research.
6. **Why Saudi Arabia?** - Large industrial base and Vision-2030 waste-reduction policy,
   though this is a strategic hypothesis, not a proven market size.
7. **Is it compliant?** - Not established; a legal-review register exists (see below).
8. **What is the pilot?** - One industrial partner supplies real (permitted) material
   data; CRR runs the engine and compares against their current arrangement.

## 7. Claims and evidence register

| Claim | Status | Evidence |
|---|---|---|
| Exact economics with 0 discrepancies over 1,000 cases | VERIFIED | `md020c_scenario_manifest.json` |
| Saved assessments survive restart with identical reports | VERIFIED | `tests/test_workspace_runs_persistence.py`, `restart_run.txt` |
| Durable worker execution with fencing | VERIFIED | `p20_worker_experiments.json` (7/7) |
| Tenant isolation | VERIFIED (internal) | `test_cloud_durable_api.py`, `test_workspace_runs_persistence.py` |
| 38-stage acceptance | VERIFIED (reference host) | 38/38 demo run |
| Family-specific pathways (date seeds, aluminium etc.) | ILLUSTRATIVE | generic engine over synthetic data |
| Demonstration prices / demand | ILLUSTRATIVE | clearly synthetic |

## 8. Demonstration A - Date-processing by-products (ILLUSTRATIVE)

Inputs: 10 t date seeds. Current arrangement SAR 4,200; roasting route SAR 7,500;
charcoal route SAR 6,450; potential incremental SAR 3,300. At 13 t the capacity
constraint changes the preferred route. **All figures are synthetic illustrations** -
no food-safety or commercial claim. Verify against the running app before presenting.

## 9. Demonstration B - HDPE factory offcuts (strongest verified workflow)

Value Scan (HDPE) is the qualified operational workflow: existing arrangement vs direct
offer vs sorting/preparation, with freight, net return, saved assessment and printable
report. Supported by the executed browser journey.

## 10. Demonstration C - Aluminium recovery (ILLUSTRATIVE with qualification caveats)

Alloy separation, receiving industries, processing costs and the case where a higher
headline price yields a lower net return are illustrative. Aluminium-specific
qualifications are NOT established.

## 11. Pilot proposal

Scope: one industrial supplier, one material stream, synthetic-to-real data under NDA,
one month. Deliverables: current-arrangement baseline, CRR alternatives with economics,
a written comparison report. Success metric: agreement between CRR's ranking and the
supplier's own expert assessment on >= 80% of cases, with any disagreement explained.

## 12. Customer discovery questionnaire (for authorized interviews only)

1. What surplus materials do you produce, and in what volumes?
2. How do you dispose of or sell them today, and at what net price?
3. How do you find buyers or users today?
4. What transport and preparation costs do you pay?
5. What material specifications matter to your buyers?
6. Who decides where material goes?
7. What would you share with a routing tool, and under what conditions?
8. What software do you use for this today?
9. Would you pay for a better routing decision? How much?
10. What would make you join a pilot?

## 13. Demo startup and reset

```
# from the repository root (Windows)
python scripts/crr_ctl.py init     # seed the synthetic demo environment
python scripts/crr_ctl.py start    # app + durable worker, loopback only
python scripts/crr_ctl.py status   # health, database, migration, worker

# reset
python scripts/crr_ctl.py stop
# delete the demo SQLite file, then init + start again
```

The Workspace is served at `http://127.0.0.1:8390/workspace/login` with the
synthetic demo key printed by `init`.

## 14. Offline fallback

If the network or models are unavailable, run the deterministic profile: Core,
knowledge, qualification, Workspace and Cloud operate without generative AI. The
38-stage demonstration and browser journeys use deterministic paths except stages 8/33
(real Laya), which are honestly reported as BLOCKED if the runtime is absent.
