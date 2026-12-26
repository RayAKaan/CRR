"""Two-way synthetic discovery over current, explicitly linked knowledge revisions.

Functions are reviewed vocabulary keys in each tenant, not free-text similarity.
A candidate is a question for a reviewer. No physical or commercial action follows.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from sqlalchemy.orm import Session

from crr.application_discovery import MAX_PROFILES, _current, _reference
from crr.knowledge_model import KnowledgeEntry
from crr.recipient_screen import Amount, Reading, Record, Report, Text, Tonnes

Key = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{1,47}$")]
VERSION = "resource_v1"


class Common(Record):
    functions: list[Key] = Field(min_length=1, max_length=12)
    aliases: list[Text] = Field(default_factory=list, max_length=16)
    observed: date
    valid_through: date
    jurisdiction: Text
    site: Text | None = None
    evidence: Text
    regulatory_checks: list[Text] = Field(min_length=1, max_length=12)

    @field_validator(
        "available_from", "available_until", "required_on", mode="before", check_fields=False
    )
    @classmethod
    def dates(cls, v):
        return cls.calendar_date(v)

    @model_validator(mode="after")
    def consistent(self):
        if self.observed > self.valid_through or len(set(self.functions)) != len(self.functions):
            raise ValueError("Check validity and unique functional keys.")
        for x in [*self.aliases, *self.regulatory_checks]:
            if not x.isprintable() or x.casefold() in {"unknown", "?", "tbd", "n/a", "-"}:
                raise ValueError("Supply explicit labels.")
        return self


class Resource(Common):
    batch: Text
    origin: Text
    available_t: Tonnes | None = None
    current_sar_per_t: Amount | None = None
    available_from: date | None = None
    available_until: date | None = None
    reports: list[Report] = Field(default_factory=list, max_length=32)

    @model_validator(mode="after")
    def batch_reports(self):
        if (
            self.available_from
            and self.available_until
            and self.available_from > self.available_until
        ):
            raise ValueError("Reversed supply window.")
        if len({r.property_code for r in self.reports}) != len(self.reports):
            raise ValueError("Resolve duplicate properties before screening.")
        for r in self.reports:
            if r.batch != self.batch or r.observed > r.valid_through:
                raise ValueError("Check report batch and dates.")
            if r.unit == "percent" and Decimal(r.value) > 100:
                raise ValueError("Invalid percentage.")
        return self


class Limit(Record):
    property_code: Key
    method: Text
    unit: Text
    bound: Literal["min", "max"]
    value: Reading

    @model_validator(mode="after")
    def percentage(self):
        if self.unit == "percent" and Decimal(self.value) > 100:
            raise ValueError("Invalid percentage.")
        return self


class Use(Common):
    product: Text
    process: list[Text] = Field(max_length=8)
    facility: Text | None = None
    laboratory: Text | None = None
    limits: list[Limit] = Field(min_length=1, max_length=24)
    minimum_t: Tonnes | None = None
    required_on: date | None = None
    permitted_families: list[Text] | None = Field(default=None, min_length=1, max_length=24)
    evidence_needed: list[Text] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def limits_consistent(self):
        seen = {}
        for rule in self.limits:
            code = rule.property_code
            d = seen.setdefault(code, {})
            if rule.bound in d or any(
                (r.method, r.unit) != (rule.method, rule.unit) for r in d.values()
            ):
                raise ValueError("Conflicting limit definitions.")
            d[rule.bound] = rule
            if len(d) == 2 and Decimal(d["min"].value) > Decimal(d["max"].value):
                raise ValueError("Empty property interval.")
        if self.minimum_t is not None and Decimal(self.minimum_t) <= 0:
            raise ValueError("Minimum must be positive.")
        return self


def profile(kind, content):
    if kind not in ("MATERIAL", "APPLICATION"):
        raise ValueError("Only materials and applications have resource profiles.")
    return (Resource if kind == "MATERIAL" else Use).model_validate(content[VERSION])


def _property(rule: Limit, r: Report | None, today: date):
    result = {"required": rule.model_dump(), "reading": r.model_dump(mode="json") if r else None}
    if not r:
        reason = "MISSING"
    elif not r.observed <= today <= r.valid_through:
        reason = "OUT_OF_DATE"
    elif (r.unit, r.method) != (rule.unit, rule.method):
        reason = "INCOMPARABLE"
    else:
        value, error, threshold = map(Decimal, (r.value, r.uncertainty, rule.value))
        lo, hi = value - error, value + error
        if rule.bound == "max":
            reason = "WITHIN" if hi <= threshold else "OUTSIDE" if lo > threshold else "UNCERTAIN"
        else:
            reason = "WITHIN" if lo >= threshold else "OUTSIDE" if hi < threshold else "UNCERTAIN"
    return {**result, "result": reason}


def compare(
    material: KnowledgeEntry, resource: Resource, application: KnowledgeEntry, use: Use, today: date
):
    """Every function declared by the use must be present. No family inference."""
    if not set(use.functions) <= set(resource.functions):
        return None
    conflicts: list[str] = []
    missing: list[str] = []

    def require(name, actual, expected):
        if expected is not None:
            if actual is None or not str(actual).strip():
                missing.append(name)
            elif actual != expected:
                conflicts.append(name)

    require("jurisdiction", resource.jurisdiction, use.jurisdiction)
    if use.permitted_families and material.family not in use.permitted_families:
        conflicts.append("family")
    for key in ("subfamily", "grade", "physical_form", "material_condition"):
        require(key, getattr(material, key), getattr(application, key))
    if resource.available_t is None:
        if use.minimum_t:
            missing.append("available_t")
    elif Decimal(resource.available_t) <= 0 or Decimal(resource.available_t) < Decimal(
        use.minimum_t or 0
    ):
        conflicts.append("available_t")
    when = use.required_on or today
    if (
        when < today
        or (resource.available_until and resource.available_until < when)
        or (resource.available_from and resource.available_from > when)
    ):
        conflicts.append("availability")
    elif use.required_on and not (resource.available_from and resource.available_until):
        missing.append("availability")
    readings = {r.property_code: r for r in resource.reports}
    tests = [_property(rule, readings.get(rule.property_code), today) for rule in use.limits]
    for test in tests:
        if test["result"] != "WITHIN":
            bucket = conflicts if test["result"] == "OUTSIDE" else missing
            bucket.append(test["required"]["property_code"])
    if when > min(resource.valid_through, use.valid_through) or any(
        r.valid_through < when
        for r in resource.reports
        if r.property_code in {limit.property_code for limit in use.limits}
    ):
        missing.append("renew evidence before delivery")
    return {
        "material": reference(material, resource),
        "application": reference(application, use),
        "product": use.product,
        "functions": use.functions,
        "process": use.process,
        "facility": use.facility,
        "laboratory": use.laboratory,
        "status": "CONFLICT" if conflicts else "MISSING_INPUT" if missing else "INVESTIGATE",
        "checks": tests,
        "conflicts": sorted(set(conflicts)),
        "missing": sorted(set(missing)),
        "evidence_needed": use.evidence_needed,
        "regulatory_checks": sorted(set(resource.regulatory_checks + use.regulatory_checks)),
    }


def reference(entry, details):
    return {
        **_reference(entry),
        "title": entry.title,
        "source": entry.source_identity,
        "source_revision": entry.source_revision,
        "evidence": details.evidence,
        "valid_through": details.valid_through.isoformat(),
        "family": entry.family,
    }


def _valid(row, today):
    if not all(x and x.strip() for x in (row.source_identity, row.source_revision, row.title)):
        return None
    try:
        item = profile(row.kind, row.content)
    except (ValueError, KeyError):
        return None
    return item if item.observed <= today <= item.valid_through else None


def catalogue(db: Session, org: str, kind: str, now: datetime, record_id: str | None = None):
    q = _current(org, kind, now).where(KnowledgeEntry.content[VERSION].as_string().is_not(None))
    if record_id is not None:
        q = q.where(KnowledgeEntry.record_id == record_id)
    rows = db.scalars(q.order_by(KnowledgeEntry.entry_id).limit(MAX_PROFILES + 1)).all()
    valid = []
    for row in rows[:MAX_PROFILES]:
        item = _valid(row, now.date())
        if item:
            valid.append((row, item))
    count = min(MAX_PROFILES, len(rows))
    return valid, {
        "scanned": count,
        "invalid_or_inactive": count - len(valid),
        "truncated": len(rows) > MAX_PROFILES,
    }


def discover(db, org, record_id, now):
    for kind, opposite in [("MATERIAL", "APPLICATION"), ("APPLICATION", "MATERIAL")]:
        current, _ = catalogue(db, org, kind, now, record_id)
        if not current:
            continue
        candidates, coverage = catalogue(db, org, opposite, now)
        return screen(current[0], candidates, coverage, now)
    return None


def screen(subject, candidates, coverage, now):
    kind = subject[0].kind
    matches = []
    for other in candidates:
        left, right = (subject, other) if kind == "MATERIAL" else (other, subject)
        match = compare(*left, *right, now.date())
        if match:
            matches.append(match)
    order = {"INVESTIGATE": 0, "MISSING_INPUT": 1, "CONFLICT": 2}
    return {
        "version": VERSION,
        "synthetic": True,
        "authorization": "NONE",
        "human_review_required": True,
        "authoritative_usable": False,
        "direction": "supply" if kind == "MATERIAL" else "demand",
        "as_of": now.isoformat(),
        "coverage": coverage,
        "subject": reference(*subject),
        "profile": subject[1].model_dump(mode="json"),
        "results": sorted(matches, key=lambda r: order[r["status"]]),
    }
