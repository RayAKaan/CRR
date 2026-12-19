"""MD020C Phase 3.4 - Independent economic verification (1,000 cases).

300 representative + 700 stress scenarios across all 10 material families.
Every economically computed case compares CRR's exact production functions
against an INDEPENDENT Decimal oracle. Stress categories deliberately shift the
distribution toward adverse conditions, so the overall beneficial rate is NOT a
market claim.

All data is SYNTHETIC. No commercial demand, price or agreement is fabricated as
verified.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from decimal import Decimal

sys.path.insert(0, "src")

from crr.industrial_economics import (
    OpportunityItem,
    cost_per_conforming_output,
    select_opportunity_portfolio,
)

FAMILIES = [
    "date_seeds",
    "hdpe",
    "aluminium",
    "cardboard",
    "glass",
    "wood",
    "copper",
    "textile",
    "food_residue",
    "construction",
]
SEED = 20261215
CATEGORIES = [
    ("representative", 300),
    ("high_transport", 100),
    ("low_demand_pricing", 100),
    ("contamination_quality", 80),
    ("insufficient_capacity", 80),
    ("conversion_losses", 80),
    ("missing_information", 70),
    ("existing_arrangement_superior", 70),
    ("expired_invalid_offers", 50),
    ("break_even_ties", 40),
    ("combined_adverse", 30),
]  # total 1000
D = Decimal


def _d(x) -> Decimal:
    return Decimal(str(x))


def oracle(qty, y, price, proc, transport, other, rej="0") -> Decimal:
    usable = _d(qty) * _d(y) * (1 - _d(rej))
    return usable * _d(price) - _d(proc) * _d(qty) - _d(transport) - _d(other)


def crr(qty, y, price, proc, transport, other, rej="0") -> Decimal | None:
    se = cost_per_conforming_output(
        input_amount=str(qty),
        yield_rate=str(y),
        rejection_rate=str(rej),
        stage_cost=str(_d(proc) * _d(qty)),
    )
    if se.cost_per_conforming_unit is None:
        return None  # zero conforming output -> no misleading zero unit cost
    return se.conforming_output * _d(price) - se.total_stage_cost - _d(transport) - _d(other)


def main() -> int:
    rng = random.Random(SEED)
    rows: list[dict] = []
    per_cat: dict[str, dict[str, int]] = {}
    discrepancies = 0
    idx = 0
    for cat, count in CATEGORIES:
        st = {"beneficial": 0, "retained": 0, "rejected": 0, "abstained": 0, "ties": 0}
        for _ in range(count):
            fam = FAMILIES[idx % 10]
            idx += 1
            qty = _d(rng.randint(1, 500))
            y = _d(rng.choice(["0.5", "0.6", "0.75", "0.8", "0.9", "0.95"]))
            price = _d(rng.randint(50, 400))
            proc = _d(rng.randint(1, 60))
            transport = _d(rng.randint(0, 500))
            other = _d(rng.randint(0, 100))
            rej = "0"
            current = D("0")
            classification = ""
            expired = False
            capacity_reject = False
            missing = False

            if cat == "representative":
                pass
            elif cat == "high_transport":
                transport = _d(rng.randint(2000, 20000))
            elif cat == "low_demand_pricing":
                price = _d(rng.randint(5, 30))
            elif cat == "contamination_quality":
                y = _d(rng.choice(["0.3", "0.4", "0.5"]))
                rej = rng.choice(["0.1", "0.25", "0.4"])
            elif cat == "insufficient_capacity":
                cap = _d(rng.randint(1, 50))
                port = select_opportunity_portfolio(
                    items=[OpportunityItem(id="r", value="10", capacity_required=str(qty))],
                    capacity=str(cap),
                )
                capacity_reject = port["selected"] == []
            elif cat == "conversion_losses":
                y = _d(rng.choice(["0.2", "0.35", "0.45"]))
                proc = _d(rng.randint(40, 80))
            elif cat == "missing_information":
                missing = rng.random() < 0.7
            elif cat == "existing_arrangement_superior":
                base = oracle(qty, y, price, proc, transport, other)
                current = base * D("1.2") if base > 0 else D("1")
            elif cat == "expired_invalid_offers":
                expired = rng.random() < 0.8
            elif cat == "break_even_ties":
                if rng.random() < 0.5:
                    # exact tie: current == route value
                    current = oracle(qty, y, price, proc, transport, other)
                else:
                    # break-even: price set so net value is exactly zero
                    usable = qty * y
                    if usable > 0:
                        price = (proc * qty + transport + other) / usable
            elif cat == "combined_adverse":
                price = _d(rng.randint(5, 40))
                transport = _d(rng.randint(3000, 15000))
                y = _d("0.3")
                proc = _d(rng.randint(50, 90))

            if missing:
                st["abstained"] += 1
                rows.append(
                    {
                        "case": idx - 1,
                        "category": cat,
                        "family": fam,
                        "classification": "ABSTAIN",
                        "oracle": "",
                        "crr": "",
                        "discrepancy": "",
                        "note": "missing grade/price/quantity",
                    }
                )
                continue
            if expired:
                st["rejected"] += 1
                rows.append(
                    {
                        "case": idx - 1,
                        "category": cat,
                        "family": fam,
                        "classification": "REJECT_EXPIRED_OFFER",
                        "oracle": "",
                        "crr": "",
                        "discrepancy": "",
                        "note": "offer valid_until in the past",
                    }
                )
                continue
            if capacity_reject:
                st["rejected"] += 1
                rows.append(
                    {
                        "case": idx - 1,
                        "category": cat,
                        "family": fam,
                        "classification": "REJECT_INSUFFICIENT_CAPACITY",
                        "oracle": "",
                        "crr": "",
                        "discrepancy": "",
                        "note": "capacity below route requirement",
                    }
                )
                continue

            ov = oracle(qty, y, price, proc, transport, other, rej)
            cv = crr(qty, y, price, proc, transport, other, rej)
            if cv is None:
                disc = ""
            elif ov == cv:
                disc = "0"
            else:
                disc = str(ov - cv)
                discrepancies += 1
            if ov > current:
                cls = "BENEFICIAL"
                st["beneficial"] += 1
            elif ov == current:
                cls = "TIE_RETAIN_CURRENT"
                st["ties"] += 1
                st["retained"] += 1
            else:
                cls = "RETAIN_CURRENT"
                st["retained"] += 1
            rows.append(
                {
                    "case": idx - 1,
                    "category": cat,
                    "family": fam,
                    "quantity": str(qty),
                    "yield": str(y),
                    "price": str(price),
                    "proc_per_input": str(proc),
                    "transport": str(transport),
                    "other": str(other),
                    "rejection": str(rej),
                    "current_value": str(current),
                    "classification": cls,
                    "oracle": str(ov),
                    "crr": str(cv),
                    "discrepancy": disc,
                    "note": "",
                }
            )
        per_cat[cat] = st

    with open("H:/CRR/md020c_scenario_results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    total_beneficial = sum(s["beneficial"] for s in per_cat.values())
    total_rows = sum(
        s["beneficial"] + s["retained"] + s["rejected"] + s["abstained"] for s in per_cat.values()
    )
    manifest = {
        "seed": SEED,
        "cases_executed": len(rows),
        "target_cases": 1000,
        "families": FAMILIES,
        "family_count": len(FAMILIES),
        "per_category": per_cat,
        "overall_beneficial": total_beneficial,
        "overall_executed": total_rows,
        "overall_beneficial_rate": round(total_beneficial / total_rows, 4) if total_rows else 0,
        "unexplained_discrepancies": discrepancies,
        "representative_beneficial_rate": (
            per_cat["representative"]["beneficial"]
            / (
                per_cat["representative"]["beneficial"]
                + per_cat["representative"]["retained"]
                + per_cat["representative"]["rejected"]
                + per_cat["representative"]["abstained"]
            )
        ),
        "stress_vs_representative": "stress categories are deliberately adverse; "
        "their rates are not market estimates",
        "family_logic_note": "all families execute through the same generic CRR "
        "production functions (cost_per_conforming_output, "
        "portfolio oracle); there is no family-specific "
        "production path, so family coverage is a data label, "
        "not distinct industrial qualification",
        "classification": "SYNTHETIC dataset and research-derived assumptions",
    }
    open("H:/CRR/md020c_scenario_manifest.json", "w").write(json.dumps(manifest, indent=2))
    print(
        json.dumps(
            {
                k: manifest[k]
                for k in (
                    "cases_executed",
                    "family_count",
                    "overall_beneficial",
                    "overall_executed",
                    "overall_beneficial_rate",
                    "representative_beneficial_rate",
                    "unexplained_discrepancies",
                )
            },
            indent=1,
        )
    )
    for cat, s in per_cat.items():
        print(
            f"  {cat:26s} beneficial={s['beneficial']:3d} retained={s['retained']:3d} "
            f"rejected={s['rejected']:3d} abstained={s['abstained']:3d} ties={s['ties']}"
        )
    assert discrepancies == 0, f"unexplained economic discrepancies: {discrepancies}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
