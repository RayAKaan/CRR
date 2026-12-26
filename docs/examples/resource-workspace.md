# Phase 5 • Explore resources and uses

This product increment follows [the resource profile API](resource-paths.md).
It is a synthetic development tool. It creates no material state, offer,
reservation, approval or production instruction.

## Three-minute demonstration

1. Run `uv run --locked --extra dev python -m scripts.recipient_demo`.
   Use the temporary operator key at http://127.0.0.1:8396/workspace/login
   in a private local browser profile. Do not publish the keys.
2. Open http://127.0.0.1:8396/workspace/recipients and choose **Explore resources
   and uses**, then **Try 16 sample materials**. Saved tenant profiles and the
   built-in December 2026 classroom examples use separate collections.
3. Under **I have a resource**, open **Date seeds**. The carbon media trial
   has a moisture screen. The other application needs an ash reading.
   Open the source details to identify the two evidence references.
4. Try a moisture value of 11. This conflicts with the example maximum of 10.
   Try 10 instead. The uncertainty of 0.2 crosses the boundary. At 9 the
   interval is inside the limit. None of these outcomes proves real suitability.
   The hypothetical reading lives only on this response.
5. Select the carbon media trial to reverse the search. The original unmodified
   sample and olive pruning chips are both candidates. The latter lacks a
   comparable moisture reading. Select **Road base trial** in the full sample
   list for a different family and a cross-family conflict.
6. Expand the specification form. Paste the following and choose **Extract for review**.

```text
نوى التمر
رطوبة: ٨٫٥٪
ash = 2 ppm
```

The two readings carry their original line numbers. An Arabic alias links to the
date seed profile. Opening it reads the existing profile and never inserts the
pasted readings. Use the API example to test the saved tenant flow.

## What the controls mean

- The registered screen checks explicit functional links in both directions.
  A use describes a required input. It never implies a contracted buyer.
  The Workspace lists up to 100 current opted-in entries per kind, with counts
  of exclusions and notice of truncation. Select an exact revision by record ID
  through the API for a subject outside the displayed selection.
- Search includes aliases, title, family and function. The pasted-text parser
  accepts complete labelled lines with colon or equals, decimal values and
  %, percent, ppm, mg/l or mohs. It recognizes English property identifiers
  and Arabic labels for moisture, purity and ash. It does not interpret
  negation or infer measurements from narrative. Always review the full source.
  This is a bounded bilingual glossary, not unrestricted document translation.
- Workspace requires an authenticated active actor, knowledge:read and the
  configured development tenant with both development gates. Advice additionally
  requires the source-write scopes and intelligence:advise. The optional
  same-origin request submits only the selected title through the existing
  Jev service. No pasted document, property values or other record fields are sent.
  Use synthetic non-sensitive titles only. No paid or remote provider is selected.
- The default task lifecycle is draft. The local rule option supports title
  classification only. Local Laya is limited to discovery-focus and
  inverse-discovery here and requires a preloaded admitted revision, explicit
  allowlisting and a usable task. The service enforces its budget, kill switches
  and injection checks. A successful advisory request records a run and consumes
  budget. Abstention or unavailability leaves deterministic screening intact.
  This change does not download or qualify a model.

## Review record • 26 December 2026

Use `uv run --locked --extra dev pytest tests/test_industrial_sources.py -q`
for the integration cases. test_saved_path_matrix checks 16 × 16 pairs both
ways through real knowledge admission and API queries. The expected edges are
enumerated independently of the scoring function. Most pairs deliberately
have no edge. These are 512 directional assertions on 256 fictional pairs,
separate from the property boundary suite. No industrial precision is inferred.

A local Chromium walkthrough exercised the login, navigation, Arabic extraction,
what-if conflict and reverse lookup at widths 1280, 390 and 320 without body
overflow. Initial fallback routing failed because the rules adapter cannot
answer the two discovery tasks. The corrected test demands an explicit metal
classification in each direction and two recorded runs. Live Laya inference
and industrial validation remain unperformed. No schema migration was added.
