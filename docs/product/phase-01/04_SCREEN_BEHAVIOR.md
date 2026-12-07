# Screen behavior

The [screen inventory](screen_inventory.csv) is the screen-by-screen contract and the [workflow register](workflow_inventory.csv) gives object scope, fields, action prerequisites and validation. Hidden buttons are never an authorization control. A confirmation sheet is required before a binding agreement, dispatch authorization, reserve/release, verification decision, grant/revocation, private publication or export. It gives affected scope, versions, quantity or amount, authority, commitment effect and expiry. Require explicit confirmation. Successful returns show audit/receipt reference and accessible next step. Preserve focus and field input after errors.

**Inherited state contract for each screen.** Loading presents a concise labelled state and disables writes while the relevant version is unknown. Empty distinguishes no data from unauthorized disclosure, gives a safe next action. Partial renders only entitled, supported data and explicitly marks missing facts and the affected action. Error uses safe field-level or reason text, focus management and next steps; ambiguous network failures attempt receipt lookup using the original idempotency key before any retry. Stale shows last-known time, blocks affected commands and requests refresh/diff and renewed approval as needed. Offline means read-only permitted cache and unsubmitted scoped drafts; no server acceptance claim. Success is shown only after confirmed authoritative receipt, or labelled computation complete for discovery. Public screens use no protected cache. Arabic, accessibility, keyboard, direction and mobile/desktop behavior apply to every row. See [localization and controls](08_CONTROLS_AND_LOCALIZATION.md).

## Example wireflow

```mermaid
flowchart TD
  Draft["Lot editor"] --> Qualify["Qualification review"]
  Qualify -->|Missing required fact| Draft
  Qualify -->|Eligible for discovery| Match["Bounded search"]
  Match --> Compare["Compare basis and holds"]
  Compare -->|Scope expires| Qualify
  Compare -->|Commercially eligible| Terms["Offer and approval"]
  Terms -->|Exact current version| Hold["Allocation review"]
  Hold -->|Authoritative recheck| Plan["Approved scheduling"]
```

**Comparator wireframe.** Header shows case, unit and freshness. Each option row shows gross and usable quantities, delivered cost, unresolved checks and verification scope. Expand component assumptions and source access. Next action opens the eligible offer version. On mobile use one option card at a time with a sticky compare selection and labelled status, and preserve navigation position.

| Screen | Purpose | Primary action | Boundary or recovery |
| --- | --- | --- | --- |
| SC-01 | Public scope | Read product fit and fee explanation | No private figures or listings in zero-state |
| SC-02 | Organization onboarding | Submit verified legal identity evidence for review | Wrong or duplicate legal ID offers review with no other organization details |
| SC-03 | Access and context | Review active organization and edit scoped membership | Stale or revoked grant invalidates current context |
| SC-04 | Lot intake | Save draft or submit complete lot qualifications | Missing grade, atypical field or stale state leaves draft eligible for safe edits only |
| SC-05 | Evidence intake | Submit attributable exhibit to quarantine | Unsafe or failed upload never becomes admissible |
| SC-06 | Visibility | Preview and issue scoped grant | Expired grant hides associated share and preserves audit history |
| SC-07 | Demand intake | Submit grade requirements and tolerances | Conflicting limits cannot activate demand |
| SC-08 | Facility and transformation | Register line/capability and output specification | Unknown license or unbalanced yields issues a hold |
| SC-09 | Capacity | Confirm time-bounded capacity | Revoked or overlapping quote triggers conflict review |
| SC-10 | Readiness review | Review applicable requirement or escalate | Unknown mandatory stays on hold with owner and expiry |
| SC-11 | Search and discovery | Run bounded discovery from entitled context | Empty or partial search shows scoped coverage and timeout |
| SC-12 | Compare economics | Compare on usable-grade and delivered-cost basis | Missing or stale quote excluded from like-for-like rank; customer sees reason |
| SC-13 | Opportunity | Open eligible case or request missing details | Stale version disables commitment; authority remains server side |
| SC-14 | Offer desk | Propose, reject or negotiate exact-terms version | Changed material terms invalidate earlier decision |
| SC-15 | Agreement and approvals | Approve or accept only exact reviewed version | Over approval limit routes to authorized finance or buyer |
| SC-16 | Reservation | Reserve exact quantity with expiry | Overbook and window expiry return current safe balance |
| SC-17 | Transaction | Review explicit authorization and schedule | Incomplete allocation or route readiness denies commercial/physical action as applicable |
| SC-18 | Carrier and plan | Confirm allowed vehicle/leg and approved schedule | Wrong license, expired slot or authority holds; do not send dispatch |
| SC-19 | Physical report | Record occurrence and measured amounts | Conflict or rejection opens exception; missing receipt is pending |
| SC-20 | Exception and dispute | Report, escalate or resolve case conflict | Inconsistent measurements remain unresolved with originals visible |
| SC-21 | Claim review | Review claim-specific evidence and apply outcome | Conflict, self-review or withdrawn mandate stops review |
| SC-22 | Reconciliation | Reconcile quantities and allowance or open discrepancy | Cannot balance missing outputs by filling defaults |
| SC-23 | Repeat sourcing | Copy commercial or resource context into a fresh draft | Expired license, evidence or quote never inherits approval |
| SC-24 | Reports and integrations | Review export scope or service identity settings | Missing authorization does not reveal case or artifact existence |
| SC-25 | Operator queue | Claim assigned task and route escalation | Owner transfer with version mismatch prompts queue refresh |
| SC-26 | Inbox and preferences | Open redacted event and preference settings | Scope removed or duplicate event hides sensitive payload and retains audit |
