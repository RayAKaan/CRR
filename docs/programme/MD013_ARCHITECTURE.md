# MD013 — Jev (Universal Intelligence Infrastructure) architecture specification

Date: 2026-12-10. Branch: `feat/mvp-13-intelligence-infrastructure`. Status: engineering
implementation of the MD013 directive on top of the CRR foundations; development
acceptance only, never production.

## 1. Normative boundary (preserved, not replaced)

The normative provider boundary of `docs/CRR_NORMATIVE_AMENDMENT_0.1.1.md` §8 and
`docs/CRR_DECISION_AND_ROUTING_SPEC.md` §§19–23 is preserved verbatim in intent:

```text
Decision Engine
    ↓
DecisionProvider            (bounded interface — this package)
    ↓
JevProvider / other provider (adapters; lazily loaded)
```

- Provider input is limited to the minimum context necessary for the decision.
- Provider output is parsed, schema-validated, checked against authoritative facts
  and hard constraints, recorded with provider/model/version metadata, attributed,
  and rejected or escalated when inconsistent.
- The provider has no implicit authority to mutate canonical state.
- The existing deterministic advisory implementation in
  `src/crr/domain/decision_support.py` is **preserved, not replaced**: it remains the
  usable path when no provider is present or qualified.

Permanent MD013 boundary: models are advisory-only. Deterministic systems retain
authority over canonical state, feasibility, quantities, economics, optimization,
commitments, reservations, execution authorization, verification and financial
authorization. Unknown mandatory information still blocks. No model output,
confidence, score, classification or recommendation may override a mandatory
constraint.

## 2. Layered architecture (CP08–CP23)

```text
DOMAIN (canonical, deterministic, authoritative)
    ↓  (only via explicit, bounded task calls)
TASK REGISTRY (versioned tasks, lifecycle, schemas, limits)
    ↓
DECISION PROVIDER CONTRACT (src/crr/intelligence/provider.py)
    ↓
ADAPTER (deterministic fallback | Laya local | future providers)
    ↓
RUNTIME (lazy loading, limits, cache, circuit breaker, kill switch)
    ↓
DECODER / OUTPUT NORMALIZATION (strict validation, reject list)
    ↓
NORMALIZED ADVISORY (AdvisoryEnvelope: status, answers, provenance, diagnostics)
    ↓
VALIDATION / POLICY (grounding, no invented spans, advisory-only envelope)
    ↓
REVIEWED DRAFT or DETERMINISTIC FALLBACK  (never a canonical command)
```

Package layout (all under `src/crr/intelligence/`):

| Module | Role |
|---|---|
| `errors.py` | fail-closed error taxonomy with stable codes |
| `provider.py` | `DecisionProvider` protocol, `AdvisoryEnvelope`, `ModelInput`, `AdvisoryRequest`, `RawProviderResponse`, answer semantics |
| `tasks.py` | versioned task registry + lifecycle (draft/evaluated/qualified/suspended/retired) |
| `models.py` | versioned model registry + `ArtifactPin` supply-chain pins |
| `knowledge_vocab.py` | versioned candidate vocabularies for choice questions |
| `inputs.py` | sanitization, minimization, model-native state/questions, budget/truncation |
| `outputs.py` | normalization, strict reject list, envelope construction |
| `runtime.py` | limits, tenant-scoped advisory cache, circuit breaker, kill switch, batching, metrics |
| `adapters/deterministic.py` | rule-based provider; full AI-disabled operation; test double |
| `adapters/laya.py` | Laya adapter; imports the SDK lazily inside `load()` only |
| `registries.py` | default task + model registries with CP06 pins |
| `service.py` | facade used by the API layer |
| `eval.py` | frozen datasets, metrics, calibration, qualification gate |
| `training_export.py` | versioned export, champion/challenger lifecycle |
| `network.py` | tenant-scoped derived observations, evidence classes |
| `api.py` | bounded read-only `/v1/intelligence/*` endpoints |

## 3. Core isolation invariant

`src/crr` (outside `intelligence/adapters/laya.py`) contains **no** import of
`laya`, `torch`, `transformers`, `vegaml` or any hosted SDK. This is enforced by
`tests/test_intelligence_contract.py::test_core_never_imports_model_sdks` and
`test_laya_adapter_imports_sdk_lazily_only`. The application starts and operates
fully with the model runtime absent; there are no uncontrolled downloads at
startup.

## 4. Task registry (CP09)

Tasks are the only way intelligence is requested — there is no arbitrary-prompt
endpoint. Each `TaskSpec` carries task_id, version, lifecycle, risk class, input
fields, output schema (per-question `AnswerKind`), candidate vocabulary, byte /
question / token limits, allowed source references, tenant scope, and the
deterministic authority that remains regardless of output. Lifecycle transitions
are explicit; `QUALIFIED` always means synthetic/dev qualification only and is
annotated as such. A `DRAFT` task cannot be requested (`TASK_NOT_QUALIFIED`).

## 5. Model registry (CP10) and replaceability (CP11)

Proposed IDs: `laya-classic-english`, `laya-classic-multilingual`,
`laya-typed-decisions`, `laya-vega-0.8b`, `laya-vega-4b`, `typesafe-jev-hosted`,
`custom-finetuned`, `deterministic-fallback`. Each model declares the tasks it
supports; a model that does not declare a task is **explicitly rejected**
(`UNSUPPORTED_TASK` — a successful safety outcome), never emulated. The
deterministic fallback is admitted for dev use and answers all registered
synthetic tasks without any model runtime. A custom checkpoint goes through the
same adapter contract; an incompatible checkpoint is rejected.

## 6. Input engineering (CP13–CP18)

- `AdvisoryRequest.model_payload()` is the only data a provider may receive:
  `{state, questions, language}`. The tenant ID is used locally for cache/audit
  keying only and is never placed in the payload.
- `sanitize_state` redacts credential-shaped, tenant-ID-shaped, price-shaped and
  email-shaped content (`[REDACTED]`), strips control characters, NFC-normalizes,
  and fails closed on empty results. Unicode/Arabic text is preserved.
- Questions are rendered model-natively with declared semantics: `choice` carries
  the versioned candidate vocabulary as ordered `criteria`; `noul` is P(true);
  `score` is an ordinal legend. No whole database, no locations, no PII is sent.
- The original text is preserved locally alongside the normalized state with
  source label, claims-vs-verified flag, missing fields, conflicts and language.
- The real context budget is enforced per task; overflow sets `truncated=True`
  and the runtime routes the request to human review — never silent repair.
  (When a Laya runtime is loaded, the official tokenizer replaces the
  conservative estimator; the estimator errs on the high side.)

## 7. Output handling (CP19–CP23)

- Native fields are normalized per kind. Missing answers/diagnostics are
  `None` — unavailable, never zero.
- `answer_confidence` and `confidence` remain distinct fields; no universal
  confidence threshold is applied anywhere; `act_probability` is recorded as a
  routing hint and is never CRR authorization (`AdvisoryEnvelope.authorization`
  is always `"NONE"`).
- Strict reject list (reject, never repair): unknown question names, kind
  mismatch, choice outside the declared vocabulary, probabilities outside
  [0,1] or non-finite, score outside its legend, `noul` coerced to Boolean,
  invented/unknown output fields, source spans without verified span support
  (Classic Laya has no verified spans; none are invented).
- The envelope is stable and advisory-only: status categories PROVIDED /
  ABSTAINED / UNSUPPORTED_TASK / MODEL_UNAVAILABLE / OUTPUT_REJECTED /
  FALLBACK_DETERMINISTIC / DISABLED, full task/model/provider/revision identity,
  input digest, measured latency, provenance (no raw prompt logged by default),
  `human_review_required=True`, `synthetic_labeled=True`.

## 8. Runtime (CP42–CP48)

`IntelligenceRuntime` owns: lazy provider registration/loading (no downloads at
startup), the kill switch (`disable()` affects only providers — the deterministic
core never calls the runtime), limits (bytes, questions, candidates, batch,
queue, concurrency, timeout, memory, retries), a tenant-scoped advisory-only
cache keyed on (tenant, task, version, model revision, input digest) with
per-tenant invalidation and no cross-tenant reuse, a circuit breaker with reset,
and metrics (calls, statuses, cache hits/misses, truncation-to-review, latency).
Batching preserves per-request identity. Model workloads are bounded by a
concurrency semaphore so they cannot starve deterministic route computation.
All latency numbers reported are CRR-measured; upstream latency is never
reported as CRR-measured.

## 9. Evaluation, training, network intelligence

- `eval.py` (CP30–CP36): frozen, hash-fingerprinted synthetic datasets with
  train/calibration/test splits and leakage checks (unique IDs, gold labels never
  derived from model predictions); baselines always reported; metrics accuracy,
  per-class + macro F1, Brier, ECE, risk-coverage at a stated operating point,
  critical false positives on adversarial rows, p50/p95 latency; qualification
  targets are proposed engineering targets (≥0.80 macro F1 low-risk, ≥95%
  precision on the displayed subset, no unflagged critical error, beats
  baseline); insufficient sample ⇒ UNQUALIFIED; qualification failure never
  blocks deterministic functionality; human review mandatory.
- `training_export.py` (CP37–CP41): versioned export of state/questions/expected;
  auto-accepted model outputs can never be labels; soft distributions only with
  human-authorized labels; seeds recorded; champion/challenger registry with
  human-only champion admission; no auto-promotion, no continuous learning, no
  paid GPU training.
- `network.py` (CP57–CP59): derived observations only from the tenant's own
  actual records; cross-tenant aggregation refused; evidence classes
  (synthetic/estimate/declared/reported/verified/unresolved) never merged;
  knowledge feedback only via reviewed corrections (never auto-published).

## 10. API (CP49–CP56)

Bounded, read-only, task-based endpoints under `/v1/intelligence/*` (see
`docs/CRR_API_CONTRACT.md`): `GET /tasks`, `GET /models`, `GET /metrics`,
`POST /advise`, `POST /control/kill-switch`. Scopes: `intelligence:read`,
`intelligence:advise`, `intelligence:admin`. No arbitrary prompts, no
unapproved models, no credential leaks; every response carries the advisory
notice. Intake suggestions would require explicit human confirmation via
existing authorized commands (not offered). The deterministic assessment
engine remains independent; the model may only refer to existing candidates;
unknown stays unknown, infeasible stays infeasible.
