# Universal resource intake, knowledge and Jev

## Progressive intake

Create a draft with authenticated organization, attributable description or traceable source artifact and visibility set to private. Accept structured form, free text, signed documents, quarantined images, mapped spreadsheet rows, authorized integration and time-bounded operator delegation. Preview import mappings with row errors, classify duplicate external keys, explicitly accept a version, and never infer unknown fields. Imported records enter the same validation and provenance path.

| Gate | Additional information |
|---|---|
| Draft R0 | Organization/actor, attributable source, description or artifact, record ID and restricted visibility |
| Discovery R1 | Declared family/condition, quantity/unit, coarse eligible location, window and explicitly authorized visibility |
| Assessment R2 | Reviewed grade/properties and tolerances, intended use, methods, QA, handling/storage, comparable demand/inputs and applicable knowledge versions |
| Routing R3 | Source/demand versions, geography, route activities/jurisdictions, available allocation and slots, transformation rules, evidence needs, feasibility and current conditions |
| Negotiation and reservation | Named parties and role mandate, exact terms version, approval limits and quote/window, exact units, current available allocation and hold expiry |
| Authorization R4 | Qualified actors, site/vehicle/slot, approved use/route and current reviewed policy/licences, required evidence and approvals at each relevant action |
| Execution/verification | Attributable planned and observed operation, timestamp, measured mass, custody where applicable, exhibits and required independent claim outcome; reconcile separately |

Record provenance per consequential field: actor, original source/reference, observation time, extraction/review revision and method. Use explicit labels for entered, imported, inferred suggestion, deterministic derived and verified claim. A verified exhibit does not recursively verify its fields. Confirm suggestion to draft, validate then record an authorized change through existing state rules. Retain immutable prior state.

```mermaid
flowchart TD
  Input["Form, text, file or integration"] --> Draft["Private attributable draft"]
  Draft --> Parse["Optional suggestion or direct review"]
  Parse --> Validate["Schema, provenance and units"]
  Validate --> Review["Authorized qualification"]
  Review -->|Unknown| Draft
  Review -->|Scope passed| Lot["Eligible scoped discovery"]
```

## Contextual knowledge and reuse

Retrieve pinned family, grade, property, condition and quality definitions by proposed use, line, scope and time. Load relevant contamination, unit, storage, handling, carrier, transformed output, test and licensing requirements for applicable routes. Plastics may need polymer form and contamination profile; metals alloy certificate and coating/impurity tolerance; agricultural by-products may need moisture, intended use, storage history and admissibility. These are questions for the selected use, not universal mandatory fields. Declared capability, confirmed slot and actual processed amount are distinct. Return provenance and expiry for matches and misses. Preserve each revision in assessment replay. Conceptual R0–R5 readiness stays outside CRR conformance levels.

## Jev tasks and limits

Archived synthetic benchmark: Classic English led four completed runs with 65.29% accuracy and 0.4112 macro F1 over eight tasks; none of the Kev configurations completed. Compatibility accuracy was 0.25 in that dataset. Dataset was rule-derived, 495 examples unreviewed by independent humans. See [benchmark record](../../programme/JEV_BENCHMARK_EVIDENCE.md). The archive demonstrates labelled classification experiments. Provider production interface, artifact provenance, commercial license and Arabic capabilities are unverified. OCR, translation, paragraph explanation and extraction require separately approved mechanisms. The pilot has no required live model.

**Contract for every AI task in the register.** Constrain input to the entitled scope, schema, source revisions, redacted facts and bounded label set. Response metadata includes task/model/runtime revision, input hashes or approved evidence refs, duration, estimated cost and disposition. Reject unsupported class or fields, schema failure, source mismatch, uncalibrated low-confidence and unavailable/OOD input. Confidence remains an evaluation signal and triggers abstention or human review; it never changes mandatory thresholds. Capture reviewer rationale and deterministic recheck. Do not send raw other-tenant, secret, regulated or unnecessary evidence content. Proposed shadow targets are 95th percentile ≤5 s for admitted short classifications and mean ≤SAR 0.10 per invocation with exact matched-task benchmarks and no live authority. Do not grant any task until its business value, per-language class metrics, abstention, false positives, replay, cost, data rights and baseline comparison pass reviewed criteria. The operator can continue through structured UI if the provider times out or fails.

```mermaid
flowchart TD
  Intake["Scoped draft inputs"] --> Jev["Optional Jev suggest"]
  Jev --> Check["Schema and source validation"]
  Check -->|Uncertain or unsupported| Human["Human review or manual entry"]
  Intake --> Human
  Check --> Human
  Human --> Cmd["Deterministic command validation"]
  Cmd -->|Required approvals present| State["Authorized canonical transition"]
```


| AI | Task | Objective | Bounded input | Proposed output | Validation and owner | Evaluation and caveat |
| --- | --- | --- | --- | --- | --- | --- |
| AI-01 | Material family/grade candidate | Help supplier choose an admissible grade | Redacted description, permitted closed labels, knowledge version | Candidate label, explicit unknown, supporting input span if available | Closed labels and grade provenance; human confirms before structured write | Class imbalance and Arabic code mixing; compare per-class result to structured lookup |
| AI-02 | Resource description field assistance | Reduce re-entry in lot draft | Redacted original text and typed field schema | Proposed field values with exact source spans or null | No numeric guess; schema/units; reviewer verifies original, decimals and context | Extractor separate capability and model; no validated Laya extraction |
| AI-03 | Condition interpretation | Help choose clean, mixed, wet, damaged or unknown | Reviewed text, controlled condition list, reported facts | Candidate condition with limitations | Conflicts stay unknown; never imply test/physical fact; reviewer checks | Evaluate rare conditions and grade-specific expressions |
| AI-04 | Demand interpretation | Reduce effort transcribing buyer requirement | Redacted spec text, allowed demand labels, required/optional fields | Classification suggestion or structured extraction if separately validated | Validate dictionary, approved grade, units and allowlist; buyer accepts exact draft | Per-class false accept and unit exactness; never infer capacity/budget |
| AI-05 | Capability interpretation | Map declared facility terms to supported capability category | Text and eligible equipment/capability label set | Candidate capability category | Facility steward confirms attributes; licences/capacity checked independently | Stress unfamiliar capabilities and bilingual labels |
| AI-06 | Transformation interpretation | Identify possible knowledge definition for review | Reviewed facility process text and compatible scoped registry labels | Candidate template ID, no fabricated yield | Versioned definition lookup and conservation requirements; technical steward chooses | Evaluate unsupported class, mixed materials and losses |
| AI-07 | Qualitative compatibility assistance | Prioritize possible comparisons | Scoped reviewed grade, condition and demand descriptors | Candidate qualitative match/mismatch/unknown | Never removes deterministic checks; material/QA review required | Synthetic evidence weakness; gate on pilot false acceptance and abstention |
| AI-08 | Exception interpretation | Route case to the right reviewer | Redacted short report, scoped categories | Suggested issue category and escalation | Policy assigns severity and human owner; no auto release or removal | Class stress missing data, local phrases and rare severe events |
| AI-09 | Evidence triage | Help reviewer find potentially relevant exhibit | Redacted exhibit metadata and claim category, eligible source IDs | Candidate category or order only | Reviewer checks relevance/admissibility and independently decides; no evidence truth inference | Low archived synthetic F1; defer action recommendations |
| AI-10 | Document and photograph intake assistance | Capture text from scoped supported files if validated | Quarantined approved media, permitted OCR scope, template/version | Extracted text and coordinates from separately approved OCR, then field suggestion | Virus/content gates; verify source span and signer; human checks including decimals | OCR, vision and PDF parsing are separate components and scope gates |
| AI-11 | Human-facing explanations | Make a signed deterministic result understandable | Reason codes, explicit facts, permissions and values in structured order | Template rationale, optional validated language paraphrase later | Exact values preserved; cannot introduce new fact, guarantee or optimality | Arabic glossary, QA and translation review; deterministic template fallback |
