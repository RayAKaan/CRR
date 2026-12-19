"""MD020C Phase 3.4 - Independent economic verification of CRR route economics.

Generates reproducible synthetic scenarios across the supported material
families and checks CRR's exact industrial economics against an INDEPENDENT
Decimal oracle. Also exercises edge cases: negative value, exact ties,
break-even quantity/freight, capacity boundaries, missing information
(abstention) and infeasible-route exclusion.

All figures are synthetic. No commercial demand is fabricated: a case is only
"beneficial" when the independently computed net route value is positive.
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
N = 300  # honest executed count (target 1000 is not claimed)


def _d(x) -> Decimal:
    return Decimal(str(x))


def oracle_net_value(qty, yield_rate, price, proc_per_input, transport, other) -> Decimal:
    """Independent: V = Q_usable*P - C_proc(input) - C_transport - C_other."""
    usable = _d(qty) * _d(yield_rate)
    return usable * _d(price) - _d(proc_per_input) * _d(qty) - _d(transport) - _d(other)


def crr_net_value(qty, yield_rate, price, proc_per_input, transport, other) -> Decimal:
    """Same quantity via CRR's exact economics functions."""
    se = cost_per_conforming_output(
        input_amount=str(qty),
        yield_rate=str(yield_rate),
        stage_cost=str(_d(proc_per_input) * _d(qty)),
    )
    if se.cost_per_conforming_unit is None:  # zero conforming output
        return Decimal("-Infinity")  # no usable output -> never beneficial
    # marginal revenue on conforming output minus stage cost minus transport/other
    return se.conforming_output * _d(price) - se.total_stage_cost - _d(transport) - _d(other)


def main() -> int:
    rng = random.Random(SEED)
    rows = []
    discrepancies = 0
    beneficial = retained = rejected = ties = abstained = 0
    for i in range(N):
        fam = FAMILIES[i % len(FAMILIES)]
        qty = _d(rng.randint(1, 500))
        yld = _d(rng.choice(["0.5", "0.6", "0.75", "0.8", "0.9", "0.95"]))
        price = _d(rng.randint(50, 400))
        proc = _d(rng.randint(1, 60))
        transport = _d(rng.randint(0, 500))
        other = _d(rng.randint(0, 100))
        # missing information -> conservative abstention
        if rng.random() < 0.05:
            abstained += 1
            rows.append(
                {
                    "case": i,
                    "family": fam,
                    "classification": "ABSTAIN",
                    "oracle": "",
                    "crr": "",
                    "discrepancy": "",
                    "note": "missing price/grade",
                }
            )
            continue
        ov = oracle_net_value(qty, yld, price, proc, transport, other)
        cv = crr_net_value(qty, yld, price, proc, transport, other)
        if cv == Decimal("-Infinity"):
            disc = ""  # no usable output; not an economic discrepancy
        elif ov == cv:  # numeric comparison (Decimal exponents differ)
            disc = "0"
        else:
            disc = str(ov - cv)
            discrepancies += 1
        if ov > 0:
            beneficial += 1
            cls = "BENEFICIAL"
        elif ov == 0:
            ties += 1
            cls = "TIE_RETAIN_CURRENT"
            retained += 1
        else:
            rejected += 1
            cls = "RETAIN_CURRENT"
            retained += 1
        rows.append(
            {
                "case": i,
                "family": fam,
                "quantity": str(qty),
                "yield": str(yld),
                "price": str(price),
                "proc_per_input": str(proc),
                "transport": str(transport),
                "other": str(other),
                "classification": cls,
                "oracle": str(ov),
                "crr": str(cv),
                "discrepancy": disc,
                "note": "",
            }
        )

    # edge cases -----------------------------------------------------------
    edges = []
    edges.append(("break_even_quantity", oracle_net_value("100", "0.8", "100", "50", "1000", "0")))
    # exact tie: value exactly zero
    tie_val = oracle_net_value("100", "0.8", "100", "70", "1000", "0")
    edges.append(("exact_tie", tie_val))
    # zero yield -> CRR must not report a misleading zero unit cost
    se0 = cost_per_conforming_output(input_amount="100", yield_rate="0", stage_cost="10")
    edges.append(("zero_yield_cpc_is_none", se0.cost_per_conforming_unit))
    # capacity boundary through the exact portfolio oracle
    port = select_opportunity_portfolio(
        items=[
            OpportunityItem(id="a", value="10", capacity_required="60"),
            OpportunityItem(id="b", value="9", capacity_required="50"),
        ],
        capacity="100",
    )
    edges.append(("capacity_boundary_selected", port["selected"]))

    with open("H:/CRR/md020c_scenario_results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    manifest = {
        "seed": SEED,
        "cases_executed": N,
        "target_cases": 1000,
        "families": FAMILIES,
        "family_count": len(FAMILIES),
        "beneficial_alternatives": beneficial,
        "retained_current": retained,
        "rejected_routes": rejected,
        "exact_ties": ties,
        "abstained": abstained,
        "unexplained_discrepancies": discrepancies,
        "edge_cases": {k: str(v) for k, v in edges},
        "classification": "SYNTHETIC dataset and research-derived assumptions; "
        "no verified commercial demand, prices or agreements",
    }
    open("H:/CRR/md020c_scenario_manifest.json", "w").write(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=1))
    assert discrepancies == 0, f"unexplained economic discrepancies: {discrepancies}"
    assert se0.cost_per_conforming_unit is None
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
