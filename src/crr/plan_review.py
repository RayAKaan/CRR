"""Read models for the invited preview. Allocation and eligibility come only from solve."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal as D

from crr.intake import DIGITS
from crr.network_planning import Network


@dataclass(frozen=True)
class Projection:
    plan: Network
    report: dict

    @property
    def best(self):
        return self.report["best"]

    @property
    def selected(self):
        return [row for row in self.report["options"] if row["id"] in self.best["selected"]]

    def usage(self):
        """Solver feasibility uses input tonnes at plants and base output at buyers."""
        plants = defaultdict(D)
        needs = defaultdict(D)
        bids = {b.name: b for b in self.plan.bids}
        for row in self.selected:
            bid = bids[row["id"]]
            plants[bid.processor] += D(row["base"]["input_t"])
            needs[bid.application_id] += D(row["base"]["output_t"])
        return plants, needs

    def exclusions(self, row):
        if row["blockers"]:
            return row["blockers"]
        if row["status"] != "ROBUST":
            return [row["status"]]
        if row["id"] in self.best["selected"]:
            return []
        plant, need = self.usage()
        bid = next(b for b in self.plan.bids if b.name == row["id"])
        reasons = []
        if any(set(r["lots"]).intersection(row["lots"]) for r in self.selected):
            reasons.append("TAKEN")
        for p in self.plan.plants:
            if p.processor == bid.processor and plant[p.processor] + D(row["base"]["input_t"]) > D(
                p.capacity_t
            ):
                reasons.append(
                    "PLANT_FULL" if D(row["base"]["input_t"]) <= D(p.capacity_t) else "PLANT_SMALL"
                )
        for n in self.plan.needs:
            if n.application_id == bid.application_id and need[n.application_id] + D(
                row["base"]["output_t"]
            ) > D(n.demand_t):
                reasons.append(
                    "DEMAND_FULL" if D(row["base"]["output_t"]) <= D(n.demand_t) else "DEMAND_SMALL"
                )
        return reasons or ["ALTERNATIVE"]

    def material_names(self):
        return {
            item["material_id"]: item["material"]["title"]
            for row in self.report["options"]
            for item in row["reviews"]
        }

    def changes(self, original):
        """Compare by immutable identity, never by the position of a bid."""
        for group, identifier, fields in [
            ("plants", "processor", ("capacity_t", "extra_t")),
            ("needs", "application_id", ("demand_t",)),
            (
                "bids",
                "name",
                (
                    "price_sar_input_t",
                    "dispatch_sar",
                    "observed",
                    "quote_through",
                    "quote_reference",
                    "max_input_t",
                    "max_output_t",
                ),
            ),
        ]:
            index = {getattr(x, identifier): x for x in getattr(original, group)}
            for item in getattr(self.plan, group):
                key = getattr(item, identifier)
                for field in fields:
                    before = getattr(index[key], field)
                    after = getattr(item, field)
                    if field not in ("observed", "quote_through", "quote_reference"):
                        before, after = D(before), D(after)
                    if before != after:
                        yield getattr(item, "buyer", key), field, str(before), str(after)


# The same whitelist drives the form and the reconstruction of a proposed version.
EDITABLE = {
    "plants": ("capacity_t", "extra_t"),
    "needs": ("demand_t",),
    "bids": ("price_sar_input_t", "dispatch_sar", "quote_through"),
}


def amend(original, values):
    data = original.model_dump(mode="json")
    for group, keys in EDITABLE.items():
        for i, item in enumerate(data[group]):
            for k in keys:
                item[k] = values[f"{k}_{i}"].strip().translate(DIGITS)
    return Network.model_validate(data)
