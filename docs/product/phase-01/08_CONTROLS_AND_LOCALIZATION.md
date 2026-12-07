# Security, permissions, Saudi localization and readiness

## Access model

R read, C create or submit, U update permitted draft/governed transition, A approve, J reject or deny, V verify, E export, Rv revoke. Missing action is denied. Every permission intersects identity, active membership, precise tenant/object/field scope, purpose, expiry and required signatory/independent role. Role strings and visible UI aren't sufficient. Rights to create or approve reports are distinct. Apply access to records, projections, dropdowns, exports, notifications, event jobs, caches and artifact downloads. Deny untrusted mixed-tenant input; tenant switch invalidates old query results and in-flight UI updates. Protected objects are undiscoverable to unentitled participants. Record privileged reads, writes, export attempts, reviewer conflict, revocations and role grants. Use short-lived download authorization plus server-side scope check at retrieval.

Initial identities can be invited manually, with independently reviewed organization identity, grant approvals and termination. Recovery cannot self-grant scopes. Revoke session and refresh support when permission expires; use time-bound read-only auditor scopes and separate export authorization. Sensitive photos and records stay quarantined until scanning/admissibility and entitled users; isolate signing keys, rate limit, audit exceptions and use least privilege. Logs redact raw payloads and secrets. No file upload directly invokes external AI.

```mermaid
flowchart TD
  User["User, operator or partner"] --> Gateway["Authenticate and resolve tenant"]
  Gateway --> Grant["Check action, object and field grants"]
  Grant --> Core["Tenant-scoped domain command or read"]
  Grant --> Evidence["Protected exhibit and claim access"]
  Core --> Event["Permissioned outbox"]
  Event --> Worker["Recheck recipient scope before delivery"]
  Core --> AI["Optional task adapter with approved redaction"]
```



| Object | Primary roles and capabilities | Restricted additional roles | Conditions and limiting authority |
| --- | --- | --- | --- |
| Organization business proof | ADM:RCU | CMP:R; AUD:RE | Review required for qualification; ordinary members see permitted status only; no buyer/supplier cross-org raw copy |
| Membership/roles and service credentials | ADM:RCURv | INT:R; AUD:RE | Request cannot approve own privileged elevation; revocation invalidates sessions, queue and pending artifact urls |
| Resource identity/state and stock | SUP:RCU; OPS:RCU | BUY:R; PRO:R; VER:R; CMP:R | Tenant owner or explicit delegated draft and transition authority; buyer/proc see projection only; no direct mutation of prior state |
| Demand and quality criteria | BUY:RCU; OPS:RCU | SUP:R; PRO:R; FIN:R; CMP:R | Sharing is a grant; restrict budget and precise locations |
| Facility/transform and slot | PRO:RCU; LOG:RCU | CMP:RAJ; BUY:R; OPS:R | Only within mandate. Approval not a slot allocation; carrier declaration separate |
| Private route and opportunity | SUP:R; BUY:R; PRO:R; OPS:RC | CMP:RAJ; FIN:R | Preview may be shared only to named counterparties; server confirmation required to promote |
| Price and assumption detail | SUP:RCU; BUY:RCU; PRO:RCU; FIN:RAJ | OPS:R; AUD:RE | Only authorized scope per commercial line; no defaults for drivers, unverifiable exporter |
| Offer | SUP:RCAJ; BUY:RCAJ; PRO:RCAJ | FIN:RAJ; OPS:R | Exact version, signatory and amount limit; pass role-specific approval, independent price exposure |
| Agreement | SUP:RAJ; BUY:RAJ; PRO:RAJ; FIN:RAJ | OPS:R; AUD:RE | Mandated actor plus buyer procurement approval where applicable; immutable after acceptance |
| Reservation and capacity holds | SUP:RCJ; BUY:RCJ; PRO:RCJ | OPS:R | Scope plus active agreement and server authority; expiry actor/service separately granted; atomic exact allocation |
| Transaction | SUP:RCAJ; BUY:RCAJ; FIN:RAJ | OPS:R; PRO:R | Named parties, exact allocations, valid authority and version; managed approval never implicit |
| Carrier assignment and schedule | LOG:RAJ; OPS:RCU | SUP:R; BUY:R; PRO:R; CMP:RAJ | Only named leg and qualified appointments; exact authority and expired-credential check |
| Execution plan and report | LOG:RC; PRO:RC; SUP:RC; BUY:RC; OPS:RC | VER:R; CMP:R | Only assigned operation, precise fields, no write to independent claim verification |
| Exceptions and corrections | LOG:RC; PRO:RC; SUP:RC; BUY:RC; OPS:RC | VER:R; CMP:RAJ; FIN:RAJ | Submitter cannot silently mutate earlier report; approve resolution only within delegated class |
| Evidence/upload version | SUP:RC; BUY:RC; PRO:RC; LOG:RC; LAB:RC; OPS:RC | VER:R; CMP:R; AUD:RE | Per claim and evidence confidentiality; fetch only after entitlements and quarantine release |
| Verification determinations | VER:RCVJ | LAB:R; CMP:R; OPS:R; AUD:RE; BUY:R; SUP:R | Separation of duties, no self-verification; recipient sees only authorized outcome subset |
| Reconciliation and settlement evidence | OPS:RC; FIN:RCAJ; VER:RV | SUP:R; BUY:R; PRO:R; AUD:RE | Scoped balance and money facts; no payment custody; exports identity and price separately authorized |
| Readiness/legal policy | CMP:RCAJ | OPS:R; VER:R; AUD:RE | Qualified assessor for applicable class and version; no waiver of mandatory unknown |
| Notification and audit/export | ADM:RCAJ; AUD:RE; INT:RE | OPS:R; FIN:RE; CMP:RE | Actor sees permitted events of context; privileged read/export audit and lawful basis |


## Regulatory readiness and graceful holds

R0 representable, R1 discoverable, R2 assessable, R3 routable, R4 operational per approved scope and specific action, R5 commercially validated through paid verified repeat evidence. These product labels are projections, separate from protocol conformance and permission. Store exact lot/grade, condition, intended application, transformation, site/leg/jurisdiction, authorized participants/roles, activity and required proof versions. Qualification never labels an entire sector operational.

Missing rules, provisional classification, expired permits, missing proof, legal-review pause and restricted activity each get a scoped reason and owner. Missing mandatory context blocks the affected progression, up to operational authorization. Known prohibited activity is held and escalated without a pricing override. Qualification updates re-evaluate impacted work and retain history of the prior decision. No user text claims general legal or Sharia compliance. Saudi-specific classification, waste/by-product obligations, licenses, transport, privacy/retention, taxes, e-invoicing, assurance and legal responsibility remain counsel or competent-authority dependencies. See [Phase 0 regulatory questions](../../research/phase-00/regulatory_question_register.csv).

## Locale and accessibility

- Store canonical machine IDs, decimal strings and normalized unit/dimension separately from display. SAR shown with explicit ISO currency context and locale-appropriate format; support kg and t without altering precision or basis. Parse Arabic-Indic and Western digits through round-trip exact parser; ambiguous grouping or decimal markers ask for confirmation. Preserve precision for accepted terms.
- Use Arabic-first or English preference at user level, locale-aware numerals and text direction, and RTL/LTR isolation for embedded IDs, ISO timestamps, units, phone numbers, prices and version tokens. Show Saudi local scheduling in Asia/Riyadh with explicit zone and preserve UTC and original timezone. Do not silently convert calendar for contractual dates.
- Mirror navigation and layout in RTL, retain semantic ordering of approval warnings, and use keyboard focus, labelled controls, contrast, text status and screen-reader announcements. Allow reflow at 320 CSS pixels, logical focus order and usable large targets. Conformance target WCAG 2.2 AA for pilot screens; no conformance claim until tested.
- Retain original input, approved Arabic/English wording, provenance and reviewed translation version. Normalize Arabic letter variants, tatweel and Arabic/Western digits in a derived search index; preserve original bytes and exact identifiers. Search approved transliterations as aliases without equating grades. Draft glossary includes بولي إيثيلين عالي الكثافة (HDPE), درجة المادة (material grade), إثبات التسليم (proof of delivery) and وزن صافٍ (net weight). Validate with a Saudi industrial practitioner and qualified translator. Mixed Arabic-English grade/standards require human review for consequential interpretation.
- Bilingual notification templates preserve exact route/approval terms and neutral security copy. Original signed documents remain authoritative; proposal to support bilingual commercial text and invoice references does not establish certified invoice issuance. Verify applicable ZATCA obligations and invoice language with qualified finance/counsel before integration.

References [W3C Arabic & Persian Layout Requirements](https://www.w3.org/TR/alreq/), [WCAG 2.2](https://www.w3.org/TR/WCAG22/) and [ZATCA e-invoicing guidance](https://www.zatca.gov.sa/en/E-Invoicing/Introduction/FAQ/Pages/default.aspx).
