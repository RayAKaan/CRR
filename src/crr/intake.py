"""Local JEV intake task. Hints have no write authority or network dependency."""

import csv
import json
import re
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from io import StringIO
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from crr.models import WorkspaceDraft

TASK = "intake-v1"
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫۰۱۲۳۴۵۶۷۸۹", "0123456789.0123456789")
MASS = re.compile(
    r"(?<![\w.,+\-−٫٬/–—])([0-9]{1,11}(?:\.[0-9]{1,6})?)[^\S\r\n]*"
    r"(kilograms?|kg|كغ|كجم|كيلوغرام|طنًا|طناً|طن|أطنان|tonnes?|t)(?![\w/])",
    re.I,
)


def tonnes(number, unit):
    raw = number.strip().translate(DIGITS)
    if unit not in ("t", "kg") or not re.fullmatch(r"[0-9]{1,11}(?:\.[0-9]{1,6})?", raw):
        raise ValueError
    value = Decimal(raw) / (1000 if unit == "kg" else 1)
    if not 0 < value < 100000000 or value != value.quantize(Decimal(".001")):
        raise ValueError
    return format(value.normalize(), "f")


class Draft(BaseModel):
    need: bool
    sample: bool = False
    note: str = Field(default="", max_length=4096)
    name: str = Field(default="", max_length=120)
    amount: str = Field(default="", max_length=24)
    unit: Literal["t", "kg"] = "t"
    batch: str = Field(default="", max_length=80)
    site: str = Field(default="", max_length=80)
    profile: str = ""
    corrections: dict[str, str] = {}
    language: Literal["en", "ar"]
    task: str = TASK

    @property
    def mass(self):
        return tonnes(self.amount, self.unit) if self.amount else None


def infer_mass(note):
    # Only one unqualified numerical expression on the description line. Lab
    # readings and other lines remain source material, never silently added.
    raw = note.translate(DIGITS)
    matches = list(MASS.finditer(raw))
    if len(matches) != 1:
        return None
    m = matches[0]
    # Other units on separate lines can be competing totals. Percentage and
    # concentration measurements are reviewed independently of the quantity.
    if re.search(r"\d\s*(?:lb[s]?|pounds?|tons?|g|grams?|رطل|غرام)\b", raw, re.I):
        return None
    line = raw[raw.rfind("\n", 0, m.start()) + 1 : m.start()] + raw[m.end() :].split("\n")[0]
    if re.search(
        r"[\d~±≈<>?/−–—]|(?:^|\s)[+-]\s*$|\b(?:"
        r"about|roughly|approximately|around|up to|not|or|حوالي|تقريبا|أو|ليس|بين|"
        r"less than|more than|at least|at most|approx|min|max|أقل|أكثر|نحو)\b",
        line,
        re.I,
    ):
        return None
    unit = "kg" if m[2].lower().startswith(("k", "ك")) else "t"
    try:
        tonnes(m[1], unit)
    except ValueError:
        return None
    return m[1], unit, note[m.start() : m.end()]


def suggest(draft, records, translations):
    """Return exact spans, even when more than one permitted name matches."""
    text = draft.name or draft.note
    for row, profile in records:
        if row.kind != ("APPLICATION" if draft.need else "MATERIAL"):
            continue
        aliases = [row.title, *profile.aliases]
        if draft.sample:
            aliases.append(translations.get(row.title, row.title))
        for label in sorted(aliases, key=len, reverse=True):
            hit = re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", text, re.I)
            if hit:
                yield row.record_id, hit.group()
                break


def owner(p):
    return select(WorkspaceDraft).where(
        WorkspaceDraft.organization_id == p.organization_id, WorkspaceDraft.actor_id == p.actor_id
    )


def recent(db, p, limit=3, offset=0):
    return db.scalars(
        owner(p)
        .order_by(WorkspaceDraft.updated_at.desc(), WorkspaceDraft.id)
        .offset(offset)
        .limit(limit)
    ).all()


def load(db, p, key):
    if re.fullmatch("[a-f0-9]{32}", key):
        return db.scalar(owner(p).where(WorkspaceDraft.id == key))


def save(db, p, draft, record=None):
    if record is None:
        record = WorkspaceDraft(organization_id=p.organization_id, actor_id=p.actor_id)
        db.add(record)
    record.payload = draft.model_dump()
    record.updated_at = datetime.now(UTC)
    return record


def parse_rows(text, need, language):
    """Validate the complete paste before creating any rows."""
    reader = csv.reader(StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
    items = []
    seen = set()
    try:
        if next(reader, None) != ["name", "amount", "unit", "batch"]:
            raise ValueError
        for row in reader:
            name, amount, unit, batch = (v.strip() for v in row)
            if not name or not batch or batch.casefold() in seen or len(items) >= 25:
                raise ValueError
            if any(
                not v.isprintable() or v.startswith(("=", "+", "-", "@")) for v in [name, batch]
            ):
                raise ValueError
            tonnes(amount, unit)
            items.append(
                Draft(
                    name=name, amount=amount, unit=unit, batch=batch, need=need, language=language
                )
            )
            seen.add(batch.casefold())
        if not items:
            raise ValueError
    except (csv.Error, ValidationError, ValueError):
        raise ValueError(max(1, reader.line_num)) from None
    return items


def create_once(db, p, items, token):
    """A browser retry gets the original draft, even after a subsequent edit."""
    nonce = token if re.fullmatch("[a-f0-9]{32}", token) else uuid4().hex
    seed = json.dumps(
        [p.organization_id, p.actor_id, nonce, [d.model_dump() for d in items]], sort_keys=True
    )
    keys = [sha256(f"{i}:{seed}".encode()).hexdigest()[:32] for i in range(len(items))]
    if load(db, p, keys[0]) is None:
        for key, draft in zip(keys, items, strict=True):
            record = save(db, p, draft)
            record.id = key
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if load(db, p, keys[0]) is None:
                raise
    return keys[0]


def note_fields(note):
    """Single explicit source values only. Keep ambiguous mentions for manual review."""
    fields = {}
    for key, label in (
        ("batch", r"batch(?: id)?|lot(?: id)?|دفعة|رقم الدفعة"),
        ("site", r"site|location|الموقع|موقع"),
    ):
        hits = re.findall(
            rf"^(?:{label})[ \t]*[:：][ \t]*(.*)$",
            "\n".join(line.strip() for line in note.splitlines()),
            re.I | re.M,
        )
        if len(hits) == 1:
            value = hits[0].strip()
            if re.fullmatch(r"[\w][\w .-]{0,79}", value) and value.casefold() not in {
                "unknown",
                "غير معروف",
                "none",
            }:
                fields[key] = value
    return fields


def evidence_order(item):
    return (
        {"INVESTIGATE": 0, "MISSING_INPUT": 1, "CONFLICT": 2}[item["status"]],
        len(item["conflicts"]),
        len(item["missing"]),
    )
