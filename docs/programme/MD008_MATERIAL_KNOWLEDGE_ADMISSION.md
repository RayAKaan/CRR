# MD008-G — material-knowledge preparation and admission decision package (HDPE / aluminum)

**Status: NOT ADMITTED. No activation is performed or implied.** This document prepares a
separate, future founder decision about admitting *real* material knowledge. It contains
(1) the synthetic fixtures used by demo datasets, (2) a **draft, unapproved** compilation of
public-source research with citations, and (3) the admission decision package. None of it is
operational knowledge; the catalogue API remains default-disabled
(`catalogue_development_tenant` unset on normal app creation).

Machine-readable form: `src/crr/knowledge.py`
(`SYNTHETIC_MATERIAL_FIXTURES`, `DRAFT_PUBLIC_SOURCE_KNOWLEDGE`, `admission_decision_package()`).

## 1. Synthetic fixtures (demo only, marked NOT_ADMITTED)

| definition | kind | state types | marking |
|---|---|---|---|
| `material:hdpe_offcut@1` | material | HDPE_OFFCUT | SYNTHETIC_FIXTURE, NOT_ADMITTED |
| `material:hdpe_pellet@1` | material | HDPE_PELLET | SYNTHETIC_FIXTURE, NOT_ADMITTED |
| `material:aluminum_scrap@1` | material | ALUMINUM_SCRAP | SYNTHETIC_FIXTURE, NOT_ADMITTED |
| `quality:synthetic_quality_grade@1` | quality | — | SYNTHETIC_FIXTURE, NOT_ADMITTED |

Synthetic property values (e.g. melt flow index 0.8 g/10 min) are **placeholders for demo
computation only** — not measured, not certified, not verified industrial facts. The demo
seeder (`scripts/demo_seed.py`) loads these fixtures into the disposable demo tenant with
provenance `CRR_SYNTHETIC_FIXTURE`; the workspace datasets reference only these synthetic
fixtures.

## 2. Draft public-source research (DRAFT — UNAPPROVED — NOT ADMITTED)

Gathered 2026-12-10 from public web sources. These are context for a future admission
decision, **not** certification, and are not loaded into any catalogue.

| # | Topic | Draft claim | Source | URL |
|---|---|---|---|---|
| 1 | HDPE density | HDPE density commonly cited 0.93–0.97 g/cm³ (0.940–0.965 for many commercial grades) | Plastics Europe, Polyolefins | https://plasticseurope.org/plastics-explained/a-large-family/polyolefins/ |
| 1b | HDPE density | Density 0.944–0.965 g/cm³, max continuous use temp 65 °C | British Plastics Federation, Plastipedia HDPE | https://www.bpf.co.uk/plastipedia/polymers/hdpe.aspx |
| 2 | HDPE MFI | MFI per ISO 1133 / ASTM D1238 (190 °C, 2.16 kg) is the standard grade-selection parameter | MOL Petrochemicals TIPELIN HDPE catalogue (Aug 2021) | https://molgroupchemicals.com/userfiles/catalog/hdpe/HDPE_Product_catalogue_2021_EN.pdf |
| 3 | US plastics recycling context | 2018 plastics recycling 8.7% overall; HDPE natural bottles 29.3%; PET bottles/jars 29.1% | US EPA, Plastics: Material-Specific Data | https://www.epa.gov/facts-and-figures-about-materials-waste-and-recycling/plastics-material-specific-data |
| 4 | Aluminum 6061 | 6061-T6: density 2.70 g/cm³, tensile 310 MPa, yield 276 MPa, modulus 68.9 GPa, melting ~588 °C | AZoM datasheet (UNS A96061) | https://www.azom.com/article.aspx?ArticleID=6636 |
| 5 | Aluminum 1050A | EN AW-1050A ≥99.5% Al, density ~2.70–2.71 g/cm³, melting ~645–658 °C, not heat-treatable | KDM Fabrication 1050 guide (EN 485-2 context) | https://kdmfab.com/1050-aluminum/ |
| 6 | US aluminum scrap context | 2024 US aluminum recovered from purchased scrap ~3.6 Mt (56% new / 44% old); old-scrap recovery ~37% of apparent consumption | USGS Mineral Commodity Summaries 2025, Aluminum | https://pubs.usgs.gov/periodicals/mcs2025/mcs2025-aluminum.pdf |
| 7 | Aluminum can KPIs | 2023 US consumer recycling rate 43.0%, industry rate 57%, recycled content 71%, closed-loop circularity 96.7% | The Aluminum Association / CMI 2024 KPI Report | https://www.aluminum.org/sites/default/files/2024-12/FINAL-2024_Aluminum-Can-KPI-Report.pdf |

## 3. Admission decision package (request only)

- **Requested decision:** whether any real-world material knowledge (measured properties,
  certified grades, standards mappings) may be admitted into an operational catalogue for
  MVP-9+.
- **Decision owner:** sole founder. **No decision is recorded here.**
- **Admission criteria (all required):** certified lot-traceable evidence per material/grade
  (mill test certificates, COAs); explicit standard references with edition (ISO/ASTM/EN);
  append-only immutable revisions with provenance; independent review of every entry (agent
  self-review is not independent validation); founder decision recorded in
  [DECISIONS.md](../DECISIONS.md) before activation; tenant-scoped bindings only, no
  cross-tenant disclosure.
- **Risks if admitted prematurely:** unverified property values could drive real physical or
  commercial decisions; draft public-source claims are context, not certification; synthetic
  fixtures must never be mistaken for verified facts.
- **Current state:** synthetic fixtures active in disposable demo tenants only; draft
  public-source research documented here only; operational catalogue admission
  **NOT_ADMITTED**; catalogue API default-disabled.

## 4. Guardrails verified by tests (`tests/test_knowledge_prep.py`)

- every synthetic fixture is marked `SYNTHETIC_FIXTURE` + `NOT_ADMITTED` in its stored
  specification;
- every draft public-source entry carries a URL and `DRAFT_UNAPPROVED` + `NOT_ADMITTED`;
- the admission package status is `NOT_ADMITTED`;
- `create_app()` without a development tenant exposes **no** `/v1/catalogue` routes
  (no activation);
- fixture loading is idempotent and writes only into the caller's tenant.
