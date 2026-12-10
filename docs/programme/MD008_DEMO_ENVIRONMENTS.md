# MD008-I — reproducible local/disposable demo environments, datasets A–H, narrative, deployment plan

**No public deployment.** Everything here runs locally on disposable SQLite (or a local
database of your choice via `CRR_DATABASE_URL`); all data is synthetic and unmistakably
marked; assessments are read-only and grant no authorization.

## 1. Reproducible demo environment

```bash
# one-shot self-contained demo journey (temp DB, in-process server, transcript, cleanup)
python scripts/demo_run.py

# or manually:
CRR_DATABASE_URL=sqlite:///./crr-demo.db python scripts/demo_seed.py   # prints demo key
CRR_DATABASE_URL=sqlite:///./crr-demo.db uvicorn crr.api:app --host 0.0.0.0 --port 8000
# open http://127.0.0.1:8000/workspace/login  (demo key: crr_demo_synthetic_only — disposable env only)
rm -f crr-demo.db   # full reset
```

- `scripts/demo_seed.py` refuses non-SQLite URLs (disposable guarantee), runs alembic
  `upgrade head`, creates the demo tenant + demo-only API key, loads the synthetic knowledge
  fixtures (NOT ADMITTED) and all datasets A–H.
- `scripts/demo_run.py` seeds a temp DB, starts uvicorn on 127.0.0.1, and walks the journey
  over real HTTP (login → load A → run → inspect → export JSON/CSV → load E → fail-closed
  availability), printing a transcript; exits non-zero on any failed assertion.
- Determinism: fixed demo key, fixed dataset specs, seeded synthetic records; assessment
  results are deterministic given the same records and clock-relative reservation windows.
- PostgreSQL is supported locally via `CRR_DATABASE_URL=postgresql+psycopg://…` (the CI
  configuration); the PG-gated test suite runs when `CRR_TEST_POSTGRES_URL` is set.

## 2. Datasets A–H (all synthetic; expected outcomes asserted in tests)

| Dataset | Contents | Expected outcome in the Workspace |
|---|---|---|
| A — `A_hdpe_pellet` | HDPE offcut state + reservation, direct & pellet demands, capability+transformation | FEASIBLE direct + transformation candidates, ranked economics, route SVGs |
| B — `B_aluminum_contrast` | aluminum scrap state + HDPE demand | INFEASIBLE with MATERIAL_OR_STATE_INCOMPATIBLE blocker (unrealized opportunity) |
| C — `C_quantity_shortfall` | state 25 t − 10 t reserved vs 30 t demand | QUANTITY_SHORTFALL blocker, quantified |
| D — `D_fully_reserved` | reservation equals full quantity | available 0, shortfall blockers |
| E — `E_mixed_unit_reservation` | ACTIVE kg reservation on a tonne state | AVAILABILITY_UNKNOWN fail-closed; no guessed number |
| F — `F_partial_economics` | feasible route, caller omits applicable cost | economics PARTIAL, disclosed not_included, **no ranking** |
| G — `G_mandatory_unknown` | demand requires a missing quality key | FEASIBLE but mandatory_unknowns, excluded from ranking |
| H — `H_multi_demand_ranking` | 3 priced demands + transformation with yield | ranking reflects per-output-unit economics incl. yield |

## 3. Demo narrative (the 5 journeys)

1. **Sign in** to the Workspace with the demo key (cookie session over the API-key store).
2. **Select a dataset** (A–H) — loaded idempotently into your own demo tenant with synthetic
   provenance.
3. **Enter synthetic data** if desired (states, demands, capabilities) — validated, safe errors.
4. **Run an assessment** (resource-first or demand-first) — read-only, sharing the MVP-7
   assessment service; ranking with disclosed basis, completeness, truncation disclosure.
5. **Inspect and export** — route visualization (inline SVG), economic transparency
   (status/components/not_included/missing/reasons), blockers & unrealized opportunities,
   mandatory unknowns, provenance; export JSON/CSV with synthetic-demo markers.

## 4. Minimal deployment plan (local/disposable only — no public deploy)

- **Now (MVP-8):** single-process uvicorn + SQLite file (or local Postgres), as above. This is
  the only supported demo configuration.
- **Production (MVP-9+, requires separate founder authorization and Gates B/D/E):** would need
  at minimum: managed Postgres with the alembic migration chain, TLS-terminating proxy,
  shared (not process-local) rate limiting, secret management outside env vars, key rotation
  policy, observability, backups, independent security review, and a public-deployment
  decision. None of this is approved or claimed here.
- Workspace run history is in-memory by design (documented limitation of the demo); the
  durable artifact is the JSON/CSV export.

## 5. Evidence

- `tests/test_workspace_api.py` — 11 tests incl. all datasets A–H expected outcomes.
- `tests/test_api_contracts.py::test_example_client_runs_end_to_end_against_live_server` —
  independent stdlib consumer over real HTTP.
- `python scripts/demo_run.py` — transcript of the full journey (self-verifying).
- Benchmark: `benchmarks/results/mvp7_benchmark_20261210T005246Z.json` (seed 7, commit
  `cccd515`): resource-first 18.4/39.7/45.9 ms vs pairwise-25 baseline 88.7/206.1/208.8 ms at
  n=10/100/1000, with scan-truncation disclosure and baseline-fairness note.
