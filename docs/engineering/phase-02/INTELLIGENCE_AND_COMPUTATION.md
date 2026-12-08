# Intelligence, industrial knowledge and computation

**CP8 · 2026-12-08.** [Jev benchmark evidence](../../programme/JEV_BENCHMARK_EVIDENCE.md), [Phase 1 task contracts](../../product/phase-01/ai_task_requirements.csv), [deterministic review](deterministic_capability_implementation.csv) and [task admission](jev_provider_admission.csv).

## Provider admission and authority

The pinned source has `DecisionAdvisory` and deterministic advice computed over a ranked candidate set. `DecisionProvider` and `JevProvider` are normative conceptual boundaries, with no executable external adapter, registry, pinned artifact or provider call. Some commercial records store advisory provenance. It remains historical/derived data and is insufficient to authorize an action. CP3 approval and the structured/manual path remain independent. The existing reproducible archive supported eight labelled classification experiments, with Laya Classic English strongest of four completed configurations (65.29% mean accuracy, 0.4112 macro F1, 495 unreviewed examples per completed configuration). No Kev configuration completed. Never extrapolate to an unrestricted assistant, Arabic, OCR, extraction, translation or legally consequential reasoning. Reuse the checked archive and public search result from the existing audit. No new inference, model download, license verification or primary evaluation occurred at CP8.

Admission remains **BLOCKED_BY_EXTERNAL_DEPENDENCY**. Obtain exact publisher/artifact URL and revision/digest, installed runtime and versioned request/output examples, task labels and input bounds, hardware/memory/latency/cost footprint, model/data licensing and commercial/distribution rights, deployment/processing terms and data residency, supported security and provider revocation process. Evaluate normalized mixed Arabic/English input and review on independent real permitted data before any language claim. Private proof can govern whether external adapters receive scoped inputs. Preserve provenance and no canonical mutation or authorization from model output.

A task adapter receives permission-approved, minimized, versioned context and an explicit schema. It returns closed labels/strict typed candidate fields with evidence basis where supported. Unknown/invalid/out-of-distribution/low confidence triggers abstention or human review. Pin task schema, glossary/registry revision, artifact/runtime and policy; record hashes/opaque sources, time, validated output, disposition, cost/latency and reviewer rationale. Use controlled timeouts and deduplication scoped by grants, task and source/model revision. Human confirmation cannot bypass deterministic facts, product scope or needed authority. Use exact templates for explanations with reason codes and operative values, with manual structured fallback on any outage. Per-task eligibility and separate component needs appear in the register; none is approved for live Laya.

```mermaid
flowchart TD
    Intake["Scoped human or structured input"] --> Decision["Deterministic workflow"]
    Intake --> Adapter["Optional admitted task adapter"]
    Adapter --> Draft["Schema check, abstention and review"]
    Draft --> Decision
    Decision --> Gate["Mandatory deterministic command gates"]
    Gate --> Record["Attributed canonical changes when permitted"]
```

## Knowledge and readiness

Separate stable material-family/grade definitions and dimensioned properties from condition, legal/review scope and user declarations. Reuse `ResourceState.quality` and `physical_properties`, Demand specification, Facility Capability and Transformation definitions where appropriate. Today these combine exact primitives with extensible represented fields; they do not prove a curated catalogue. New knowledge versions should pin provenance, authorized curator, applicability (grade, use, jurisdiction and condition), dimensional constraints, evidence and tolerances, active dates and supersession. Captured values remain claims. Search projections and AI suggestions are derived; production feasibility depends on current approved facts and applicable rules. Support context-specific properties (contamination, storage and handling, transport, evidence, policy and safety), compatible downstream applications, time-bound capacity and bounded transfer across industries. No automatic operational activation or invented grade properties.

```mermaid
flowchart TD
    Scope["Grade, use, condition, location and date"] --> Filter["Indexed and version-scoped knowledge"]
    Filter --> Material["Properties, quality and handling"]
    Filter --> Process["Capabilities and transformations"]
    Filter --> Rules["Reviewed rules and evidence scope"]
    Material --> Evaluate["Deterministic feasibility assessment"]
    Process --> Evaluate
    Rules --> Evaluate
```

## Routing and optimization scope

Observed candidate generation starts with one explicit resource/demand pair and creates direct or single-transform variants. It reads eligible tenant data, scans transformation/capability relationships in memory and assigns derived candidate fingerprints. Single-transformation compatibility, cap, quantity and temporal checks are represented. No arbitrary-depth, assignment to many demands, independent coupled input/output hyperedges, bounded graph engine, current availability/version invalidation network or economic portfolio allocation was observed. For T transformations and E eligible capability edges, the observed enumeration scales with scans and repeated matching along those edges. Per-candidate rules and metrics add cost. Ranking takes sorting over eligible scored candidates with stable ID tie-break. No evidence of a general solver, global optimality, or production throughput. The HTTP ranking currently assembles mostly duration metrics. Unsupported objective/metric input should receive consistent scoped validation; broad passthroughs and Decimal range deserve later conformance tests.

Use relational authoritative data and version-scoped indexed retrieval first. Generate a bounded feasible set with explicit partial search, then apply independent mandatory constraints and ranking. Branching b across depth d may grow as b^d without pruning and deduplication. Bound depth, candidate count, label vectors, solver time/memory and deadline. Maintain stable IDs scoped to leg versions, disallow reuse of allocated capacity and handle cycles/duplicate paths without removing feasible alternatives unreported. Coupled processes may later require hyperedge or batch input/output representations; these can remain projections of relational records with a reviewed conservation model. Protect resource, capability and rule versions in cache keys; invalidation cannot authorize.

| Problem | Variables, constraints and objective | Initial method and truthful output |
| --- | --- | --- |
| Direct match and landed cost/proceeds | Binary eligible candidate choice, exact quantity per comparably qualified outcome. Restrict grade, demand, approved legs, window, verified legal scope and available quantity. Minimize SAR per usable tonne or maximize same-basis supplier net amount. | Filter and stable sort scoped valid candidates. Return no evaluated match, unresolved facts or truncated search explicitly. |
| Shared resource and processing capacity | Continuous exact quantities `x(i,j)` in a normalized unit; balances, input/output coefficients and slot capacity are hard. Minimize eligible costs or maximize net contribution subject to served demand. | LP only when flow is divisible, inputs fixed, cardinality irrelevant and data complete. Recheck exact result before commitments. |
| Loads, scheduling and activation | Binary load/slot/action assignment and nonnegative quantities; equipment, min-batch, site, windows, occupancy and applicable rules. Objective eligible total charges, throughput or configured service/price trade-off. | Integer scheduling/MILP only when demand warrants it. On timeout report feasible incumbent, validated gap/bound and time, or no feasible solution found within scope. An incumbent is not necessarily optimal. |
| Transformation-aware and uncertain | Bounded validated path choices and yield/loss scenarios; conservation, capacity and approval hard constraints; factual uncertainty as distinct scenarios, plus reviewed cost/service preferences. | Compare transparent scenario bounds or run a constrained version when justified. Unresolved mandatory facts hold operation. Do not claim global optimality outside solved scope. |

## Benchmark and continuation

Extend [programme workloads](../../programme/BENCHMARK_PLAN.md) and [Phase 1 NFRs](../../product/phase-01/nonfunctional_requirements.csv). Sweep resource/demand pairs (100/10k/100k), facilities (10/100/1,000), material definitions (1/10/100/1,000), transformation density and depths (0/1/2/4), rule counts (10/100/1,000), 1/10/50/100 concurrent actors and mixed short updates/reservation contention bursts. Change one variable first, then test dense multi-jurisdiction combination and failure/expiry load. Measure latency percentiles, memory, CPU, DB plans/locks, evaluated/excluded counts, solver boundary, event lag, cold/warm caches and cost; verify stable exact quantities, mandatory gates and reproducibility on each workload. Use sparse vs dense scenarios and explicit limited candidate budgets before claiming overhead. These are proposed loads; no measured performance or licensed provider deployment. CP9 audits operational readiness and external dependencies.
