# Reviewed industrial knowledge, readiness and optional Jev

KN-01 and JEV-01 v0.1.0 are proposed for technical review. P2-D11/12/15, GAP-08/10, BL-04/12. Existing [readiness analysis](../phase-02/OPERATIONAL_READINESS.md), [Jev evaluation evidence](../phase-02/INTELLIGENCE_AND_COMPUTATION.md) and [admission register](../phase-02/jev_provider_admission.csv) ground this contract. The classifier evidence is archived and provisional. Legal applicability and production provider rights remain blocked; nothing here establishes either.

## Knowledge and applicability

A reviewed entry has tenant or approved shared catalogue scope, stable namespace and concept ID, immutable revision, type, jurisdiction, parent/supersedes links, typed attributes with exact units, provenance and source version, author, distinct approver where required, reviewed activity/use exclusions, effective interval and status. Types include family, grade/spec, property and unit rule, condition and handling profile, activity, transformation definition and rule applicability. Separate catalogue specification, party declaration and attributed measured finding. An alias only maps to a concept with scoped reviewer approval and explicit validity. A proposed extension receives its own namespace and schemas for accepted units, required attributes, safe stages and reviewed rule bindings. Foreign or unknown namespaces enter structured draft intake and require review before operational use.

Resolve current entries by server-defined material, grade, activity, intended use, leg/jurisdiction, party role and half-open effective window. Use approved version pointers and indexed scope dimensions, then apply exact applicability predicates. A superseding revision is an additive write; preserve earlier catalogues for historical replay. Evaluate each overlapping mandatory rule unless reviewed precedence explicitly supersedes it. Unclear conflicts or unavailable controlling authority give UNKNOWN. Policy maps applicability to evidence requirements and expiry. Signed legal sources are inputs for qualified interpretation, not universal permissions. Each regulatory rule also pins authority, source receipt, covered named activity/route type, role and jurisdiction, controls, qualified reviewer, review time, expiry and escalation owner. If any required legal or insurer determination is missing, keep the exact action held. Never generalize acceptance across lanes, organizations, uses or regions.

| Readiness | Minimum current evidence | Allowed product behavior |
|---|---|---|
| R0 | Attributable draft with unresolved facts marked | Preserve inputs. |
| R1 | Scope-safe catalogue projection | Search/view only. |
| R2 | Versioned material, method, declared demand/use and evaluated known gaps | Assess in context. |
| R3 | Represented feasible path with exact quantities and documented unresolved conditions | Show candidate and constraints. |
| R4 | Reviewed basis and legal scope, evidence, capability, participants, live revalidation and exact approval | Future expressly authorized action only. |
| R5 | Separately accepted verified outcomes and paid repeat evidence | Scoped commercial validation only. |

Readiness is attached to (material revision, grade/condition, exact use, leg, facility, jurisdiction, participants, action/interval, required evidence policy). Preconditions are independently reevaluated. Changed review intervals, terms, condition, licence, verified claim or context advance the relevant version and invalidate derived prior status for affected actions. Retain attributable historic statuses. No live R4 grant in Phase 3. Acceptance holds include overlapping reviewed rules, changed grade or intended use, unreviewed alias, expiry boundary, lost evidence and stable replay of historic catalogue revisions.

## Jev boundary and task admission

Reuse task IDs AI-01 through AI-11 and baseline input/output/minimization rules in the [task register](jev_task_contracts.csv). An isolated, optional provider receives exactly the named task schema, approved locale, minimal consented input, permitted labels, source spans where applicable, schema/model/config references and deadline. Server projection checks grant and sensitivity prior to export. Response is advisory (task ID, schema version, candidate labels or suggested fields, source pointers, bounded confidence when calibrated, abstain reasons, opaque provider provenance). Never send raw private attachments, infer missing quantities or units, or persist unrestricted provider outputs. A timeout, refusal, unsupported locale, misleading assertions, out-of-domain result, invalid schema/label/provenance, or unavailable provider goes to manual/structured review. Deterministic parsing/compatibility and user confirmation remain necessary before any valid declaration. Jev has no command, approval, publication or independent verification capability.

Admission binds task, model digest/version, distribution/commercial rights, runtime and data terms, qualifying locales, reviewed privacy/security gates, approved consent, calibration cutoff, evaluation dataset policy, budget, and expiry. Verify rights and operator approval first. Shadow-only replay needs permission too. Evaluate independent labelled fixtures per Arabic/English/code-mixed subgroup and classes, baseline against manual/structured handling, report precision/recall, coverage/abstention, calibration, harmful false acceptance, disagreement, latency and measured cost. Class thresholds, sample size and allowed errors require review before live use. Track provenance and disable any expired/withdrawn admission. No new inference was run. Maintain deterministic explanation templates sourced from reason codes, verified facts and disclosure policy.

```mermaid
flowchart TD
  I["Scoped reviewed input"] --> P["Optional admitted task"]
  P --> V["Validate advisory schema"]
  V --> H["Human or structured intake"]
  I --> H
  H --> D["Deterministic authority checks"]
```
