# MD020-C Capability Truth Matrix (C03-05)

Classifications: BACKEND_VERIFIED · PARTIALLY_INTEGRATED · ILLUSTRATIVE ·
BLOCKED_DECISION · UNSUPPORTED · DEFECT.

| Capability | UI | API | Engine | Persistence | Verification evidence | Release status |
|---|---|---|---|---|---|---|
| Material / resource exploration | workspace pages | `/v1/resources`, `/v1/resource-states` | Core | PostgreSQL/SQLite | `test_api_foundation`, `test_workspace_api` | BACKEND_VERIFIED |
| Demand discovery | workspace forms | `/v1/demands` | Core | DB | `test_demand_api`, `test_demand_persistence` | BACKEND_VERIFIED |
| Route comparison | `/workspace/run` | `/v1/routes/compute` | routing + optimization | read-only | `test_routing_api`, `test_routing_optimization_api` | BACKEND_VERIFIED |
| Economic assessment (exact) | run page | assessment/economics endpoints | `industrial_economics`, `economics` | read-only | `test_mvp10/11` oracle, `md020c_scenario_validation` (1000 cases, 0 discrepancies) | BACKEND_VERIFIED |
| Value Scan (HDPE specialist workflow) | workspace | catalogue/verification endpoints | core + catalogue | DB | `test_mvp8_negative`, 38-stage demo stage 7-9 | BACKEND_VERIFIED (qualified, HDPE only) |
| Saved assessments / reports | `/workspace/runs/{id}`, export.json/csv | workspace | assessment | **in-memory (app.state)** | browser 17/17 (`cdef258`) | PARTIALLY_INTEGRATED - survives reload, not restart |
| Genesis discovery | session/sections | `/v1/genesis/*` | coordinator + Core + Jev | DB (sessions, programmes) | `test_genesis_*`, W1 browser | PARTIALLY_INTEGRATED |
| Sequential economic investigation | session | `/investigate`, `/plan-sequential` | `genesis_voi` | DB (budget ledger) | `r03_reference_experiment` (8150/1350), `test_genesis_voi_g06` | BACKEND_VERIFIED |
| AI advisory (Jev) | advisory surfaces | `/v1/intelligence/*` | adapters | inference-run records | `lc02`/`lc03`, Laya + Qwen + e5 inference | PARTIALLY_INTEGRATED (advisory only; tasks unqualified) |
| Durable Cloud jobs | developer pages | `/v1/cloud/durable/*` | `cloud_durable` + worker | **PostgreSQL** | 7/7 process-level experiments, 5 API tests | BACKEND_VERIFIED |
| Legacy Cloud surface | developer pages | `/v1/cloud/*` | in-memory `cloud_jobs` | none (ephemeral) | `test_cloud_fc07`, `test_cloud_jobs_g10` | PARTIALLY_INTEGRATED - ephemeral compatibility surface, not authoritative |
| Change-driven monitoring | none (API) | transition trigger | `monitoring_reassessment` | durable job + intent scope | `test_monitoring_trigger` (2) | PARTIALLY_INTEGRATED - resource changes only |
| Qualification Capital | workspace pages | `/v1/knowledge/*`, `/v1/qualifications/*` | `qualification_service` | DB | `test_knowledge_qualification_md018` | PARTIALLY_INTEGRATED |
| Learning policy (research) | none | `/policy-shadow` | `learning_policy` | JSON artifact | 7 policy + 3 shadow tests; artifact RESEARCH_ONLY | PARTIALLY_INTEGRATED - shadow only, no authority |
| Direct commercial operations | workspace | offer/agreement/reservation/transaction/execution | Core | DB | `test_offer_api`, `test_agreement_api`, PG foundation | BACKEND_VERIFIED (direct only) |
| Transformed commercial operations (B1-B6) | held notice | held | held | - | `DECISIONS.md` | BLOCKED_DECISION |
| Independent external agent | stdlib client | public HTTP | - | - | journey K | BACKEND_VERIFIED |
| Arabic localisation / RTL | workspace shell | `/v1/i18n/catalogue` | `workspace_i18n` | - | browser RTL assertion; `test_workspace_i18n_g09` | BACKEND_VERIFIED (shell; not full content translation) |

## Key limitations (recorded, not hidden)
- Saved runs are process-local (in-memory) - restart durability is PARTIAL.
- The legacy `/v1/cloud/*` surface is ephemeral; the durable `/v1/cloud/durable/*`
  surface is the authoritative persistent lifecycle.
- AI tasks are not production-qualified; AI is advisory only.
- Monitoring triggers cover resource changes only.
- The 10 material families run through one generic engine (no family-specific
  industrial qualification).
- B1-B6 remain held.
