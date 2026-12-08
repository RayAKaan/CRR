# Route authority and revalidation

**CP3 · 2026-12-08.** On pinned main `bcd40e1b8b596c4fd6dada43cd3da01d76758fe3`, the route-to-execution chain supports computation, scoped commitments and attributed reports. A single reviewed authority covering current physical, commercial, regulatory, safety and proof requirements is missing. Keep physical dispatch detached. No reachable adapter, worker or external transport/process/payment side effect was found in the tracked runtime and deployment inventory. No deployed system or real shipment was inspected, so this evidence does not establish production-wide dispatch isolation.

## Observed command boundaries

See the [boundary register](authorization_boundaries.csv) for each handler and check. Existing protections have value and should stay in place.

- `compute_routes` reads one tenant-scoped explicit source state and demand and validates units. The direct evaluator uses represented state type, quantity, demand range/status and location, with no direct-rule eligibility pass. Transformation candidates use capability, transformation, timing and represented regulatory inputs. The call can rank candidates and produce deterministic advisory review. It neither locks current availability nor creates approval.
- Opportunity creation applies tenant references, candidate integrity, source/demand version checks, demand status/validity and optional versioned economic context. Its commercial quantity comparison is reviewed at CP4. The OPEN transition uses stored snapshots, lifecycle and expected version without an action-scoped, all-fact reevaluation. Offers enforce Open opportunity, versions, actor/terms scope and validity; agreements preserve accepted terms. These measures establish the evidenced commercial state within their contract. They leave policy, route/proof freshness and independent approval unresolved.
- Reservations check scoped agreement, offer and current state and lock the resource across allocation accounting. Transaction creation locks its governing records and checks the complete active reservation set. Scheduling checks expected version and lifecycle and has a separate dispute-resolution scope. Scheduling does not resolve current material, license, capacity and evidence eligibility across the full route.
- Execution creation locks a scheduled transaction and checks actor participation. Plan and report commands have distinct scopes and versioned operation rules. A plan never proves an event; an attributed report may describe a prior event without granting permission for the next. Physical transformation definition and source transition services do not orchestrate an external processor. No claim verification or physical reconciliation runtime authorizes a subsequent action.

## Recommended decision MD2-D01

Reuse the existing calculation and commercial snapshots. Store a server-controlled, immutable assessment revision for the decisions that need replay, with a narrowly scoped human/organizational approval record where policy requires one. Treat both as evidence the command must validate. The command should independently evaluate the required current facts and produce an attributable authorization outcome for exactly one action and revision. Avoid making a parallel canonical physical-object hierarchy. An alternative is deterministic recomputation on every consequential command with no new independent assessment record; it still needs immutable replay evidence and approval scope. A signed short-lived client-carried snapshot might reduce read load, but still needs server-controlled scope, revocation, dependency consistency and one-time fiscal/allocation enforcement. A trusted server context plus recheck is simpler to review for the managed pilot.

Separate candidate, assessed dimensions, material compatibility, physical feasibility, economics, legal, safety, availability, evidence, current actor entitlements, named commercial approval, named action permission, observed report and independent verified outcome. Every applied mandatory rule uses PASS, FAIL, UNKNOWN or NOT_APPLICABLE with its own applicability/versioned finding. An applicable FAIL or unresolved UNKNOWN blocks that action. NOT_APPLICABLE requires recorded reason, basis and version; advisory input or price has no authority to relax a mandatory requirement. Overall evaluation is a projection of scoped outcomes and fails closed when the relevant outcome is absent.

```mermaid
flowchart TD
    Facts["Pinned route and dependency revisions"] --> Assess["Versioned deterministic findings"]
    Assess --> Choice{"Mandatory checks resolved?"}
    Choice -->|No| Held["Hold with scoped reason and owner"]
    Choice -->|Yes| Review["Obtain named required approvals"]
    Review --> Recheck["Recheck current facts in command transaction"]
    Recheck -->|Changed, failed or unknown| Held
    Recheck -->|Still eligible| Receipt["Authorized internal action and attributable receipt"]
```

The [dependency register](route_decision_dependencies.csv) describes historical bindings, current recheck triggers and when recalculation or reapproval is needed. Include stable route and leg IDs, actor/org, relevant versioned source, demand, transformation, ability, quantities, unit, quality, limits, applicability/reasons, result, policy/evaluator version, fact time and the earliest expiry. Validity is bounded by relevant evidence, rule, permission, equipment and availability windows, not decision creation time alone. A historical receipt retains lineage after revocation and is never offered as fresh permission.

Approvals are server-held, attributed, revocable and actions/quantity/limits/expiry scoped. Supplier release of quantity, buyer commercial acceptance, facility slot or carrier confirmations, compliance review and independent claim findings are separate mandates where required. Check active actor/org and grant revisions; assign approval ownership with conflict and separation-of-duty rules. Critical changes in material terms or scope need fresh approvals before new operation. Pure display translation or an explicitly irrelevant version cannot silently alter contractual terms or force reapproval. Reject client assertions as proof; client identifiers select authorized server records.

Lock current allocation/command aggregate in consistent order, verify dependency versions/freshness and recheck mandatory predicates before commit. Prefer short transactions, a single authorized write, audit and outbox; expensive estimates can run before the final read/recheck. Define a fence for dependencies which cannot be locked together and hold when freshness cannot be proven. Replays may return a historic receipt to a currently entitled actor but cannot consume another allocation or initiate external actions. Process observations into an explicit scoped report/exception review, even when the claimed action's past authorization is in doubt, where evidence policy permits.

## Verification and scope

No new runtime test or behavior change in CP3. Existing tests cover read-only compute, selected regulatory unknown and safety failures, tenant scope, stale references, reservation expiry and planned/reported separation. The [acceptance expansion](route_authority_acceptance.csv) records future defensive checks with distinct outcomes. Until the technical lead approves proof, sequencing and compatibility under MD2-D01, keep FR-13, FR-16, FR-20 and FR-22 launch-blocking. A missing new dispatch authorization capability is a high-priority operational gap. CP3 did not demonstrate remote physical execution, so it does not record a dispatched incident or claim a production safety fix.

Next CP4: audit canonical state and quantity through physical/routing/commercial commands, with exact unit and allocation boundaries. Track narrowly reproducible defects against normative citations separately from proposals that need approvals.
