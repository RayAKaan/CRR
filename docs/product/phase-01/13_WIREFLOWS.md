# Navigation, authority and operational wireflows

Diagrams are projections of product and known repository boundaries. Diagrams for information architecture, resource intake/Jev, deterministic evaluation, commercial/reservation, evidence/verification, logical data and trust, and MVP dependencies live with their governing specifications. Execution animation below is a simplified subset; exact current domain transition rules and reasons govern eligibility. A role label or a line on a diagram does not establish permission.

## Organization and stakeholder authority

```mermaid
flowchart TD
  Org["Organization"] --> Member["Membership and active context"]
  Member --> Grant["Object and role grants"]
  Grant -->|May hold several| Commercial["Supplier, buyer or processor"]
  Grant -->|Assignment| Ops["Carrier or operator"]
  Grant -->|Independent claim scope| Verify["Lab result or verifier"]
  Commercial -->|Finance approval where required| Commit["Named authority"]
  Ops -->|Records observations| Verify
```

## Supplier journey from lot to repeat

```mermaid
flowchart TD
  Draft["Private lot draft"] --> QA["Material and scope qualification"]
  QA -->|Missing facts| Draft
  QA --> Share["Permitted discovery"]
  Share --> Offer["Compare proceeds and terms"]
  Offer --> Hold["Reserve and approve"]
  Hold --> Move["Authorized pickup and receipt"]
  Move -->|Conflict| Correct["Escalate or correct"]
  Move --> Repeat["Review verified outcome and create fresh draft"]
```

## Buyer journey and quality decision

```mermaid
flowchart TD
  Need["Versioned demand and tolerances"] --> Search["Compare qualified supply"]
  Search --> Buy["Procurement approval"]
  Buy --> Status["Track approved delivery"]
  Status --> Inspect["Record incoming inspection"]
  Inspect -->|Partial or rejected| Case["Document discrepancy"]
  Inspect -->|Accepted claim| Review["Independent review"]
  Case --> Review
```

## Processor operation and material balance

```mermaid
flowchart TD
  Spec["Declared input and output spec"] --> Slot["Confirm applicable capacity"]
  Slot -->|No current availability| Hold["Hold or offer different window"]
  Slot -->|Qualified| Confirm["Reserve and authorize slot"]
  Confirm --> Actual["Report observed input and outputs"]
  Actual --> Balance["Reconcile products, residue and loss"]
  Balance -->|Variance| Hold
  Balance -->|Reviewed facts| Proof["Verify scoped outcome"]
```

## Managed operator escalation

```mermaid
flowchart TD
  Queue["Assigned operator case"] --> Facts["Collect scoped missing facts"]
  Facts -->|Needs policy decision| Counsel["Qualified compliance or legal review"]
  Facts -->|Needs commercial decision| Party["Named authorized approver"]
  Facts -->|Needs proof| Verifier["Independent verifier"]
  Counsel --> Queue
  Party --> Queue
  Verifier --> Queue
```

## Readiness and authorization lifecycle

```mermaid
flowchart TD
  R0["R0 representable"] --> R1["R1 discoverable"]
  R1 --> R2["R2 assessable"]
  R2 --> R3["R3 routable"]
  R3 --> Check["Gate C, scope and current facts"]
  Check -->|Missing or expired| Hold["Hold relevant action with reason"]
  Check -->|Qualified| R4["R4 operational per action"]
  R4 -->|Revalidated command| Issue["Authorize specific action"]
  R4 -->|Fact or rule changes| Hold
  Issue --> Repeat["Eligible paid verified repeats"]
  Repeat --> R5["R5 commercially validated"]
```

## Multi-industry knowledge retrieval

```mermaid
flowchart TD
  Scope["Grade, condition, use, site and activity"] --> Filter["Indexed version and scope filter"]
  Filter --> Material["Applicable grade, properties and units"]
  Filter --> Process["Applicable capability and transformation"]
  Filter --> Policy["Effective rules and evidence"]
  Material --> Eval["Per-leg deterministic evaluation"]
  Process --> Eval
  Policy --> Eval
  Eval -->|Missing mandatory record| Hold["Record unknown and prevent action"]
```

## Physical execution state boundary

```mermaid
stateDiagram-v2
  [*] --> Planned: Scheduled transaction and scoped authority
  Planned --> InProgress: Accepted attributed report
  Planned --> Cancelled: Governed cancellation
  InProgress --> Exception: Reported issue
  Exception --> InProgress: Resolved and reviewed
  InProgress --> Closed: Governed closure
  Closed --> [*]
  Cancelled --> [*]
```
