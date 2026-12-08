# Primary customer discovery and acceptance

All interviews and usable data remain to be obtained. Do not contact organizations or request company data without separate authorization. Use approved redaction, purpose, retention and consent. Replace a hypothesis only when observed evidence is recorded with timeframe, sample selection, approver mandate, limitations and counterexamples. Treat refusals and no willingness-to-pay as observations.

## Interview scripts

| Person | Ask to show the last actual case | Follow-up |
|---|---|---|
| Factory owner and materials lead | One actual lot generation, broker/disposal path and rejection or sale record, exact costs and quantities | Which grade could leave private stock? Who decides and at what price? What does an interrupted sale cost? |
| Buyer, procurement and QA | An anonymized RFQ, purchase order, delivered price, spec and rejected load, alternate vendor quote or receiving test | Who approves price and rejection? How do moisture, contamination or lead time affect usable cost? What data would you refuse to share? |
| Processor and facility lead | Booked versus actual line allocation, confirmed hours, documented input/output, rejects, residuals and rates | Who can promise capacity, where do losses go, and which unknowns block the appointment? |
| Carrier and site dispatch | A quote, assignment, weigh ticket, failed pickup or delay and the handoff ledger for one leg | What vehicle, insurance, dwell and custody conditions change the price or authorization? |
| Compliance, QA or verifier | Actual scoped license/acceptance evidence and a dispute or corrected test report | What is independently verified, by whom, under which rule/version, and for what specific activity? |
| Finance and enterprise admin | Approved vendor onboarding, role limits, contract reference, invoice/fee and export/audit records | Which field and party permission would be material, who owns budget and what sync conflict has occurred? |

Record each observation using a row with research ID, CUS and CA references, roles (anonymized), date/scope, evidence type, permission basis, original artifact reference in approved private storage, baseline time/cost/grade, observed failed case, access limits, finding (supports/contradicts/inconclusive), owner, decision, required re-review, and linked requirements/criterion versions. Keep private raw records outside Git.

## Prototype tasks and minimum operational evidence

Use simulated cases A, F, I, J and L. Observe Arabic-first and English users who match the real actors, including limited digital literacy. Ask supplier to submit a private draft from a photo or form with one unknown, buyer to choose by usable delivered cost and explain an unresolved condition, processor to review input tolerances and actual slot, carrier to capture a failed pickup offline then recover, verifier to resolve a disputed partial amount independently, and admin to revoke a prior evidence grant. Measure task completion, assist count, errors (grammar/translation, decimal, permission and version), time, correct status interpretation and willingness to pay. Do not prompt participants to a preferred answer. Capture accessible route branching and a negative result on revoked/unknown gates.

Before recommending controlled pilot implementation, obtain buyer mandate and specifications, redacted historical purchase and rejection records, seller lot generation and origin/quality evidence, actual comparable freight and rejection disposition, proof of scope and legal review route, authority/insurance responsibilities, and a draft acceptance/verification procedure. Prototype and scoped engineering can proceed with recognized gaps on synthetic data. Live operation separately requires reviewed R4 and Gate C. Commercial repeatability later requires eligible paid, independently evidenced outcomes against agreed targets. Update requirements through a versioned evidence-to-CUS/JTBD/FR/AC change, retain contradictory evidence and rerun boundary regressions.

## Acceptance specification use

[Functional requirements](functional_requirements.csv), [traceability](requirements_traceability.csv) and [acceptance scenarios](acceptance_criteria.csv) identify 30 primary behavioral criteria, 14 failure/regression scenarios and 16 nonfunctional measurement checks. Existing tests cover selected domain properties and can be extended or reused. The Phase 1 acceptance criteria describe future implementations. Product specifications and synthetic stories do not count as tested product behavior.

For AS-IS support see the baseline audit and test references. Phase 2 should audit relationship between observable API and state, authority and permission proof, rail-side version/transaction semantics, and actual PostgreSQL race behavior before production work. Case-specific physical reports and independently verified evidence remain separate.
