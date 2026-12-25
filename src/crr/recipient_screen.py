"""Synthetic supplier decision for one indivisible lot and direct delivery quotes.

This is a screening calculation, never an offer, allocation or approval to ship.
All money is SAR. Price and handling are per tonne; freight and QA are per lot.
"""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from io import StringIO
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
)

from crr.application_discovery import ApplicationProfile
from crr.domain.errors import DomainError
from crr.industrial_economics import participant_economics

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
# Strings on the wire avoid binary floats, exponent bombs and non-finite decimals.
Amount = Annotated[str, Field(pattern=r"^[0-9]{1,9}(\.[0-9]{1,2})?$")]
Tonnes = Annotated[str, Field(pattern=r"^[0-9]{1,8}(\.[0-9]{1,3})?$")]
Reading = Annotated[str, Field(pattern=r"^[0-9]{1,9}(\.[0-9]{1,6})?$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator(
        "observed", "valid_through", "quote_through", mode="before", check_fields=False
    )
    @classmethod
    def calendar_date(cls, value):
        if value is not None and not isinstance(value, date):
            if (
                not isinstance(value, str)
                or len(value) != 10
                or date.fromisoformat(value).isoformat() != value
            ):
                raise ValueError("Use YYYY-MM-DD.")
        return value

    @field_validator("*", mode="before")
    @classmethod
    def printable(cls, value):
        if isinstance(value, str) and not value.isprintable():
            raise ValueError("Expected a single line of text.")
        return value

    @field_validator("*", mode="after")
    @classmethod
    def no_placeholder(cls, value):
        if isinstance(value, str) and value.casefold() in {
            "unknown",
            "unspecified",
            "tbd",
            "n/a",
            "na",
            "none",
            "null",
            "?",
            "-",
        }:
            raise ValueError("Supply an explicit value or leave an optional field blank.")
        return value


class Lot(Record):
    batch: Text
    family: Text
    subfamily: Text
    grade: Text
    physical_form: Text
    tonnes: Tonnes
    current_net_sar: Annotated[str, Field(pattern=r"^-?[0-9]{1,14}(\.[0-9]{1,2})?$")]

    @field_validator("tonnes")
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("Quantity must be positive.")
        return value


class Report(Record):
    issuer: Text
    reference: Text
    batch: Text
    method: Text
    property_code: Text
    unit: Text
    value: Reading
    uncertainty: Reading
    observed: date
    valid_through: date


class Recipient(Record):
    recipient: Text
    site: Text
    application: Text
    specification: Text
    family: Text
    subfamily: Text
    grade: Text
    physical_form: Text
    capacity_t: Tonnes | None
    price_sar_t: Amount | None
    handling_sar_t: Amount | None
    freight_sar: Amount | None
    qa_sar: Amount | None
    quote_through: date | None
    property_code: Text
    unit: Text
    method: Text
    bound: Literal["min", "max"]
    limit: Reading

    def profile(self) -> ApplicationProfile:
        return ApplicationProfile(
            subfamily=self.subfamily,
            grade=self.grade,
            physical_form=self.physical_form,
            processing_steps=[],
            evidence_needed=[self.property_code],
        )


COLUMNS = list(Recipient.model_fields)
MAX_RECIPIENTS = 25


def parse_recipients(raw: str) -> list[Recipient]:
    if len(raw.encode()) > 64_000:
        raise DomainError("Recipient CSV exceeds 64000 bytes.")
    reader = csv.reader(StringIO(raw.removeprefix("\ufeff"), newline=""), strict=True)
    rows: list[Recipient] = []
    seen = set()
    try:
        if next(reader, None) != COLUMNS:
            raise DomainError("Use the template column names and order, without duplicates.")
        for fields in reader:
            if not fields:
                continue
            if len(rows) >= MAX_RECIPIENTS:
                raise DomainError("Use at most 25 recipient quotes per comparison.")
            if len(fields) != len(COLUMNS):
                raise DomainError(f"Line {reader.line_num} has the wrong number of columns.")
            try:
                row = Recipient.model_validate(
                    dict(zip(COLUMNS, [v.strip() or None for v in fields], strict=True))
                )
            except ValidationError as exc:
                bad = ", ".join(str(e["loc"][0]) for e in exc.errors())
                raise DomainError(f"Check line {reader.line_num} fields {bad}.") from None
            key = (row.recipient.casefold(), row.site.casefold(), row.application.casefold())
            if key in seen:
                raise DomainError(
                    f"Duplicate recipient, site and application on line {reader.line_num}."
                )
            seen.add(key)
            rows.append(row)
    except csv.Error as exc:
        raise DomainError(f"Malformed CSV near line {reader.line_num}.") from exc
    if not rows:
        raise DomainError("Add at least one recipient.")
    return rows


def blockers(lot: Lot, quote: Recipient, report: Report | None, today: date) -> list[str]:
    problems = []
    for name in ("family", "subfamily", "grade", "physical_form"):
        if getattr(lot, name) != getattr(quote, name):
            problems.append(f"{name.upper()}_MISMATCH")
    for name in (
        "capacity_t",
        "price_sar_t",
        "handling_sar_t",
        "freight_sar",
        "qa_sar",
        "quote_through",
    ):
        if getattr(quote, name) is None:
            problems.append(f"MISSING_{name.upper()}")
    if quote.quote_through and today > quote.quote_through:
        problems.append("QUOTE_EXPIRED")
    if quote.capacity_t and Decimal(quote.capacity_t) < Decimal(lot.tonnes):
        problems.append("INSUFFICIENT_CAPACITY")
    if not report:
        return [*problems, "LAB_REPORT_REQUIRED"]
    if report.batch != lot.batch:
        problems.append("BATCH_MISMATCH")
    if report.observed > today:
        problems.append("FUTURE_OBSERVATION")
    if report.valid_through < today:
        problems.append("REPORT_EXPIRED")
    for name in ("method", "property_code", "unit"):
        if getattr(report, name) != getattr(quote, name):
            problems.append(f"{name.upper()}_MISMATCH")
    if problems:
        return problems
    value, uncertainty, limit = map(Decimal, (report.value, report.uncertainty, quote.limit))
    if (quote.bound == "max" and value + uncertainty > limit) or (
        quote.bound == "min" and value - uncertainty < limit
    ):
        return ["LIMIT_NOT_MET_WITH_UNCERTAINTY"]
    return []


def economics(lot: Lot, quote: Recipient) -> dict[str, str]:
    if None in (quote.price_sar_t, quote.handling_sar_t, quote.freight_sar, quote.qa_sar):
        raise DomainError("Incomplete economics.")
    qty = Decimal(lot.tonnes)
    freight = Decimal(str(quote.freight_sar))
    qa = Decimal(str(quote.qa_sar))
    terms = participant_economics(
        perspective="SUPPLIER",
        conforming_output=qty,
        price_per_unit=quote.price_sar_t,
        unit_cost=quote.handling_sar_t,
        fixed_cost=freight + qa,
    )
    delta = terms.margin - Decimal(lot.current_net_sar)
    # Keep the exact delta for ranking, including sub-halala differences.
    return {
        k: format(v, "f")
        for k, v in {
            "gross_sar": terms.revenue,
            "handling_sar": qty * Decimal(str(quote.handling_sar_t)),
            "freight_sar": freight,
            "qa_sar": qa,
            "net_sar": terms.margin,
            "delta_sar": delta,
            "break_even_freight_sar": freight + delta,
        }.items()
    }


def decision(rows: list[dict]) -> dict:
    eligible = [r for r in rows if r["economics"] is not None]
    if not eligible:
        return {"outcome": "ABSTAIN", "best_ids": []}
    best = max(Decimal(r["economics"]["delta_sar"]) for r in eligible)
    if best < 0:
        return {"outcome": "KEEP_CURRENT", "best_ids": ["current"]}
    winners = [
        r["qualification_id"] for r in eligible if Decimal(r["economics"]["delta_sar"]) == best
    ]
    if best == 0:
        winners.insert(0, "current")
    return {"outcome": "TIE" if len(winners) > 1 else "HIGHER_NET", "best_ids": winners}
