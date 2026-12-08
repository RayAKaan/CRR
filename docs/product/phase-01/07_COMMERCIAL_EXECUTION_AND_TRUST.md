# Commercial transactions, execution and trust

## Contract for all consequential transitions

Require authenticated actor, scope, command ID, affected object revisions, exact idempotency key, normalized digest, authoritative preconditions and approved evidence references. In one transactional boundary validate and lock the current aggregate, apply only the permitted state change and write attributable audit and outbox. After commit deliver notification, derived recomputation and export asynchronously. Same key and digest replay can return the prior receipt subject to current permission. Changed digest conflicts. On expired/revoked/stale or conflicting inputs preserve prior ledger, return scoped reason and route to owner. Revalidating a command never upgrades a reported claim to verified.

Internal procurement approval, compliance review and named carrier acknowledgement are distinct. All must match the exact required scope if mandated. The prototype may demonstrate controlled simulations using synthetic cases. An approved route and separate operational procedures are required before authorizing actual movement. Reuse observed repository statuses below; product holds are projections and further normative decisions are listed in the handoff.



| Transition | Actor, gate and proof | State or boundary | Failure, audit and recovery |
| --- | --- | --- | --- |
| Opportunity publish/expire/close | Entitled participant/ops within grant; scoped server assessment and unexpired source | DRAFT → OPEN; expiry/cancellation/closure via governed lifecycle | Snapshot scope versions and publish/close reason; reject expired/stale and keep draft or new review |
| Offer submit/respond | Named participant with signatory authority; exact candidate/quote terms, validity and affected parties | DRAFT → OPEN → ACCEPTED/REJECTED/EXPIRED/WITHDRAWN as allowed | Versioned terms and receipt; old versions cannot be accepted; material revisions require new offer/approval |
| Accept agreement or end terms | Authorized participant with exact accepted offer and approvals; exit per conflict and dependency checks | Create ACTIVE immutable snapshot; CANCELLED/EXPIRED/TERMINATED where allowed | Versioned cancel/terminate and reason; do not imply delivery or reprice retroactively |
| Hold, release or expire | Permitted participant; expiry role when required; current source and unreserved quantity; protect active transaction | ACTIVE → RELEASED or EXPIRED under current rules | Atomic balance and audit event; stale/excess denies without consuming allocation |
| Create and schedule transaction | Named actors; exact full reservation set and immutable agreement; reviewed scope and conditional authorities | AGREED → SCHEDULED; DISPUTED or CANCELLED per guarded transitions | Idempotent outbox/audit and version check; revalidate planned action; no physical truth from financial state |
| Plan execution and milestones | Authorized participant/carrier role; scheduled transaction plus approved R4 operating scope; underlying eligibility current | PLANNED execution with immutable planned operations | Versioned schedule/preconditions, authority receipt; invalid action held; preserve prior history |
| Record pickup, shipment, receipt, processing, output, delivery or acceptance | Assigned actor with operation scope; permitted collection or separate review path for contested reports | REPORTED linked to exact plan; first accepted report moves execution along existing lifecycle | Attributable occurrence time, unit, quantity and role; record repeated or disputed report separately from authorization to move |
| Exception and correction | Authorized reporter and reasoned resolver; reference original record and preserve actual time | Execution EXCEPTION and resolution; new compensating correction/history record | Keep original quantity/time; independent re-review of affected claim; no silent rewrite |
| Close or cancel execution | Mandated actor; existing state and terminal guards; unresolved mandatory exceptions handled for finalization | CLOSED/CANCELLED according to existing execution boundary | Operational closure receipt; no auto-verification or settlement; preserve independent claims and reconciliation |
| Independent verification and reconciliation | Assigned independent reviewer and authorized reconciliation actor; exact required exhibits, evidence policy and scope | Claim determination per slice; approved variance/closure, separate from execution state | Planned verification runtime; versioned result and supersession, hold conflicting or unsupported areas |


## Separate lifecycle views

```mermaid
stateDiagram-v2
  [*] --> OfferDraft
  OfferDraft --> OfferOpen: Submit version
  OfferOpen --> OfferAccepted: Authorized acceptance
  OfferOpen --> OfferEnded: Reject, expire or withdraw
  OfferAccepted --> AgreementActive: Immutable snapshot
  AgreementActive --> TransactionAgreed: Complete eligible allocations
  TransactionAgreed --> TransactionScheduled: Approved scheduling
```

```mermaid
stateDiagram-v2
  [*] --> Active: Atomic hold
  Active --> Released: Authorized release
  Active --> Expired: Exact expiry boundary
  Released --> [*]
  Expired --> [*]
```

```mermaid
flowchart TD
  Plan["Planned operation"] --> Report["Attributed report"]
  Report --> Exception["Exception or correction"]
  Exception --> Reconcile["Compare selected facts"]
  Report --> Reconcile
  Reconcile --> Decision["Independent claim review"]
  Decision --> Close["Separate operational and verified outcomes"]
```

Execution statuses observed in the domain are PLANNED, IN_PROGRESS, EXCEPTION, CLOSED and CANCELLED. Repository lifecycle guards remain authoritative. Product concepts like pickup acknowledged, shipment delayed and observed discrepancy are displayed from operation/exception facts, separate from transaction status. A reservation is an allocation only. A delayed shipment can require an updated scheduling approval and continued reporting of actual facts. If a load is partially accepted, preserve tendered, measured, accepted, rejected and unresolved amounts and separate authorizations for a return or residue. Use a fresh approved disposition for rejected material. Expected yield is not processed output.

## Evidence and claim lifecycle

```mermaid
flowchart TD
  Receive["Accept attributable exhibit into quarantine"] --> Admit["Validate safety, origin and scope"]
  Admit -->|Rejected or duplicate| Resolve["Review, link or replace"]
  Admit -->|Admitted| Claim["Associate to named claim version"]
  Claim --> Verify["Independent claim review"]
  Verify -->|Missing or conflicting| Resolve
  Verify --> Outcome["Verified, partial, rejected or unresolved"]
  Outcome -->|Correction| Claim
```

Quarantine first. Deduplicate by digest plus tenant/source and claim binding, rather than sharing private artifacts. A digest establishes byte integrity; it does not confirm truth, authority or applicability. Store opaque ref, uploader and original publisher, capture method and time, source site, classification, version and restricted entitlement. Never use a hash as evidence of ownership/custody. Review scope by claim/version, lot, date and action. Distinguish independently verified measured amount from the unverified remainder, and distinguish authenticity from accuracy of its contents. For conflict show two attributed assertions and required resolution. Only an entitled distinct reviewer records the scoped result with policy/exhibit references. Append corrections and re-evaluate affected future approvals. Retention per reviewed policy class and jurisdiction, with holds and audit of authorized disposition. Never overwrite original authority records.

## Evidence types

| Type | Origin | Required metadata | Target claim and verification | Access | Retention and expiry |
| --- | --- | --- | --- | --- | --- |
| PHOTO | Operator or supplier captured image | Capture time, reporter, subject lot, original hash, permitted geolocation and method | Condition/identity claim; assess what image can show, no definitive composition | Assigned QA or verifier; redact geotag | Per scoped policy; expiry if grade/state changes |
| SPEC | Manufacturer or authorized submitter | Issuer, revision, material/lot applicability, issuing date and standard | Declared spec; verify issuer and scope, compare actual test independently | Authorized procurement, QA and verifier | Effective revision, expiry or supersession |
| LAB | Qualified lab signatory | Sample ID and custody, method revision, measured value/unit, uncertainty, limits, original signature | Specific measured-property claim; check lab authorization, sample linkage and test context | Assigned QA/verifier; participant sees permitted result | Use policy-defined effective window, expiration or new batch |
| WEIGH | Weighbridge operator and reporter | Ticket, scale/site reference, timestamp, gross, tare, net, unit and calibration reference | Mass claim; check gross-tare, matching lot and calibrated operation scope | Scoped ops/carrier recipient with limited fields, QA/verifier | Expiry by measurement applicability, retain per qualified direction |
| TRANSPORT | Carrier or issuer evidence | Carrier, vehicle, leg, custody parties, timestamps and reference | Assignment and custody claim; check event/time and approved role | Assigned carrier, scoped custodian, verifier; suppress price | Route/validity window, official retention rule if applicable |
| DELIVERY | Authorized receiver and carrier | Receipt ID, operation and lot, received quantity, time, signer and exceptions | Reported receipt or accepted slice; reconcile countersign and interval | Assigned buyer/carrier and independent reviewer | Receipt doesn't expire retrospectively; corrections tracked |
| INSPECTION | Named inspector | Scope, place/time, method, sample/lot, result, reviewer status | Specific observed condition or accepted quantity; evidence conflict escalated | Assignment, QA, permitted participants | Policy interval or outdated lot/state |
| CERT | Named issuer | Type, issuer, credential ID, subject/site/role/use, dates and effective proof | Qualification for scoped activity; check issuer, version/applicability and expiry | Compliance; others see allowed status only | Expires/revokes independently of storing original |
| COMMERCIAL | Signatory or enterprise importer | Parties, contract version, equivalent authorized signature, currency/quantities and scope | Terms, invoicing or payment assertion; distinct from custody/delivery | Named finance/commercial scopes; no cross-tenant pricing by default | Contract/qualified accounting retention schedule |
| REGULATORY | Competent issuer or qualified reviewer | Jurisdiction, activity, rule/permit effective version, issuer, expiry and review receipt | Regulatory applicability evidence; qualified authority and effective scope review | Compliance or legally granted auditor; restricted copies | Expiry/repeal or change impacts future authorization |
| PROCESS | Facility acting steward | Batch/line, input/output/lot, quantity/method, observed time, residuals and loss | Process or output observation; independent reconciliation checks mass and method | Scoped processor, QA and reviewer | Batch and rules apply; retain corrections |
| OTHER | Permitted claim submitter | Type, issuer, date, subject/version, provenance and proposed use | Require approved evidence policy or mark unsupported | Secured assigned reviewer only | Reviewed schedule, default no automatic purging under hold |

Every row inherits attributable corrections, principle of minimum access, conflicting-evidence handling and lawful retention review. A label for commercial receipt, sample or custody does not authorize physical movement.
