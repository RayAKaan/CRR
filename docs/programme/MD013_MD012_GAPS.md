# MD013 CP02 — completion record of the authorized MD012 integration gaps

Date: 2026-12-10. Scope: only the gaps MD012 left open and MD013 was authorized to
close. Held decisions (P3-N01/N03/N05 held; P3-N04 synthetic-only; transformed
reservations / capacity commitment / canonical transformation accounting deferred
as founder packages) are **preserved unchanged** — nothing here reopens them.

## 1. Workspace visibility of freshness / workflow / claim evidence / reconciliation

- `GET /workspace/coordination` (session-authed, read-only, tenant-scoped) now shows,
  per opportunity: the **recomputed** freshness verdict (FRESH/STALE with reasons),
  workflow object counts (offers / agreements / reservations / transactions /
  executions), operations split **planned vs reported**, verification record counts,
  and the validity window.
- The freshness computation was refactored into a reusable read-only helper
  `compute_freshness(session, org, unit_registry, opportunity)` in
  `src/crr/workflow_api.py`, shared by `POST /v1/opportunities/{id}/revalidate`
  and the workspace page — one implementation, no divergence.
- Claim evidence / reconciliation visibility: the page's verification column counts
  VerificationRecord rows (exhibit/admission/claim/determination/reconciliation
  kinds), keeping determinations distinct from planned/reported operations. The
  JSON `GET /v1/opportunities/{id}/workflow` remains the machine-readable graph.

## 2. Role-to-operation matrix

| Role (scope set) | Read-only intelligence | Advisory request | Kill switch | Canonical mutation |
|---|---|---|---|---|
| any authenticated key with `intelligence:read` | tasks/models/metrics | no | no | never |
| + `intelligence:advise` | yes | `POST /v1/intelligence/advise` | no | never |
| + `intelligence:admin` | yes | yes | `POST /v1/intelligence/control/kill-switch` | never |
| workspace session (`assessments:compute`+) | `/workspace/coordination` | no | no | no (read-only page) |
| commercial roles (offers/agreements/…) | unchanged | no | no | via existing authorized commands only |

Intelligence never mutates canonical resources, knowledge, availability,
feasibility, offers, reservations, transactions, schedules, verification or funds —
enforced by `tests/test_intelligence_eval_security.py` authorization-invariant
tests (a malicious provider's output still yields `authorization=NONE`).

## 3. Independent API workflow documentation

- `docs/CRR_API_CONTRACT.md` gained the MD013 section: the five
  `/v1/intelligence/*` endpoints with scopes, request/response shapes, the
  advisory notice, and the additive-only guarantee.
- `examples/intelligence_client.py` is a stdlib-only plain-HTTP consumer of the
  intelligence API (like `examples/assessment_client.py` / `workflow_client.py`).
- `examples/intelligence_workspace.html` is the minimal workspace intelligence UI:
  clearly synthetic-labeled, advisory-only banner, no AI confidence shown as a
  certification score, Arabic localization direction noted (envelope carries
  `language`; RTL rendering planned for `ar`).

## 4. Accurate demo coverage (no overclaiming)

- MD012's 17-step report (`scripts/demo_md012_run.py`, 17/17) covered the
  commercial journey assessment → … → denial; it did **not** show the full 24-step
  journey, and MD012 did not claim it did.
- MD013's own demonstration is `scripts/demo_md013_run.py`: 24 steps, reported as
  passed/failed/blocked/NA honestly; at delivery it reports **24/24 PASSED**.
  Steps cover: branch/HEAD, registries, task lifecycle, sanitization,
  minimization, advisory provided/abstained/unsupported/rejected, cache,
  invalidation, kill switch, truncation-to-review, eval run, dataset freeze,
  training export, champion admission, network observations, API surface,
  no-SDK-imports, deny-by-default.
- Nothing unimplemented is simulated as successful; a correctly rejected
  model/task is reported as a successful safety outcome, not hidden.

## 5. Planned vs reported vs verified

- ExecutionOperation modes PLANNED | REPORTED are surfaced separately everywhere
  (workflow JSON, workspace page).
- VerificationRecord kinds (exhibit/admission/claim/determination/reconciliation)
  remain determinations — never model outputs.
- The MD012 demo's reported-operation payload fields
  (`quantity_value/quantity_unit/unit_registry_version` + `location_id` + If-Match)
  remain the only accepted reported-op shape; MD013 does not alter execution
  contracts.

## 6. Service inventory without duplicating APIs

`GET /v1/intelligence/tasks` and `GET /v1/intelligence/models` expose registry
metadata (lifecycle, schemas, limits, artifact pins, status) — they do not
duplicate the domain APIs (opportunities, offers, routes, …), which remain the
only mutation paths.
