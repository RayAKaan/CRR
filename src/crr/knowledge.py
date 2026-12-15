"""MD008-G — narrow material-knowledge preparation (NO activation).

Three strictly separated layers:

1. ``SYNTHETIC_MATERIAL_FIXTURES`` — synthetic HDPE / aluminum fixtures used by the
   demo datasets. They are technical-validation placeholders, never verified
   industrial facts, and are always marked ``SYNTHETIC_FIXTURE`` +
   ``admission: NOT_ADMITTED``.
2. ``DRAFT_PUBLIC_SOURCE_KNOWLEDGE`` — a DRAFT compilation of public-source material
   references with citations. Every entry is ``DRAFT_UNAPPROVED`` and
   ``admission: NOT_ADMITTED``; it is research documentation only and is not loaded
   into any operational catalogue.
3. ``admission_decision_package()`` — the separate decision package structure for a
   future real-knowledge admission decision. Status: NOT ADMITTED. No code path in
   this module activates anything.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

NOT_ADMITTED = "NOT_ADMITTED"
SYNTHETIC_FIXTURE = "SYNTHETIC_FIXTURE"
DRAFT_UNAPPROVED = "DRAFT_UNAPPROVED"

SYNTHETIC_MATERIAL_FIXTURES: dict[str, dict[str, Any]] = {
    "hdpe_offcut": {
        "kind": "material",
        "definition_id": "hdpe_offcut",
        "family": "Synthetic",
        "material_class": "HDPE",
        "form": "offcut",
        "state_types": ["HDPE_OFFCUT"],
        # Placeholder synthetic values for demo computation only:
        "synthetic_properties": {
            "melt_flow_index_g_per_10min": "0.8",
            "note": "synthetic placeholder; NOT a measured or certified value",
        },
        "status": SYNTHETIC_FIXTURE,
        "admission": NOT_ADMITTED,
        "provenance": {
            "source_type": "CRR_SYNTHETIC_FIXTURE",
            "note": "synthetic demo fixture; not a verified real-world record",
        },
    },
    "hdpe_pellet": {
        "kind": "material",
        "definition_id": "hdpe_pellet",
        "family": "Synthetic",
        "material_class": "HDPE",
        "form": "pellet",
        "state_types": ["HDPE_PELLET"],
        "synthetic_properties": {
            "melt_flow_index_g_per_10min": "0.8",
            "note": "synthetic placeholder; NOT a measured or certified value",
        },
        "status": SYNTHETIC_FIXTURE,
        "admission": NOT_ADMITTED,
        "provenance": {
            "source_type": "CRR_SYNTHETIC_FIXTURE",
            "note": "synthetic demo fixture; not a verified real-world record",
        },
    },
    "aluminum_scrap": {
        "kind": "material",
        "definition_id": "aluminum_scrap",
        "family": "Synthetic",
        "material_class": "ALUMINUM",
        "form": "scrap",
        "state_types": ["ALUMINUM_SCRAP"],
        "synthetic_properties": {
            "note": "synthetic placeholder; no alloy/temper claimed",
        },
        "status": SYNTHETIC_FIXTURE,
        "admission": NOT_ADMITTED,
        "provenance": {
            "source_type": "CRR_SYNTHETIC_FIXTURE",
            "note": "synthetic demo fixture; not a verified real-world record",
        },
    },
    "synthetic_occ_bales": {
        "kind": "material",
        "definition_id": "synthetic_occ_bales",
        "family": "Synthetic",
        "material_class": "OCC",
        "form": "bales",
        "state_types": ["OCC_BALE"],
        "synthetic_properties": {
            "note": "synthetic placeholder; no grade or moisture content claimed",
        },
        "status": SYNTHETIC_FIXTURE,
        "admission": NOT_ADMITTED,
        "provenance": {
            "source_type": "CRR_SYNTHETIC_FIXTURE",
            "note": "synthetic demo fixture; not a verified real-world record",
        },
    },
    "synthetic_quality_grade": {
        "kind": "quality",
        "definition_id": "synthetic_quality_grade",
        "grade": "synthetic-clean",
        "evidence_requirements": ["synthetic-observation"],
        "status": SYNTHETIC_FIXTURE,
        "admission": NOT_ADMITTED,
        "provenance": {
            "source_type": "CRR_SYNTHETIC_FIXTURE",
            "note": "synthetic demo fixture; not a verified real-world record",
        },
    },
}

# Versioned knowledge revision for the synthetic fixture layer. Assessment
# results cite this revision in their provenance. Bumping it requires a code
# change plus tests; real-world knowledge admission is a separate founder
# decision (NOT ADMITTED) and is NOT part of this revision.
KNOWLEDGE_REVISION = "synthetic-fixtures-2026-12-10-r1"


def knowledge_revision() -> str:
    """Current knowledge revision used by synthetic assessment provenance."""
    return KNOWLEDGE_REVISION


# Draft public-source research compilation. NOT APPROVED, NOT ADMITTED, NOT LOADED.
# Citations are public web sources gathered 2026-12-10; they inform a future
# admission decision and are not operational knowledge.
DRAFT_PUBLIC_SOURCE_KNOWLEDGE: list[dict[str, Any]] = [
    {
        "topic": "HDPE density range",
        "claim": (
            "HDPE density commonly cited as 0.93–0.97 g/cm3 "
            "(0.940–0.965 g/cm3 for many commercial grades)."
        ),
        "source": "Plastics Europe, Polyolefins",
        "url": "https://plasticseurope.org/plastics-explained/a-large-family/polyolefins/",
        "source_2": "British Plastics Federation, Plastipedia HDPE (density 0.944–0.965 g/cm3)",
        "url_2": "https://www.bpf.co.uk/plastipedia/polymers/hdpe.aspx",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
    {
        "topic": "HDPE melt flow index / processing",
        "claim": (
            "MFI per ISO 1133 / ASTM D1238 (190 C, 2.16 kg) is the standard "
            "grade-selection parameter; grade ranges vary by application."
        ),
        "source": "MOL Petrochemicals TIPELIN HDPE product catalogue (Aug 2021)",
        "url": "https://molgroupchemicals.com/userfiles/catalog/hdpe/HDPE_Product_catalogue_2021_EN.pdf",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
    {
        "topic": "US plastics recycling rates (context)",
        "claim": (
            "US EPA: 2018 plastics recycling rate 8.7% overall; "
            "HDPE natural bottles 29.3%; PET bottles/jars 29.1%."
        ),
        "source": "US EPA, Plastics: Material-Specific Data (Facts and Figures)",
        "url": "https://www.epa.gov/facts-and-figures-about-materials-waste-and-recycling/plastics-material-specific-data",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
    {
        "topic": "Aluminum alloy 6061 typical properties",
        "claim": (
            "6061-T6: density 2.70 g/cm3, tensile 310 MPa, yield 276 MPa, "
            "modulus 68.9 GPa, melting point ~588 C."
        ),
        "source": "AZoM, Aluminium / Aluminum 6061 Alloy (UNS A96061) datasheet",
        "url": "https://www.azom.com/article.aspx?ArticleID=6636",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
    {
        "topic": "Aluminum 1050/1050A commercially pure grade",
        "claim": (
            "EN AW-1050A: >=99.5% Al, density ~2.70-2.71 g/cm3, "
            "melting range ~645-658 C; not heat-treatable."
        ),
        "source": "KDM Fabrication, 1050 Aluminum properties guide (EN 485-2 context)",
        "url": "https://kdmfab.com/1050-aluminum/",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
    {
        "topic": "US aluminum scrap recycling (context)",
        "claim": (
            "USGS MCS 2025: 2024 US aluminum recovered from purchased scrap "
            "~3.6 Mt (56% new / 44% old scrap); old-scrap recovery ~37% of "
            "apparent consumption."
        ),
        "source": "USGS Mineral Commodity Summaries 2025, Aluminum",
        "url": "https://pubs.usgs.gov/periodicals/mcs2025/mcs2025-aluminum.pdf",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
    {
        "topic": "Aluminum beverage can recycling KPIs (context)",
        "claim": (
            "Aluminum Association/CMI 2024 KPI report: 2023 US consumer recycling "
            "rate 43.0%, industry rate 57%, average recycled content 71%, "
            "closed-loop circularity 96.7%."
        ),
        "source": "The Aluminum Association, 2024 Aluminum Can KPI Report",
        "url": "https://www.aluminum.org/sites/default/files/2024-12/FINAL-2024_Aluminum-Can-KPI-Report.pdf",
        "status": DRAFT_UNAPPROVED,
        "admission": NOT_ADMITTED,
    },
]


def admission_decision_package() -> dict[str, Any]:
    """The separate admission decision package (request only — no decision recorded here)."""
    return {
        "package_id": "MD008-G-KNOWLEDGE-ADMISSION-001",
        "title": "Real material-knowledge admission decision (HDPE / aluminum)",
        "status": NOT_ADMITTED,
        "requested_decision": (
            "Whether any real-world material knowledge (measured properties, certified "
            "grades, standards mappings) may be admitted into an operational catalogue "
            "for MVP-9+."
        ),
        "current_state": {
            "synthetic_fixtures_active_in_demo": True,
            "draft_public_source_research": True,
            "operational_catalogue_admission": NOT_ADMITTED,
            "catalogue_api_default": "disabled (catalogue_development_tenant unset)",
        },
        "admission_criteria": [
            "certified, lot-traceable evidence per material/grade (mill test certificates, COAs)",
            "explicit standard references (ISO/ASTM/EN) with edition",
            "provenance and revision policy per definition (append-only, immutable revisions)",
            "independent review of every admitted entry (not agent self-review)",
            "founder decision recorded in DECISIONS.md before any activation",
            "no cross-tenant disclosure; tenant-scoped bindings only",
        ],
        "risks_if_admitted_prematurely": [
            "unverified property values could drive real physical or commercial decisions",
            "draft public-source claims are context, not certification",
            "synthetic fixtures must never be mistaken for verified facts",
        ],
        "draft_evidence": DRAFT_PUBLIC_SOURCE_KNOWLEDGE,
        "synthetic_fixtures": list(SYNTHETIC_MATERIAL_FIXTURES.keys()),
        "decision_owner": "sole founder",
        "note": "No activation is performed or implied by this package.",
    }


def load_synthetic_fixtures(session, organization_id: str, actor_id: str) -> list[str]:
    """Idempotently load the synthetic fixtures as catalogue definitions (demo tenants only).

    Every written definition is marked SYNTHETIC_FIXTURE / NOT_ADMITTED in its
    specification, so synthetic knowledge can never be mistaken for admitted knowledge.
    """
    from crr.catalogue_model import CatalogueDefinition

    now = datetime.now(UTC)
    loaded: list[str] = []
    for _key, fixture in SYNTHETIC_MATERIAL_FIXTURES.items():
        exists = session.execute(
            CatalogueDefinition.__table__.select().where(
                CatalogueDefinition.organization_id == organization_id,
                CatalogueDefinition.kind == fixture["kind"],
                CatalogueDefinition.definition_id == fixture["definition_id"],
                CatalogueDefinition.revision == 1,
            )
        ).first()
        if exists is not None:
            continue
        specification = {k: v for k, v in fixture.items() if k not in ("kind", "definition_id")}
        session.add(
            CatalogueDefinition(
                organization_id=organization_id,
                kind=fixture["kind"],
                definition_id=fixture["definition_id"],
                revision=1,
                record_id=f"cat_{organization_id}_{fixture['definition_id']}_1",
                specification=specification,
                created_by=actor_id,
                created_at=now,
            )
        )
        loaded.append(f"{fixture['kind']}:{fixture['definition_id']}@1")
    return loaded
