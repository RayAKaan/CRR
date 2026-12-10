# CRR developer guide (MVP-8)

How to run, consume, and extend the CRR reference API and the synthetic-demo Workspace.
Normative contracts live in [CRR_API_CONTRACT.md](CRR_API_CONTRACT.md) and
[CRR_ASSESSMENT_CONTRACT.md](CRR_ASSESSMENT_CONTRACT.md); machine-readable response schemas
live in `contracts/`. **Change policy: additive only.** No endpoint, field, or enum value
present at `main` may be removed or narrowed without explicit founder approval; new fields
must be optional or additive. `tests/test_api_contracts.py` enforces this against the
base snapshot `tests/base_api_paths.json`.

## 1. Quickstart (local, disposable, synthetic)

```bash
uv sync --locked --extra dev          # locked deps only (ruff/mypy/pytest/httpx/jsonschema)
uv run pytest -q                       # full suite (SQLite; PostgreSQL tests skip without CRR_TEST_POSTGRES_URL)
uv run ruff check src tests && uv run ruff format --check src tests
uv run mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py

# disposable synthetic demo instance
CRR_DATABASE_URL=sqlite:///./crr-demo.db uv run python scripts/demo_seed.py
# prints a demo-only API key (crr_demo_synthetic_only)
CRR_DATABASE_URL=sqlite:///./crr-demo.db uv run uvicorn crr.api:app --host 0.0.0.0 --port 8000
```

Open `http://127.0.0.1:8000/workspace/login`, sign in with the demo key. Every page carries
the SYNTHETIC DEMO banner; all data is synthetic; assessments are read-only and grant no
authorization. Delete `crr-demo.db` to reset.

## 2. Authentication and scopes

- Bearer API key: `Authorization: Bearer <key>`. Keys are stored as SHA-256 hashes only.
- Each key belongs to one actor in one organization; **all queries are tenant-filtered**
  (cross-tenant ids return 404, never data).
- Scopes gate writes/reads: `organizations:read`, `actors:read/write`, `locations:read/write`,
  `resources:write`, `demands:write`, `assessments:compute`, … (`admin:*` implies all).
- `Idempotency-Key` header is honored on mutating POSTs.
- The Workspace session is an HttpOnly cookie holding the same API key; sign out drops it.

## 3. Response and error envelopes (contract)

Success: `{"data": …, "meta": {"request_id", "api_version": "v1", "schema_version": "0.1"}}`
— see `contracts/envelope.schema.json`.

Error: `{"error": {code, category, severity, message, details, retryable, request_id,
correlation_id}}` — see `contracts/error.schema.json`. Errors never leak tracebacks or
internal state; 401/403 for auth, 404 for missing/cross-tenant, 422 for validation,
429 for rate limits.

## 4. Key endpoints

| Method & path | Scope | Purpose |
|---|---|---|
| `POST /v1/locations`, `POST /v1/resources`, `POST /v1/resource-states` | locations:write / resources:write | create synthetic records in your tenant |
| `POST /v1/demands` | demands:write | create a demand |
| `POST /v1/routes/compute` | routing | existing deterministic route computation (unchanged) |
| `POST /v1/assessments/resource` | assessments:compute | **read-only** resource-first discovery: candidates, ranking, blockers, provenance |
| `POST /v1/assessments/demand` | assessments:compute | **read-only** demand-first discovery |
| `/workspace/*` | assessments:compute (cookie session) | browser Workspace over the same assessment service |

Assessment request/response contract (assessment-0.1): see
[CRR_ASSESSMENT_CONTRACT.md](CRR_ASSESSMENT_CONTRACT.md) and
`contracts/assessment_response.schema.json`. Highlights: exact `Decimal` quantities/money
(serialized as strings), economics statuses `COMPARABLE | PARTIAL | UNKNOWN | INCOMPARABLE |
NOT_APPLICABLE` (PARTIAL = applicable component omitted, disclosed and never ranked),
`records_available_for_consideration` vs `records_scanned` truncation disclosure,
`completeness.truncated`, mandatory unknowns block ranking, ranking is not network-wide
optimization and never overrides a physical rejection.

## 5. Independent consumer example (stdlib only)

```bash
CRR_BASE_URL=http://127.0.0.1:8000 CRR_API_KEY=<demo key> \
    python examples/assessment_client.py
```

`examples/assessment_client.py` uses only `urllib` — no SDK, no project imports — and is
executed end-to-end against a live server by `tests/test_api_contracts.py`.

## 6. Limits and failure behavior

- Assessment scan/evaluation limits are request-settable (`limits` block) and disclosed in
  `completeness`; truncation is always flagged.
- Compute endpoints are bounded; process-local rate limiting returns 429 with the error
  envelope (retryable=true).
- Domain violations fail closed: `UNKNOWN` never becomes zero, mixed-unit reservations make
  availability `AVAILABILITY_UNKNOWN`, and no endpoint mutates canonical state during
  assessment.

## 7. Synthetic-demo rules (mandatory)

Demo data must be unmistakably synthetic (provenance `source_type` marks it), the Workspace
banner must stay on every page, and no display may claim guaranteed savings, best possible
route, full compliance, verified supplier, ready for shipment, AI-certification, or zero
risk. No external outreach, no public deployment, no real-world knowledge admission from
this guide.
