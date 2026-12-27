"""Synthetic specification boundary matrix. No real acceptance thresholds."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from crr.knowledge_model import KnowledgeEntry
from crr.resource_paths import Resource, Use, compare

EXAMPLES = Path(__file__).resolve().parents[1] / "src/crr/data/resource_examples.json"
TODAY = date(2026, 12, 26)
FAMILIES = [r["family"] for r in json.loads(EXAMPLES.read_text(encoding="utf-8"))[::2]]


def pair(family):
    rows = json.loads(EXAMPLES.read_text(encoding="utf-8"))
    return [KnowledgeEntry(**r) for r in rows if r["family"] == family]


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize(
    "offset,expected",
    [(-2, "INVESTIGATE"), (-1, "INVESTIGATE"), (0, "MISSING_INPUT"), (1, "CONFLICT")],
)
@pytest.mark.parametrize(
    "case",
    [
        "comparable",
        "different_unit",
        "different_method",
        "expired",
        "future",
        "missing",
        "insufficient",
        "wrong_jurisdiction",
    ],
)
def test_boundary(family, offset, expected, case):
    material, app = pair(family)
    resource = material.content["resource_v1"]
    use = app.content["resource_v1"]
    reading = resource["reports"][0]
    limit = use["limits"][0]
    step = Decimal("0.1") if limit["bound"] == "max" else Decimal("-0.1")
    # Move from safely inside to touching, straddling and fully outside.
    reading["value"] = str(Decimal(limit["value"]) + step * (2 if offset == 1 else offset))
    reading["uncertainty"] = "0.1"
    if case == "different_unit":
        reading["unit"] = "other"
    if case == "different_method":
        reading["method"] = "M2"
    if case == "expired":
        reading["valid_through"] = "2026-12-25"
    if case == "future":
        reading["observed"] = "2026-12-27"
    if case == "missing":
        resource["reports"] = []
    if case == "insufficient":
        resource["available_t"] = "4.999"
    if case == "wrong_jurisdiction":
        use["jurisdiction"] = "other"
    result = compare(material, Resource(**resource), app, Use(**use), TODAY)
    if case in {"insufficient", "wrong_jurisdiction"}:
        expected = "CONFLICT"
    elif case != "comparable":
        expected = "MISSING_INPUT"
    assert result["status"] == expected
    assert result["material"]["source"] == material.source_identity
    assert result["application"]["evidence"] == use["evidence"]


def test_timing_and_explicit_constraints():
    m, a = pair("paper")
    r = m.content["resource_v1"]
    u = a.content["resource_v1"]

    def screen():
        return compare(m, Resource(**r), a, Use(**u), TODAY)

    u["required_on"] = "2026-12-28"
    assert "availability" in screen()["missing"]
    r.update(available_from="2026-12-26", available_until="2026-12-28")
    assert screen()["status"] == "INVESTIGATE"
    r["reports"][0]["valid_through"] = "2026-12-27"
    assert "renew evidence before delivery" in screen()["missing"]
    u["permitted_families"] = ["glass"]
    assert "family" in screen()["conflicts"]
    u["functions"].append("other")
    assert screen() is None


@pytest.mark.parametrize("bad", ["1e6", 1.2, "NaN", "-2", "101", True, "?"])
def test_invalid_percentage(bad):
    r = pair("paper")[0].content["resource_v1"]
    r["reports"][0]["value"] = bad
    with pytest.raises(ValueError):
        Resource(**r)
