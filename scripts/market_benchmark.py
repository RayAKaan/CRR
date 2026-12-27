"""Paired, offline synthetic review. No provider calls, inference or customer data."""

import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

ARMS = ("incumbent", "manual", "nearest", "spreadsheet", "competitor", "crr", "crr_advisory")


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    case: str = Field(pattern=r"^synthetic-[a-z0-9-]{1,40}$")
    arm: str
    revision: str = Field(min_length=1, max_length=80)
    input_t: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    supplier_change: Decimal = Field(max_digits=14, decimal_places=2)
    buyer_change: Decimal = Field(max_digits=14, decimal_places=2)
    extra_cost: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    minutes: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    disposition: str = Field(pattern="^(switch|keep|abstain)$")

    def score(self):
        if self.disposition != "switch" and (self.supplier_change or self.buyer_change):
            raise ValueError("Cannot credit a route without switching")
        if self.arm == "incumbent" and (self.disposition != "keep" or self.extra_cost):
            raise ValueError("The comparator is the unchanged arrangement")
        return self.supplier_change + self.buyer_change - self.extra_cost


def compare(raw):
    cases = {}
    for data in raw:
        r = Review.model_validate(data)
        case = cases.setdefault(r.case, {})
        if r.arm in case or r.arm not in ARMS:
            raise ValueError("Duplicate or unknown arm")
        case[r.arm] = r
    if not cases or any(
        "incumbent" not in c or "crr" not in c or len({r.input_t for r in c.values()}) != 1
        for c in cases.values()
    ):
        raise ValueError("Each case needs matched tonnes, incumbent and CRR")
    result = {}
    for arm in ARMS:
        paired = [(c[arm], c["crr"]) for c in cases.values() if arm in c]
        if not paired:
            result[arm] = {"paired": 0, "missing": len(cases)}
            continue
        tonnes = sum(a.input_t for a, _ in paired)
        delta = sum(a.score() - b.score() for a, b in paired)
        result[arm] = dict(
            paired=len(paired),
            missing=len(cases) - len(paired),
            revisions=sorted({a.revision for a, _ in paired}),
            tonnes=str(tonnes),
            arm_minus_crr_sar=str(delta),
            delta_per_t=str(round(delta / tonnes, 4)),
            minutes_saved_vs_crr=str(sum(b.minutes - a.minutes for a, b in paired)),
            losses=sum(a.score() < 0 for a, _ in paired),
            one_sided=sum(
                a.disposition == "switch" and min(a.supplier_change, a.buyer_change) <= 0
                for a, _ in paired
            ),
            abstained=sum(a.disposition == "abstain" for a, _ in paired),
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    with parser.parse_args().ledger.open(encoding="utf-8-sig", newline="") as f:
        print(json.dumps(compare(csv.DictReader(f)), indent=2))
