"""Read-only screening of synthetic application hypotheses before demand exists.

No buyer, qualification, feasibility, or economic conclusion follows from a match.
The application describes the required *input* to the proposed processing path.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from crr.knowledge_model import KnowledgeEntry

MAX_PROFILES = 100
Label = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=120)
]


class ApplicationProfile(BaseModel):
    """Opt-in content.discovery_v1 contract. Empty processing steps mean direct use."""

    model_config = ConfigDict(extra="forbid", strict=True)
    subfamily: Label
    grade: Label | None = None
    physical_form: Label | None = None
    material_condition: Label | None = None
    processing_steps: list[Label] = Field(max_length=8)
    evidence_needed: list[Label] = Field(min_length=1, max_length=12)


def _current(org: str, kind: str, now: datetime):
    # Select latest before filtering state/family so withdrawal or reclassification
    # never resurrects an older synthetic revision.
    newer = aliased(KnowledgeEntry)
    return select(KnowledgeEntry).where(
        KnowledgeEntry.organization_id == org,
        KnowledgeEntry.kind == kind,
        KnowledgeEntry.state == "SYNTHETIC",
        KnowledgeEntry.effective_from <= now,
        ~select(newer.record_id)
        .where(
            newer.organization_id == org,
            newer.kind == kind,
            newer.entry_id == KnowledgeEntry.entry_id,
            newer.revision > KnowledgeEntry.revision,
        )
        .exists(),
    )


def _reference(entry: KnowledgeEntry) -> dict[str, Any]:
    return {"record_id": entry.record_id, "entry_id": entry.entry_id, "revision": entry.revision}


def _screen(material: KnowledgeEntry, entry: KnowledgeEntry, profile: ApplicationProfile):
    missing, conflicts = [], []
    for name in ("subfamily", "grade", "physical_form", "material_condition"):
        expected = getattr(profile, name)
        if expected is None:
            continue
        actual = getattr(material, name)
        if not actual or not actual.strip():
            missing.append(name)
        elif actual != expected:
            conflicts.append({"field": name, "required": expected, "declared": actual})
    status = "CONFLICT" if conflicts else "MISSING_INPUT" if missing else "INVESTIGATE"
    return {
        "application": _reference(entry),
        "title": entry.title,
        "status": status,
        "processing_steps": profile.processing_steps,
        "missing_fields": missing,
        "conflicts": conflicts,
        "evidence_needed": profile.evidence_needed,
    }


def discover_applications(
    db: Session, *, org: str, material_id: str, now: datetime
) -> dict[str, Any] | None:
    material = db.scalar(
        _current(org, "MATERIAL", now).where(KnowledgeEntry.record_id == material_id)
    )
    if material is None or not material.family or not material.family.strip():
        return None
    rows = db.scalars(
        _current(org, "APPLICATION", now)
        .where(KnowledgeEntry.family == material.family)
        .order_by(KnowledgeEntry.entry_id)
        .limit(MAX_PROFILES + 1)
    ).all()
    results = []
    invalid = 0
    for entry in rows[:MAX_PROFILES]:
        try:
            profile = ApplicationProfile.model_validate(entry.content.get("discovery_v1"))
        except ValidationError:
            invalid += 1
            continue
        results.append(_screen(material, entry, profile))
    return {
        "material": _reference(material),
        "profile_version": "discovery_v1",
        "synthetic": True,
        "authorization": "NONE",
        "authoritative_usable": False,
        "human_review_required": True,
        "disclosure": "Input screening only. No verified buyer, feasibility, savings or approval.",
        "coverage": {
            "family": material.family,
            "scanned": min(len(rows), MAX_PROFILES),
            "skipped_missing_or_invalid_profile": invalid,
            "truncated": len(rows) > MAX_PROFILES,
        },
        "results": results,
    }
