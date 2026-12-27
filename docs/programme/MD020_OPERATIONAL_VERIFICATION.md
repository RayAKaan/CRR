# MD020 Operational Verification

## Cloud workers (P20-06) — 7/7 PASS

Genuine separate worker processes against PostgreSQL (Docker `postgres:16`), evidence
`p20_worker_experiments.json`, harness `scripts/p20_worker_experiments.py`, commit `2ca98bf`.

| Experiment | Result | Verified |
|---|---|---|
| A two workers compete | PASS | exactly one worker processed the job (`workers_that_processed=1`) |
| B lease recovery | PASS | expired lease requeued the job |
| C reclaimed completes | PASS | after reclaim the job SUCCEEDED at attempt 2, fencing 2 |
| D stale rejected | PASS | old fencing token rejected; final result remains valid |
| E cancel queued | PASS | queued job became CANCELLED; worker found no job |
| F retry exhaustion | PASS | job terminated FAILED after retry limit |
| G restart persistence | PASS | job survived restart QUEUED -> SUCCEEDED |

Contract is **at-least-once execution with fencing**, not exactly-once. An ordinary developer
credential cannot obtain worker authority; callers cannot fabricate results.

## Performance (P20-10) — deterministic only

Evidence `p20_performance_results.json`, harness `scripts/p20_performance.py`, commit `814d9fc`.
Environment: SQLite in-memory (StaticPool), Ryzen 3 3100, 16 GB RAM under concurrent unrelated
load; **no AI inference**.

| records | retrieval median | demand count median | bounded Core generation |
|---:|---:|---:|---:|
| 10 | 0.39 ms | 0.20 ms | 5.33 ms |
| 100 | 1.00 ms | 0.16 ms | 8.56 ms |
| 1,000 | 1.11 ms | 0.22 ms | 10.60 ms |
| 10,000 | 1.26 ms | 0.85 ms | 12.77 ms |
| 100,000 | 1.09 ms | 5.62 ms | 12.12 ms |

Meaning and limits:

- **retrieval**: tenant-scoped state lookup latency; effectively flat across scales.
- **demand count**: a COUNT query over demands; rises at 100k (index/scan cost).
- **bounded Core generation**: candidate generation for one source against declared demands,
  bounded by `AssessmentLimits` (max_demands/max_sources/max_capabilities/max_transformations).
  This is **bounded candidate generation, not complete graph-wide routing**.
- Single-process SQLite; 20 repetitions for retrieval/count, 1 repetition for generation.
  Correctness of the returned candidates is asserted by the assessment test suite.

No claim of full industrial-network scalability is made or supported.

## Deployment (P20-09)

`scripts/crr_ctl.py` provides the operating interface (init/start/status/verify/backup/restore/
stop). Durable worker entry point `scripts/cloud_worker.py`. Migration head `v0a1b2c3d4e5`
(24 migrations). Health is component-specific at the API layer (`/health`, `/ready`); the
inference server exposes its own model-load health. Loopback-only by default.
