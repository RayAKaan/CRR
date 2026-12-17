"""Map the 20 launch financial-qualification cases through the actual Value Scan
service and export adapter outputs for verify_cases.py.

Usage:
    python scripts/value_scan_cases.py <package-dir> [out.json]

The package dir must contain cases.json. This script does NOT contain answers:
it builds genuine ValueScanInput values from the documented input order
(CASES.txt), runs crr.value_scan.evaluate, and writes
[{id, winner, uplift_sar}] for independent verification.
"""
from __future__ import annotations

import json
import os
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from crr.value_scan import ValueScanInput, evaluate


def to_inputs(row: list) -> ValueScanInput:
    """CASES.txt order: tonnes, baseline, direct, sorted price, yield %, sorting,
    freight (null=unknown), residue, capacity accepted tonnes, grade ok, quote valid."""
    t, b, d, p, y, s, h, r, cap, grade, valid = row
    return ValueScanInput(
        monthly_tonnes=Decimal(str(t)),
        baseline_net_per_tonne=Decimal(str(b)),
        direct_net_per_tonne=None if d is None else Decimal(str(d)),
        sorted_price_per_accepted_tonne=Decimal(str(p)),
        yield_percent=Decimal(str(y)),
        sorting_per_input_tonne=Decimal(str(s)),
        freight_per_lot=None if h is None else Decimal(str(h)),
        residue_per_rejected_tonne=Decimal(str(r)),
        capacity_accepted_tonnes=None if cap is None else Decimal(str(cap)),
        grade_accepted=bool(grade),
        sorted_quote_valid=bool(valid),
    )


def main() -> int:
    if len(sys.argv) < 2:
        raise SystemExit("usage: value_scan_cases.py <package-dir> [out.json]")
    package = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else package / "actual.json"
    cases = json.loads((package / "cases.json").read_text(), parse_float=Decimal)
    rows = []
    for case in cases:
        result = evaluate(to_inputs(case["inputs"]))
        rows.append(
            {
                "id": case["id"],
                "winner": "/".join(result.winners),
                "uplift_sar": str(result.uplift),
            }
        )
    out.write_text(json.dumps(rows, indent=2, default=str))
    ok = sum(1 for c, r in zip(cases, rows) if r["winner"] == c["winner"]
             and Decimal(r["uplift_sar"]) == Decimal(str(c["uplift_sar"])))
    print(f"{ok}/{len(cases)} cases match the key through the actual engine -> {out}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
