# Programme Phase 3 engineering contracts

The [checkpoint ledger](PHASE_03_STATUS.md) owns progress. The [entry baseline](BASELINE.md) pins prior integration and verification. The [decision overlay](decision_dispositions.csv), [gap overlay](gap_dispositions.csv), and [contract register](contracts.csv) extend the Phase 2 records without renumbering P2-D, GAP, BL, FR, RD, or RA IDs. BL IDs retain order and dependencies from the [Phase 2 backlog](../phase-02/engineering_implementation_backlog.csv) until CP16.

## Authority and status

Apply [approved precedence](../../programme/GOVERNANCE.md). Amendment 0.1.2 controls its exact quantity and history clarifications; Amendment 0.1.1 applies within its explicit scope and sets the Protocol, Domain, Validation, Routing, API, System Design, Data Flow order for remaining conflicts. Accepted decisions and product requirements refine within that framework. Code and tests evidence behavior. Any semantic change to a public contract, state machine, authorization or canonical schema requires its named reviewer; the relevant contract stays proposed or blocked until recorded approval. A merged design PR alone confers no authority to implement, activate, or operate any of its proposals.

`DRAFT` is in development; `PROPOSED` is complete enough for requested review; `ACCEPTED` requires approval from the named owner; `IMPLEMENTATION_READY` requires accepted specification, dependencies and testable compatibility; `IMPLEMENTED` requires executable evidence; `VERIFIED` requires direct test evidence. `BLOCKED` names a prerequisite; `SUPERSEDED` links its successor. No contract advances through a published recommendation or an agent self-review. Reviews for legal, provider and live actions remain separate.

All proposed operational permissions default to hold. Phase 3 can specify and test bounded synthetic contracts while reviewer and external gates remain open.
