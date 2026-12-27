# MD020 Integrated Product Architecture

One coherent operating product. No parallel architecture was introduced; integration defects
were corrected in place.

## Request path

```
Workspace (server-rendered HTML, cookie session over the API-key store)
  -> FastAPI (crr.api.create_app)
     -> API routers (demand/capability/transformation/routing/economic/opportunity/offer/
        workflow/agreement/reservation/transaction/execution/assessment/genesis/knowledge/
        qualification/cloud/cloud-durable/simulation/workspace/security/intelligence)
        -> services (crr.*_service)
           -> Core (crr.domain.*: deterministic)
           -> Genesis (crr.genesis_service, genesis_voi)
           -> Jev (crr.intelligence.*: advisory only)
           -> durable computation (crr.cloud_durable: PostgreSQL jobs with fencing)
              -> PostgreSQL
           -> evidence / audit (knowledge_model, verification_model, outbox)
  -> Workspace results (assessment view, coordination, sections, exports)
```

## Service authority boundaries

| Service | Authority | Cannot |
|---|---|---|
| CRR Core (`crr.domain`) | Authoritative deterministic computation: feasibility, exact quantities/money, routing, constraints, economics | Be overridden by AI output |
| Genesis (`genesis_service`, `genesis_voi`) | Economically directed discovery; exact EVSI/EVPI; budgets as atomic ledger | Authorize consequential transitions; invent probabilities |
| Jev (`crr.intelligence`) | Advisory interpretation, extraction, generation, embeddings | Authorize, override deterministic constraints, mutate canonical state |
| Cloud durable (`cloud_durable`) | Durable job lifecycle: claim, fence, complete, fail, recover | Fabricate results; double-claim a job |
| Workspace (`workspace_api`) | Human operating surface; synthetic demo writes in the caller's tenant | Bypass role checks; adopt held B1–B6 semantics |
| Reservation/Transaction/Execution | Exact commercial quantities and lifecycle with audit | Execute real industrial operations |
| Knowledge/Qualification | Scoped, evidence-backed knowledge and qualification | Transfer approval across scope; let a document's existence equal truth |

## Component-integration matrix

| Component | Wired to | Verified by |
|---|---|---|
| Workspace sections (17) | backing APIs + server-side actions | `test_workspace_sections_final.py`, browser W1-W6 |
| Assessment service | Core `assess_*` | `test_assessment_api/domain` |
| Genesis session lifecycle | `genesis_model` + `genesis_service` | `test_genesis_*` |
| Durable Cloud jobs | PostgreSQL + `cloud_worker.py` | `test_cloud_durable*`, 7/7 process-level experiments |
| Monitoring reassessment | outbox + `cloud_durable` MONITORING_REASSESSMENT | `test_monitoring_trigger/reassessment` |
| Intelligence providers | `intelligence.registry`, local inference server (loopback) | `test_intelligence_*`, lc02/lc03 |
| Qualification capital | `qualification_service` + workspace | `test_knowledge_qualification_md018` |

## Integration defects corrected under MD020

- Duplicate router mounts (48 duplicate operation IDs) removed from `api.py`; 157 paths
  unchanged (`9434c4a`).
- Cloud tenant-leak in `claim_next_job` fixed; API-key scope-escalation guard added (`1bdf121`).
- Monitoring trigger extended from resource changes to demand revisions (`fed25ab`).

## Operational failure behaviour

Errors are typed domain failures with stable codes (`DomainError.code`, API error envelope with
`code`/`category`/`severity`/`request_id`), not generic 500s: authentication (401),
authorization/scope (403), not-found (404), domain conflict / stale version (409/412), validation
(422), database unavailable (503). Provider-unavailable and unqualified-task paths fail closed
and are labelled, never reported as success.
