"""Exact, one-period selection over explicitly quoted synthetic bundles."""

from collections import defaultdict
from datetime import date
from decimal import Decimal as D
from decimal import localcontext

from pydantic import Field, StrictBool, model_validator

from crr.opportunity_planner import Route, Supply, evaluate, money
from crr.recipient_screen import Record, Text, Tonnes


class Lot(Supply):
    supplier: Text


class Plant(Record):
    processor: Text
    capacity_t: Tonnes
    extra_t: Tonnes


class Need(Record):
    buyer: Text
    application_id: Text
    demand_t: Tonnes


class Bid(Route):
    processor: Text
    lots: list[Text] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def bundle(self):
        if len(set(self.lots)) != len(self.lots) or (len(self.lots) > 1 and not self.shared):
            raise ValueError("Require distinct batches and shared transport for a pool.")
        return self


class Network(Record):
    demo: StrictBool
    lots: list[Lot] = Field(min_length=1, max_length=16)
    plants: list[Plant] = Field(min_length=1, max_length=8)
    needs: list[Need] = Field(min_length=1, max_length=16)
    bids: list[Bid] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def references(self):
        def ids(items):
            if len(set(s.casefold() for s in items)) != len(items):
                raise ValueError("Repeated network identifier.")
            return set(items)

        lots = ids([x.material_id for x in self.lots])
        plants = ids([x.processor for x in self.plants])
        needs = ids([x.application_id for x in self.needs])
        ids([x.name for x in self.bids])
        ids([x.quote_reference for x in self.bids])
        for b in self.bids:
            if not (set(b.lots) <= lots and b.processor in plants and b.application_id in needs):
                raise ValueError("Unknown batch, plant or demand.")
        return self


def select(candidates, capacity, demand, greedy=False):
    """Depth first search with a positive suffix bound. Equal optima retain a tie count."""
    ordered = sorted(candidates, key=lambda x: (-x["gain"], x["name"]))
    suffix = [D(0)] * (len(ordered) + 1)
    for i in reversed(range(len(ordered))):
        suffix[i] = suffix[i + 1] + ordered[i]["gain"]
    best = D(-1)
    winners = []
    ties = 0

    def visit(i, used, plants, buyers, total, chosen):
        nonlocal best, winners, ties
        if total + suffix[i] < best:
            return
        if i == len(ordered):
            if total > best:
                best, winners, ties = total, chosen, 1
            elif total == best:
                ties += 1
            return
        x = ordered[i]
        p, k = x["plant"], x["need"]
        intake = plants.get(p, D(0)) + x["input"]
        output = buyers.get(k, D(0)) + x["output"]
        if not used.intersection(x["lots"]) and intake <= capacity[p] and output <= demand[k]:
            visit(
                i + 1,
                used.union(x["lots"]),
                plants | {p: intake},
                buyers | {k: output},
                total + x["gain"],
                chosen + [x["name"]],
            )
            if greedy:
                return
        visit(i + 1, used, plants, buyers, total, chosen)

    visit(0, set(), {}, {}, D(0), [])
    return dict(downside_sar=money(best), selected=winners, equal_optima=ties)


def solve(body: Network, library, today):
    with localcontext() as context:
        context.prec = 80
        return _solve(body, library, today)


def _solve(body, library, today):
    records = {r.record_id: (r, p) for r, p in library}
    lots = {x.material_id: x for x in body.lots}
    needs = {x.application_id: x for x in body.needs}
    capacity = {x.processor: D(x.capacity_t) for x in body.plants}
    demand = {k: D(x.demand_t) for k, x in needs.items()}
    for group, kind in ((lots, "MATERIAL"), (needs, "APPLICATION")):
        if any(k not in records or records[k][0].kind != kind for k in group):
            raise LookupError("Current profile unavailable.")
    if len({records[k][1].batch.casefold() for k in lots}) != len(lots):
        raise ValueError("Repeated batch identity.")
    candidates = []
    options = []
    for b in body.bids:
        row = evaluate(b, [lots[k] for k in b.lots], records, today, b.name)
        row.update(
            processor=b.processor,
            buyer=needs[b.application_id].buyer,
            quote=b.quote_reference,
            through=b.quote_through.isoformat(),
        )
        options.append(row)
        if row["status"] != "ROBUST":
            continue
        candidates.append(
            dict(
                name=b.name,
                plant=b.processor,
                need=b.application_id,
                lots=b.lots,
                input=D(row["base"]["input_t"]),
                output=D(row["base"]["output_t"]),
                gain=D(row["adverse"]["joint_delta_sar"]),
            )
        )
    best = select(candidates, capacity, demand)
    greedy = select(candidates, capacity, demand, True)
    value = D(best["downside_sar"])
    gaps = []
    for p in body.plants:
        if D(p.extra_t) == 0:
            continue
        key = p.processor
        trial = select(candidates, capacity | {key: capacity[key] + D(p.extra_t)}, demand)
        gaps.append(
            dict(
                processor=key,
                extra_t=p.extra_t,
                selected=trial["selected"],
                ceiling_sar=money(D(trial["downside_sar"]) - value),
            )
        )
    used = set()
    suppliers = defaultdict(D)
    buyers = defaultdict(D)
    for row in options:
        if row["id"] in best["selected"]:
            used.update(row["lots"])
            for k, v in row["adverse"]["supplier_delta_sar"].items():
                suppliers[lots[k].supplier] += D(v)
            buyers[row["buyer"]] += D(row["adverse"]["buyer_delta_sar"])
    return dict(
        synthetic=True,
        authorization="NONE",
        execution_allowed=False,
        mandatory_review=True,
        as_of=today.isoformat(),
        best=best,
        greedy=greedy,
        improvement_sar=money(value - D(greedy["downside_sar"])),
        retained=sorted(set(lots) - used),
        options=options,
        supplier_sar={k: money(v) for k, v in suppliers.items()},
        buyer_sar={k: money(v) for k, v in buyers.items()},
        capacity_trials=gaps,
    )


def alerts(baseline, current):
    if current is None:
        return ["PROFILE_UNAVAILABLE"]
    notices = []
    if set(current["best"]["selected"]) != set(baseline["selected"]):
        notices.append("PLAN_CHANGED")
    if D(current["best"]["downside_sar"]) < D(baseline["downside_sar"]):
        notices.append("VALUE_DOWN")
    for r in current["options"]:
        if r["blockers"]:
            notices.append("BLOCKED:" + r["id"])
        elif (
            0 <= (date.fromisoformat(r["through"]) - date.fromisoformat(current["as_of"])).days <= 7
        ):
            notices.append("EXPIRING:" + r["id"])
    for trial in current["capacity_trials"]:
        if D(trial["ceiling_sar"]) > 0:
            notices.append("CAPACITY:" + trial["processor"])
    return notices
