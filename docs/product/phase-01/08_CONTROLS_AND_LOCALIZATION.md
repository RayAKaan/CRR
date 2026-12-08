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



The [role permission matrix](role_permission_matrix.csv) is the object-level source for pilot permissions. Processing facility and capacity stewardship uses WF-10–WF-12. Carrier capability, equipment and permit submission use WF-21. A carrier steward can hold a separate authorized processing role for the same organization. An assignment grants only the named leg and operation rights.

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
