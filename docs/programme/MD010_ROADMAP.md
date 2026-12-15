# MD010 Checkpoint 17 — remaining engineering roadmap (dependency-driven)

Historical P00–P22 roadmap and all accepted decisions are preserved; nothing here
silently replaces phase identifiers. Each item lists purpose, dependencies, decisions,
reuse, minimum missing work, acceptance criteria and deferral reasons. **No item is
auto-authorized.**

| # | Milestone | Purpose | Depends on | Min missing work | Acceptance criteria | Status/reason |
|---|---|---|---|---|---|---|
| R1 | PostgreSQL assurance completion | Prove MVP-8/10 commits on PG 16 | GitHub write access OR disposable PG host | none — CI job + local procedure exist | 27 gated tests pass on PG; alembic up/down/check clean | **Blocked (external)**: no PG binaries (budget), /user 401. Procedure in MD009_TECHNICAL_ASSURANCE.md |
| R2 | Publication + CI | Make local work authoritative | GitHub write access | founder pushes branch, opens PR | PR merged per branch rules; CI run IDs recorded | **Blocked (external)**: 401; recovery package tested |
| R3 | Bounded multi-transformation routing (depth ≤ 2–3) | Evaluate chained pathways | **Founder decision package DP-MD010-1** (new contracts: depth limits, cycle detection, capacity sharing, completeness semantics) | domain design + tests + contract version bump | exact quantity propagation, cycle detection, deterministic results, disclosed completeness | **Deferred — consequential contract change; decision required first** |
| R4 | PROCESSOR economic perspective | Processor contribution economics | DP-MD010-2 (fee semantics: who pays processing, revenue recognition) | enum + economics path + tests | hand-derived oracle cases | **Deferred — needs semantics decision** |
| R5 | Value-level quality matching | Compare quality property values, not just presence | admitted knowledge (NOT ADMITTED) + evidence model | comparison rules + tests | unknown values block; never silent pass | **Deferred — knowledge admission gate** |
| R6 | Multi-leg logistics costing | Replace single-leg transport assumption | logistics domain (exists) + cost conventions | leg composition + tests | exact arithmetic; disclosed when legs missing | Deferred — needs customer evidence |
| R7 | Scan continuation (offset/cursor) | Let callers page past the bounded window without claiming exhaustiveness | none architectural | safe continuation param + tests | completeness still discloses available vs scanned | Deferred — no customer evidence yet (MD009 CP04) |
| R8 | Network-wide optimization | Global allocation | R3 + objective semantics | large | provable optimality within disclosed scope | **Deferred by decision (P-roadmap); no evidence** |
| R9 | Counterfactual investment analysis | "What if a capability existed?" | customer evidence + legal review | bounded design | hypothetical-only, no authorization | Partially addressed by scenario endpoint (CP09); investment optimizer deferred |
| R10 | Jev advisory integration | Unstructured text interpretation | approved provider + boundary design (DP) | adapter + advisory-only enforcement | can never set feasibility/legality/state | **Deferred — no approved provider; advisory boundary doc only** |
| R11 | Enterprise interoperability (ERP/procurement) | Consume CRR from external systems | independent integrator (none) | none — contracts exist | one independent integration with measured effort | **Blocked (external participant)** |
| R12 | Production hardening (TLS, Secure cookie, shared rate limit, monitoring) | Production readiness | deployment authorization + infra | config + ops docs | security review pass | **Deferred — public production deployment not authorized** |
| R13 | Arabic/English UI | Localization | none | i18n strings | both locales render | Deferred — no customer evidence |
| R14 | Performance at 100k+ records | Scale beyond bounded scans | R7 decision | indexing, query budgets | benchmark at 100k with disclosed bounds | Deferred — bounded limits make this low priority |

## Founder decision packages (consequential, consolidated per §20)

### DP-MD010-1 — Bounded multi-transformation routing

- **Situation:** single-transformation routing works and is tested; chains (offcut → flake → pellet) are not evaluated.
- **Evidence:** engine audit; MD009 CP04 discovery limits; no customer evidence of chained-route demand.
- **Options:** (a) defer (recommended now); (b) implement depth-2 with hard caps, cycle detection, exact quantity propagation, shared-capacity accounting, disclosed completeness; (c) full graph (rejected: unbounded traversal prohibited).
- **Recommendation:** (a) until R11/R3 customer evidence exists; design sketched: max depth 2, visited-state set for cycle detection, Fraction-exact propagation, per-route mandatory unknowns, `max_evaluated_routes` budget shared, completeness note "routes beyond depth N not evaluated".
- **Authority granted if approved:** domain + contract changes on a feature branch with new contract version. **Excluded:** unbounded traversal, network-wide optimization.
- **Risk of delay:** none material — single-hop covers current demo scope.

### DP-MD010-2 — PROCESSOR economic perspective

- **Situation:** BUYER and SUPPLIER perspectives implemented (supplier defect fixed); processor contribution not modeled.
- **Options:** (a) defer; (b) add `PROCESSOR` perspective = processing fee revenue − input acquisition − transport, with explicit fee convention.
- **Recommendation:** (a) until a processor prospect states the fee semantics (commercial workstream).
- **Risk of delay:** low.

### DP-MD010-3 — Publication authority

- **Situation:** 17+ local commits unpublished; /user → 401.
- **Options:** (a) founder grants a scoped token outside chat and runs the documented push/PR commands (recommended); (b) keep local-only with the tested recovery package.
- **Recommendation:** (a) via `mvp10-recovery/` README instructions. **Excluded:** tokens in chat, auth circumvention, direct main writes.
