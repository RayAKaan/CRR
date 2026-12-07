# Jev provider-independent assessment

## Baseline and readiness

The normative DecisionProvider → JevProvider boundary appears in [amendment 0.1.1 §8](../CRR_NORMATIVE_AMENDMENT_0.1.1.md) and [routing §§19–23](../CRR_DECISION_AND_ROUTING_SPEC.md). The code has deterministic advisory construction in src/crr/domain/decision_support.py and optional advisory in the route response. Phase 3G explicitly excludes AI inference. No executable provider classes, API/transport, model pinning, task registry, deployment, commercial license, evaluator or monitoring are present in the pinned repository. The conceptual interfaces support isolation. They need schema and task contracts before implementation. The existing deterministic advisory should remain a usable path when no provider is present or qualified.

The [archived synthetic benchmark check](JEV_BENCHMARK_EVIDENCE.md) reproduced the founder-reported aggregates: Laya Classic English strongest completed candidate, approximately 65.3% mean locked-test accuracy and 0.411 macro F1. Kev configurations did not successfully complete it. No direct comparison with incomplete configurations or proof of production suitability follows. Accuracy and macro F1 differ enough to warrant per-class analysis, class balance baselines and false-positive cost. Public exact-name search did not identify an authoritative model card, API, supported tasks, service conditions or commercial rights for that build. Separate local executable artifact availability from production licensing and data-processing permission.

## Proposed contract and tasks

Allow each task only through a reviewed TASK version and a configured model/provider version, with language, intended use, input fields, allowed source references, output schema, policy, tenant scope, rights, max size and latency budget. Accept structured output with unsupported/abstained status, field-level source citations and diagnostics. Reject invalid schema, ungrounded candidates, unsupported languages and out-of-distribution evidence. Escalate ambiguity and mandatory missing facts. Confidence is a calibrated signal and cannot waive review.

| Advisory tasks | Boundary |
|---|---|
| Classification, material/resource condition and unstructured extraction | Propose structured interpretation and cite document spans. A human or deterministic rule validates against the scoped registry. |
| Demand, facility capability and transformation interpretation | Extract fields and recognizable labels through approved mappings. No implied actual capacity, permit, legal class or conversion. |
| Qualitative compatibility, exceptions and evidence triage | Identify uncertainties and contradictions and aid reviewer queue. Never attest evidence, authorize exception or assign legal/physical state. |
| Explanations | Summarize actual known constraints and ranked options. Recompute all quantities and costs deterministically. Never invent a rule or recommend override. |

Deny provider access to canonical writes, physical approvals, ownership/custody, commitments, verification, mathematical optimum and billing authorization. Limit ingestion of contracts, tickets and partner identifiers to approved data category and tenant. Sanitize inputs as untrusted text. No provider tools, unreviewed document actions or implicit authorization. Manual/fallback path returns reason, current limits and reviewer queue when the model is down, unsupported, unsafe or slow.

## Evaluation and operations

1. Verify artifact identity/hash, task inputs and token/schema limits, provider SDK/offline inference contract, ACL, hosting/transfer and commercial use/redistribution rights. Identify model configuration and test/runtime dependencies. Evaluate English and native Arabic independently, alongside any translation pipeline with glossary, QA and documented provenance.
2. Build practitioner-reviewed, consented real-world data with redaction and held-out hard cases. Compare deterministic heuristics and operator-only baselines. Record locked dataset and split hygiene, model revision, macro F1, per-class errors, empty/abstention behavior, calibrated coverage/risk, Arabic digits and units, cost, p50/p95, time saved and review overhead. Use adequate per-task support and confidence intervals; agree quality and abstention thresholds upfront. Separate unsafe false accept from benign rejection.
3. Start in shadow mode with no operational authority. Only human-reviewed suggestion display follows if evidence shows net value. Proposed discovery target remains ≥25% review time saved and no unflagged critical error in the held-out test. A small sample alone cannot prove safety, so keep deterministic gates permanently.
4. Cache only advisories where allowed, keyed on tenant, task/schema, normalized input/source digests, rule/registry versions and provider revision. Treat requests deterministically when upstream permits. Invalidate on authorization/data/rule/version changes. Never reuse a prior output to grant permissions. Keep auditable provenance without exposing raw sensitive prompts. Measure cost, queue age, drift, refusal, latency, timeouts and schema/grounding failures. Set per-task fallback and a kill switch. Route computation must remain available independently.
