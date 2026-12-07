# Deterministic reasoning, routing and economics

## Reasoning outcomes

Use PASS, FAIL, UNKNOWN and NOT_APPLICABLE for internal scoped rule outcomes. Map to existing API outcomes only through reviewed compatibility. NOT_APPLICABLE requires a recorded rule, basis and scope. A mandatory FAIL or unresolved mandatory UNKNOWN blocks the relevant command; a preference may influence order within feasible options. The [26-capability register](deterministic_capability_map.csv) gives current support, authoritative sources and tests. Keep immutable explanation snapshots and revalidate current domain facts independently of cached results.

```mermaid
flowchart TD
  Start["Normalize entitled lot or demand"] --> Applicable["Load scoped versioned facts and rules"]
  Applicable --> Candidate["Bounded candidate generation"]
  Candidate --> Check["Physical, availability and regulatory checks"]
  Check -->|Fail or mandatory unknown| Hold["Exclude or request evidence"]
  Check -->|Required checks pass| Compare["Compare feasible alternatives"]
  Compare --> Review["Explain price basis and conditions"]
  Review --> Auth["Explicit scoped approvals"]
  Auth --> Recheck["Revalidate current facts at command boundary"]
  Recheck -->|Changed or unknown| Hold
```

## Different questions about the same route

| Question | Display and gate |
|---|---|
| Is a candidate discoverable? | Exploratory proposal with input scope. An unknown material or constrained search need not imply no alternatives. No commercial action inferred. |
| Has it been assessed? | Display checked and unassessed dimensions, timestamp, holding reasons and legitimate evidence requests. |
| Is it physically feasible? | Feasibility applies to the current evaluated facts, site, equipment, time, units, logistics, loss and capacity. Commercial merit is independent. |
| Is it legally eligible? | Scope by grade, condition, intended use, leg, activity, jurisdictions, participants, policy and evidence. Qualified review and effective versions where mandatory. |
| Is it available or eligible for negotiation/reservation? | Display available unreserved amount and current supplier/slot windows. Negotiation needs scoped permission. Reserving needs an eligible agreement and atomic allocation. |
| Is it authorized to execute? | Require independent named approvals and server-side current readiness per action. Bind actor, versions, exact commitments, scope and expiry. No UI-only enforcement. |
| Did execution occur or was outcome verified? | Separate planned and attributable reported operation from claim-specific verified physical outcome. Show verification limits and reconciliation state. |

Evaluate direct and transformation-aware routes under the same authority design. Candidate proof must bind source/demand and partner/site revisions, policy and applicable evidence, capability/slot, route/leg, fact time, expiry and candidate digest. The accepted offer and approval must match exact terms. Search pruning, async preview or heuristic scoring can suggest only; an incomplete search cannot claim that no route exists or that a ranked candidate is globally optimal. No uncontrolled multihop pilot dependency.

When quantity, quality, price/tax basis, location/window, capacity, custody, participant identity/grant, evidence expiry, policy or availability changes, mark impacted assessments stale and re-evaluate. Keep earlier prices and reasoning auditable. Price re-quote invalidates commercial acceptance when terms materially change. A changed mandatory non-price condition holds affected new authorization. Existing agreements and reservations retain their governed state until valid cancellation, release or expiry. A fact report may enter a quarantine/review workflow even if earlier authorization is disputed, without letting the reporter approve a new action.

## Buyer and supplier economics

Model separately: purchase price, collection, transport, handling, storage, processing, testing, verification, contingency/rejection, taxes and platform fees. Tag each component estimated, quoted, binding or actual; show owner, quote period, currency, tax basis, unit and revision. Distinguish charge applicable to gross received mass, accepted and usable mass, time or shipment. Attach explicitly accepted loss and yield assumptions. Use Decimal and versioned precision/rounding; unavailable amounts stay unknown, not zero.

Proposed comparison formula for homogeneous comparable lots: expected usable mass = tendered mass × accepted fraction × effective processing yield (choose the stage boundary and avoid double-count). Buyer cost per usable tonne = sum included landed cost / positive usable mass. Net seller proceeds = line revenue minus supplier-borne costs actually included; processor estimate = attributable usable output revenue + admissible by-product revenue minus input costs, approved processing and residue costs. Savings is a difference against a documented comparable baseline, with same grade/use, delivery and landed cost basis and nonzero denominator for percentages. Quote tax review and record liability separately. Record actual measured and verified amounts, cost lines and settlement separately. Do not guarantee hypothetical savings, take funds or assume transaction title.

Make the buyer choose output/use and basis before ranking. Show trade-offs, hard block and missing facts alongside comparable options. Reuse repository route compute, deterministic controls and economic model where they meet this behavior. The [authority audit](BASELINE_AND_AUTHORITY.md) lists missing gates; the launch path is held until addressed.
