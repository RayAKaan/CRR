# MD-022 Phase 4 — Guided CRR decisions

Based on the Phase 3 merge at `a3f3894`. Use the authenticated synthetic
operator workspace. The account provider, permissions, calculation services,
persistence, public site and deployment settings are unchanged.

## Walk through one decision

1. From Overview choose **I have a resource**, then the 12 t concrete example.
   Alternatively choose **I need an input** and the road base example.
   Each direction uses the resource screening service. Saved profiles come
   from the current organization. The separate fictional library uses its
   own reference date. The advanced tools still show measurements and sources.
2. Choose the matching route, check the four visible assumptions and expand
   the remaining quote terms if needed. The example uses the existing
   illustrative processor terms. Saved profiles require explicit terms.
   A conflict, missing evidence or what-if reading has no pricing shortcut.
3. Calculate the change from the current arrangement. For 12 t of concrete
   under those terms the base change is SAR 1,800 and the downside is SAR
   1,254. The downside splits into SAR 900 for the supplier and SAR 354
   for the buyer. These amounts describe one synthetic batch. They cannot
   be added across scenarios. Try an input limit of 11 t and check that
   the handoff disappears. Restore 30 t to continue.
4. A robust result can be checked against network capacity when access
   permits. The handoff describes one bid, one processor and one buyer
   with placeholder roles and the quoted limits. It carries no accepted
   result. The network service validates and solves the submitted plan
   again using its current date. The example terms run from 2026-12-01
   through 2027-01-01. Outside that window expect an inactive quote.
   The default network example and pooled route planner remain separate.
5. A team operator can watch a plan and inspect alerts. Open **Record
   outcome**, compare with the original estimate and submit a synthetic
   observation for independent review. Variance compares gross change
   with forecast before fees and review costs. The ledger separates
   pending records from accepted totals.

## Direct offers

**Quotes** accepts a single offer without preparing a CSV. The server
serializes it with the existing column contract and sends it through the
same intake and independent review as bulk offers. **Find recipients**
checks recorded demand in the organization. A material match by itself
does not identify a willing buyer or create a quote.

## Verification and boundaries

- Run the Phase 3 local checks in [PHASE-3.md](PHASE-3.md). The workspace
  glob includes [the journey tests](../../../tests/test_workspace_journeys.py).
  They post rendered controls, check profile separation, invalid values,
  access restrictions, network origin checks, watch and outcome recording,
  single offer review, discovery language and trial isolation.
- The planning fixture fixes the example date. Demand discovery uses the
  demo seed clock so a future or expired demand cannot pass accidentally.
- Headless Edge inspected authenticated HTML snapshots for both languages
  at 320, 390, 768 and 1280 px. The layout checks exercise navigation and
  overflow. TestClient covers the server interactions separately.
- The guided paths support English and Arabic. Source records, technical
  validation details and advanced tools such as bulk import, multi-route
  editing and the research directory may still contain English.
- No production data, dispatch, commercial approval, public release,
  independent field validation or live identity-provider test is implied.
