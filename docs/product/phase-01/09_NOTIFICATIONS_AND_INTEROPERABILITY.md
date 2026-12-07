# Notifications and enterprise interoperability

Tie each trigger to committed outbox events or explicit authorized assignments. Use stable composite deduplication (event, recipient, channel, version) and preference lookup at delivery. Group ordinary progress, support a quiet period for optional reminders, and prioritize high-severity safety/security workflows through reviewed policies. Dispatch checks active recipient authorization each time. External alerts, if later approved, link to a redacted in-app authenticated record, with no sensitive attachments, precise locations or amounts. Audit event, template version, locale, channel and disposition. Retry transient failure with bounded backoff, escalate expired critical reminders to an assigned operator, and preserve authoritative state. This directive sends no customer communications.



| Event | Trigger | Recipients by scope | Priority | Channel proposal | Disclosure rule |
| --- | --- | --- | --- | --- | --- |
| Organization onboarding | Review changed or more proof needed | ADM, request owner | Normal | Inbox; opted-in safe email | Organization case ID and generic action |
| Resource qualification | Decided or input invalid | SUP, assigned OPS | Normal | Inbox | Lot alias, severity and action, no private properties |
| Missing information | First request or changed scope | Owner or authorized submitter | Normal | Inbox with reminder | Mask reasons about inaccessible parties |
| Opportunity | New entitled viable candidate | SUP/BUY by preference | Low | Digest or inbox | Redacted option teaser, no counterpart quote |
| Offer | New exact version or expiry | Named signatories and FIN per grant | Normal | Inbox | Version reference, no amount externally |
| Agreement | Accepted, changed validity or termination | Named approved actors | High | Inbox, safe external alert when approved | Generic binding status only off-platform |
| Approval request | Scoped action assigned | Named delegated approver | High | Inbox and safe opt-in reminder | No excess policy or price metadata |
| Reservation expiry | Configured lead time or expiry confirmed | Party and assigned OPS | High | Inbox, safe alert | Affected case alias and expiry, don't imply stock release before authority |
| Transaction change | Authorized create, cancel or hold | Authorized counterpart roles | High | Inbox | Scope, version, no private price in external message |
| Scheduling | New appointment or permitted change | Assigned carrier and entitled host | High | Inbox; approved operational channel | Time/site only to assignment scope |
| Shipment progress | Meaningful pickup or delivery milestone | Entitled case actors | Normal | Inbox consolidated | No precise vehicle/driver location outside operational grant |
| Delay | Missed window or changed ETA | Assigned dispatch/site/ops | High | Inbox and approved pager channel | Scoped leg and owner; no raw telemetry |
| Operational exception | Damage, failed pickup or partial reject | Ops, relevant carrier, parties | High | Inbox and qualified escalation | Reason class only; retain sensitive report in app |
| Evidence request | Specific required claim artifact missing | Assigned holder/reviewer | Normal | Inbox | No attachments externally |
| Verification result | New exact review outcome or correction | Entitled claim participants | High | Inbox | Display scope and unresolved remainder; no certification implication |
| Dispute | Opened, reassigned or due | Mandated owners and reviewers | High | Inbox and approved escalation | Generic due date and alias, no sensitive details |
| Regulatory change | Scoped effective rule/permit update | CMP and affected owner | High | Inbox and operational hold | No unlawful disclosure or unreviewed legal interpretation |
| Security event | Grant changed, anomalous access or suspected breach | Security owner and affected user per policy | Critical | Independent approved/security channel | No secret, impersonator or raw partner details |
## Integration contract

| Integration | Purpose and fields | Data ownership | Mapping/authority and reconciliation |
| --- | --- | --- | --- |
| ERP | Lots, partners, agreed terms and external ledger refs | Supplier/buyer system of record for tagged origin only | Tenant service account, signed batch; exact per-row attrs; approve before publishing |
| Procurement | Requirements, offers, purchase approval refs | Buyer is purchasing authority; approval maps exact revision | Scoped order read/export, asynchronous sync; reject stale or unmatched item |
| Warehouse | Stock declarations, location, movements | Warehouse observed counts are claims with time/context | Entitled site-only handler; reconcile quantities before canonical transitions |
| Manufacturing | Line capability, schedule, input/output actuals | Named facility approves capability; machine readings evidence | External batch/lot IDs; dimensions and order; never infer booked slot |
| LIMS | Sample, method, result and signer | Laboratory authoritative for signed measurement scope | Sample/custody and test versions; link evidence, don't auto-verify grade |
| Logistics | Assignment, approved schedule and observed events | Carrier owns permitted operational source | Assigned leg + permission update, timestamps and custody roles |
| Sensor/weighbridge | Observed values, units/site, calibration and method | Device record evidence, reviewed independently | Device identity, clock, dedup and tenant-scoped event receipt |
| Identity provider | Org membership assertions and revocation | Org delegates under approved policy | SSO later; map attributes to least privilege, short-lived grants |
| Accounting | Invoice, tax, currency and cost references | Finance owns applicability/official invoice record | Export approved fields only; fee and record kept separate from verified delivery |
| Government | Authorized permits/status references where available | Issuing authority, designated route and legal basis | No assumed API or partnership; manual scoped reference until validated |

Each adapter is deferred until commercial need, verified interface documentation and confirmed connection rights. Authenticate through dedicated revocable per-tenant service identity, possibly signed webhooks or approved enterprise identity later. Version schemas and mapping, log external ID/revision and receipt, enforce replay/idempotency and permission at ingest, write and export. Preview bulk import and reconcile row-level errors. Use monitored retries and dead-letter review; conflicts between source and CRR are resolved by the fact owner. No untrusted feed authorizes decisions, custody or silently overwrites an observed fact. Maintain data ownership and permitted use. Pilot manual verified references and controlled CSV imports if justified. No implied third-party relationship.
