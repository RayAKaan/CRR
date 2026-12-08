# Commercial, execution and economic integrity

**CP5 · 2026-12-08.** Evidence in [repository baseline](REPOSITORY_AND_SPECIFICATION_BASELINE.md), [command authority](ROUTE_AUTHORITY.md), [canonical review](CANONICAL_INTEGRITY.md) and [transition register](commercial_execution_review.csv). Assess current commitments and records only. The assessed runtime has no live dispatch integration, financial custody, qualified legal approval or independent verification.

## Commercial workflow

Opportunity, Offer, Agreement, Reservation and Transaction have distinct persisted identities and lifecycles. Opening an opportunity and accepting created terms are separate decisions. Offer creation checks current scoped Opportunity version, Open status, quantity, compatible term windows and party roles. A proposal cannot infer legal eligibility. The accepted-offer path requires a recipient-attributed accepted event. Agreement copies that exact accepted snapshot, including quantity and unit, price/currency, timing and delivery terms, acceptance attribution and underlying revisions under the current contract. Transaction builds from the accepted snapshot plus all active reservations, checks snapshot consistency, and has its own guarded schedule, dispute, resolve and cancel transitions. Cancellation coordinates reservation state changes in the same SQL transaction. Keep expiry, release and dispute states observable. A held or agreed quantity is not proof of custody or delivery.

The actual local permissions and tested version guards are meaningful. Three cross-cutting issues remain: action-specific revalidation and named independent authority (CP3), Decimal arithmetic and mixed-unit consistency (CP4), and database isolation, hardened replay and outbox delivery (CP7). Commercial writes generally record events in their database transaction; receipt replay and worker effects are different claims. For immutable agreement replay verify exact accepted terms and invoice basis each time, beyond current tenant-local paths. During CP6 examine delegates and privileged actor semantics; do not let a role flag grant broader cross-tenant read or change controls.

```mermaid
flowchart TD
    Opportunity["Scoped opportunity"] --> Offer["Versioned offer and recipient acceptance"]
    Offer --> Agreement["Immutable agreement snapshot"]
    Agreement --> Alloc["Active reservation set"]
    Alloc --> Transaction["Commercial transaction lifecycle"]
    Transaction --> Plan["Separate execution and operation records"]
    Plan --> Claim["Attributable claims and separately verified outcomes"]
```

## Execution, disputes and corrections

The execution domain supports PLANNED, IN_PROGRESS, EXCEPTION, CLOSED and CANCELLED. Planned operations store planned time; reports require a previous planned operation, attributed actor, observed time and server-created time. It stores the actor's measured values using the execution unit/registry when quantity is present. Preserve scope and versions when linking operation, correction and exception records. Corrections append a record referencing an earlier report with reasons. Exception resolution is a named record, and execution close requires applicable operational prerequisites. No independent physical claim state or laboratory/evidence linkage is established by either closure or a hash.

Partial pickup, delivery and quality rejection can be represented only in part using operation measurements and exceptions. Current runtime does not allocate independently verified accepted, rejected and unresolved slices or model authoritative rework/return, conflict/excess, income/downstream liability or measured transformation loss. Issue type and reported mass do not grant a recovery operation. Future workflow should keep requested, planned, observed, accepted, rejected, returned, unresolved and independently verified amounts and timestamps in explicit compatible dimensions. Permit scoped competing evidence to remain unresolved. Disputed mass may need an attributable review and fresh authorization for any consequential action. Never replace an original report to make the totals balance.

## Delivered economics

The existing generic economic model accepts versioned, labelled, sourced VALUE and COST components by SUPPLIER, PROCESSOR, BUYER, LOGISTICS or NETWORK perspective, with one currency, active window, calculation version and explicit rounding. The evaluator returns value, cost and net per perspective. A label can carry freight, handling, storage, testing, verification, taxes, fees and other estimated component amounts. No quote, actual invoice, risk model, SAR-specific rate, stage-specific yield/acceptance calculation or settlement/independent verification is implied by the label.

Future contract needs line ID, actor/payee/payor, incurred/quote/binding/actual/verified classification, no hidden duplication, currency, permission, source and validity with explicit unit/dimension, tax/fee basis and rounding version. Sum only buyer-liable and eligible amounts for delivered cost. For a comparable lane, use exact reported tendered quantity and evidenced accepted fraction × processing yield for expected usable mass, on a single stated stage basis. Show delivered cost per usable eligible quantity only for a positive denominator. Compare buyer options on compatible specification, fill and delivered basis. Payable supplier proceeds use accepted binding line terms minus eligible supplier-borne amounts. Keep measures by perspective and incurred versus settled moment; allocation of rejection, loss, return and taxes needs contract/policy proof. Quote uncertainty stays visible. Report actual realization separately, after binding documented cost and measured physical outcome. No assumed rates, prices, yields or performance.

## Evidence and next checkpoint

Reviewed handler and domain transitions from opportunities, offers, agreements, reservation and transaction modules through execution and its operation records. Named existing sample tests include accepted snapshot, dispute/cancel with allocations, duplicate/replay, planned/reported separation and operational closing. Pure economics tests prove scoped existing arithmetic examples only. This checkpoint ran no new runtime tests because code was untouched. Linked sources and register references were validated. Next CP6 audits tenant/object/field boundaries, independent evidence, correction and reconciliation. Keep live operations gated.
