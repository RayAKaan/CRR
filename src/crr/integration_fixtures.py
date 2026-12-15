"""MD018-FINAL-CLOSURE FC07: synthetic ERP/MES/QMS/LIMS interop fixtures.

Clearly-labeled SYNTHETIC fixtures describing the external-system payload shapes
CRR interops with. They are demo fixtures only — no real ERP/MES/QMS/LIMS system
is contacted, no real data is read, and nothing here authorizes any external
action. Every fixture carries the synthetic label and provenance.
"""

from __future__ import annotations

from typing import Any

SYSTEMS = ("ERP", "MES", "QMS", "LIMS")

_LABEL = {
    "synthetic": True,
    "label": "SYNTHETIC FIXTURE — not real-world data; no external system contacted",
    "source_type": "CRR_INTEROP_FIXTURE",
}


def fixture(system: str) -> dict[str, Any]:
    """Return the synthetic interop fixture for one external system family.

    Unknown systems are rejected fail-closed (UNKNOWN blocks).
    """
    key = (system or "").upper()
    if key not in SYSTEMS:
        raise ValueError(f"unknown interop system {system!r}; known: {list(SYSTEMS)}")
    base = {"system": key, "provenance": dict(_LABEL)}
    if key == "ERP":
        return {
            **base,
            "fixture_version": 1,
            "records": [
                {
                    "document": "PURCHASE_ORDER",
                    "id": "PO-SYN-0001",
                    "lines": [{"material": "HDPE_SCRAP", "quantity": "10.000", "unit": "t"}],
                    "status": "SYNTHETIC_DRAFT",
                },
                {
                    "document": "GOODS_RECEIPT",
                    "id": "GR-SYN-0001",
                    "reference_po": "PO-SYN-0001",
                    "posted": False,
                },
            ],
            "note": "material master + order/receipt shapes; posting requires human authority",
        }
    if key == "MES":
        return {
            **base,
            "fixture_version": 1,
            "records": [
                {
                    "work_order": "WO-SYN-0001",
                    "operation": "EXTRUDE",
                    "machine": "SYN-LINE-1",
                    "planned_quantity": "8.000",
                    "unit": "t",
                    "actual_quantity": "UNKNOWN",
                    "status": "SYNTHETIC_PLANNED",
                },
            ],
            "note": "actuals arrive from machines; UNKNOWN is never zero-filled",
        }
    if key == "QMS":
        return {
            **base,
            "fixture_version": 1,
            "records": [
                {
                    "inspection_lot": "IL-SYN-0001",
                    "material": "HDPE_SCRAP",
                    "tests": [{"test": "MFI", "result": "UNKNOWN", "unit": "g/10min"}],
                    "disposition": "SYNTHETIC_PENDING",
                },
            ],
            "note": "disposition is human/QA-authority only; AI never dispositions",
        }
    return {
        **base,  # LIMS
        "fixture_version": 1,
        "records": [
            {
                "sample": "SMP-SYN-0001",
                "matrix": "recycled_polymer",
                "analyses": [{"analyte": "ash_content", "result": "UNKNOWN", "unit": "%"}],
                "status": "SYNTHETIC_REGISTERED",
            },
        ],
        "note": "lab results are evidence inputs; admission is review-gated",
    }


def list_systems() -> list[str]:
    return list(SYSTEMS)
