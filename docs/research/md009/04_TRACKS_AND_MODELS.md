# MD009 Parts VIII–X — Track A/B protocols (27–39) and commercial model (40–44)

## Checkpoints 27–33 — Track A: historical replay / shadow assessment / independent API evaluation

All three experiments require external authorization and/or participants. **None exist.
All are prepared and marked BLOCKED (§65: never marked resolved; not repeated).**

- **A1 Historical replay:** replay recorded historical lots/demands through the engine,
  compare to recorded outcomes. Needs: authorized historical data (none — no customer
  data exists; using synthetic data would be meaningless as market evidence per §39/§55).
  Status: BLOCKED — no authorized data.
- **A2 Shadow assessment:** run assessments alongside a real procurement process without
  affecting decisions. Needs: a cooperating buyer (none; no outreach approval). Status:
  BLOCKED — no participant.
- **A3 Independent API evaluation:** an independent party evaluates the public API against
  its contract. Needs: publication (blocked, 401) + an independent evaluator (none
  engaged). The internal `examples/assessment_client.py` + contract tests are internal
  checks, **not** independent evaluation. Status: BLOCKED.

Protocol sketches (for when authorization exists): A1 — dataset with provenance labels,
pre-registered metrics (ranking validity, economics error vs realized), no tuning on test
lots; A2 — buyer consent, assessments logged but not shown to decision-makers until
study ends, pre-registered success criteria (rejection rate, time-to-decision, price);
A3 — published OpenAPI/contract schemas, evaluator given API key with documented limits,
results published regardless of outcome.

## Checkpoints 34–39 — Track B: scorecards and evidence discipline

- Scorecards (targets vs actual) are maintained in `03_KNOWLEDGE_AND_PREP.md` (E0–E7) and
  in the final report §85. Actuals reported as-is; targets never redefined to match
  outcomes (§56).
- Internal example client (`examples/assessment_client.py`) and internal API requests are
  **not market evidence** (§39/§55) — recorded explicitly.
- Historical Phase-0 unit economics (base SAR 210 contribution on 15 t) are illustrative
  planning arithmetic, not realized transactions.

## Checkpoints 40–44 — Commercial models, pricing hypotheses, economics, sizing

**Models considered:**
- **A. Per-assessment fee** (per lot assessed): low commitment, but buyers may not pay
  for assessments that don't convert.
- **B. Per-accepted-shipment fee** (Phase 0 primary): fee only when a lot passes and a
  shipment is accepted — aligns incentives; CRR never takes title or holds money (PV-05).
- **C. Subscription/retainer** for buyers with recurring demand (PV-05 variant): predictable
  revenue, higher sales effort.
- **D. Marketplace/transaction commission** (take % of trade value): requires CRR to be a
  party to transactions → licensing/liability exposure (Law Art. 4/26) — **rejected at
  this stage**.
- **E. Data/reporting products** (market price intelligence): risks becoming the generic
  exchange the national platform pre-empts; also data-rights constraints — **deferred**.

**Pricing hypotheses (untested):** B at SAR 210/shipment (Phase 0 illustrative) scaling
with accepted tonnage; A at a small per-lot fee; C as monthly retainer for procurement
teams. All are hypotheses; PV-05 tests willingness to pay without title/money-holding.

**Contribution economics (illustrative, Decimal, from Phase 0 — not realized):**
base 15 t load: revenue SAR 650, direct cost SAR 440, contribution SAR 210 (32.3%);
downside 7.2 t: −SAR 180; upside 17.91 t: +SAR 440. **Founder time is not in these
numbers** — at any realistic hourly value, a single-shipment margin does not cover founder
time; the model only works with repeat volume or a retainer. This is a key commercial
finding.

**Scalability thought experiment (1/5/10/50 clients):** at 1 client the venture loses money
on founder time; at 5 recurring clients with ~2 shipments/month each, contribution
≈ 5×2×12×210 ≈ SAR 25k/yr — still below a living cost; at 10–50 clients with retainers,
engine marginal cost is near zero (deterministic local compute) but sales/QA/counsel
costs grow linearly. Conclusion: **capital-light software economics only clear at retainer
scale or per-assessment volume; per-shipment-only does not.**

**Bottom-up sizing (ranges only, no unicorn math, §44):** Riyadh plastics converter
population from public directories ≈ dozens–low hundreds of mid-size plants; assume
addressable suppliers 50–200, realistic penetration 5–10% → 3–20 suppliers; at 1–2
accepted shipments/month/supplier and SAR 210 contribution → annual contribution
≈ SAR 7.5k–50k — **not a venture-scale outcome on per-shipment fees alone**. With
retainer pricing (hypothesis SAR 2k–5k/month/buyer) and 10–30 buyers → SAR 240k–1.8M/yr
revenue — plausible small-business scale, still requires validation. Top-down SAM/TAM
from Phase 0 retained as planning sensitivities (not additive). **All ranges are
assumption-driven; no measured demand backs them (PV-01 open).**
