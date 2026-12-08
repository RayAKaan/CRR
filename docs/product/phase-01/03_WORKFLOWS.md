# Stakeholder workflows

The [workflow inventory](workflow_inventory.csv) is the contract for every referenced step. Each row defines actor, entry, required and optional fields, canonical boundary, derived result, trigger, recovery, screen, requirement and acceptance. See [screens](screen_inventory.csv), [permissions](role_permission_matrix.csv), [fields](field_dictionary.csv) and [logical flows](data_flow_register.csv). Validation follows field, role and rule gates. The screen opens with the scoped entry state and only publishes a receipt on successful validation. Columns with a semicolon split required from optional fields. Server-owned IDs are resolved references; the user may choose an object without typing its ID. Unknown conditional input can be recorded during intake.

## Supplier steps

Use a phone for initial capture and desktop for comparison when useful. Organization verification, draft and publication are separate milestones. Detailed grade properties are contextual. Agreements, reservations and exceptions carry their own authority.

| Step | Objective | Workflow and contract |
| --- | --- | --- |
| 1 | Discover service fit | WF-01 |
| 2 | Understand fees and value basis | WF-01 |
| 3 | Register or join organization | WF-02 |
| 4 | Complete business verification | WF-02 |
| 5 | Request authorized actor permissions | WF-03 |
| 6 | Create resource draft | WF-04 |
| 7 | Identify material and grade | WF-05 |
| 8 | Describe current physical state | WF-05 |
| 9 | Declare available quantity | WF-05 |
| 10 | Select exact measurement unit | WF-05 |
| 11 | Select site or restricted location | WF-05 |
| 12 | State availability dates and time | WF-05 |
| 13 | Record known quality evidence | WF-05 |
| 14 | Record handling needs | WF-05 |
| 15 | Record storage restrictions | WF-05 |
| 16 | Upload photographs | WF-06 |
| 17 | Upload material specifications | WF-06 |
| 18 | Attach laboratory records | WF-06 |
| 19 | Attach entitled commercial records | WF-06 |
| 20 | Review interpretation against original | WF-07 |
| 21 | Resolve unknown or ask operator | WF-29 |
| 22 | Publish within reviewed private scope | WF-08 |
| 23 | Receive candidate opportunity | WF-14 |
| 24 | Understand candidate intended uses | WF-14 |
| 25 | Compare net commercial proceeds | WF-15 |
| 26 | Read authorized buyer criteria | WF-16 |
| 27 | Read processing requirements and capacity | WF-12 |
| 28 | Review applicable restrictions and holds | WF-13 |
| 29 | Negotiate versioned terms | WF-17 |
| 30 | Accept, reject or counter with authority | WF-17 |
| 31 | Review immutable agreement snapshot | WF-18 |
| 32 | Reserve eligible available lot | WF-19 |
| 33 | Approve route-specific transaction | WF-20 |
| 34 | Coordinate authorized collection | WF-22 |
| 35 | Check assigned shipment milestones | WF-23 |
| 36 | Report exceptions and discrepancies | WF-24 |
| 37 | Submit required exhibits for claims | WF-06 |
| 38 | Review partial acceptance or rejection | WF-25 |
| 39 | Resolve or escalate a dispute | WF-24 |
| 40 | Review verified scope and reconciliation | WF-26 |
| 41 | Repeat with current qualification | WF-27 |
## Buyer, processor and supporting roles

| Journey | Ordered workflow identifiers | Role-specific progression and hazards |
| --- | --- | --- |
| Buyer | WF-02 → WF-03 → WF-09 → WF-13 → WF-14 → WF-15 → WF-16 → WF-17 → WF-18 → WF-19 → WF-20 → WF-23 → WF-24 → WF-25 → WF-26 → WF-27 | Draft exact grade and acceptable alternatives, requirements, QC/quantity tolerances, recurrence, approved suppliers, delivery and budget. Compare usable cost, evidence readiness, availability and qualified counterparties. Route through delegated procurement approvals. Record incoming inspected, partially accepted, rejected and disputed quantities separately. Copy a recurring demand as a fresh approval path. |
| Processor | WF-02 → WF-03 → WF-10 → WF-11 → WF-12 → WF-13 → WF-14 → WF-15 → WF-16 → WF-17 → WF-18 → WF-19 → WF-20 → WF-22 → WF-23 → WF-24 → WF-25 → WF-26 | Verify facility/line role and licensing. Enter contamination and equipment constraints, minima, output grades, yields, residuals, capacity window, time and pricing. Separate capability declaration, confirmed availability and allocation. Use booked-process report for inputs and outputs. Reconcile observed waste, loss and products to the named batch. |
| Carrier | WF-02 → WF-03 → WF-13 → WF-21 → WF-22 → WF-23 → WF-24 → WF-25 | Qualify equipment, handling, licenses and assigned leg. Acknowledge pickup and delivery windows. Report custody only where applicable, missed pickup, delay, damage, weights and reject/return. Attach required transport document under permitted scope. Resolve through the exception owner. |
| Verifier/lab | WF-03 → WF-06 → WF-13 → WF-23 → WF-24 → WF-25 → WF-26 | Assign independent claims and approved methods. Lab signs sample observation only. Reviewer compares required exhibits, records missing/conflict/partial coverage, escalates and corrects without overwriting any prior determination. |
| CRR operator | WF-02 → WF-04 → WF-05 → WF-07 → WF-09 → WF-13 → WF-14 → WF-16 → WF-18 → WF-20 → WF-21 → WF-22 → WF-23 → WF-24 → WF-25 → WF-26 → WF-29 → WF-30 | Coordinate draft and cases, route approvals and compliance escalations to named owners, monitor execution, support disputes and capture operational metrics. Explain limits to customers. Retain attributable delegation and leave approval with mandated actor. |
| Enterprise and future integrator | WF-02 → WF-03 → WF-28 → WF-30 | Manage organization memberships, export and integration scopes separately. Enforce renewal/revocation and log privileged edits; configure redacted communication only. |
