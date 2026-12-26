"""Synthetic, one-period opportunity planning. Planning never reserves or spends."""

from datetime import date
from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as F
from itertools import combinations
from typing import Annotated

from pydantic import Field, StrictBool, model_validator

from crr.genesis_voi import evpi, voi_of_action
from crr.industrial_economics import participant_economics
from crr.recipient_screen import Amount, Record, Text, Tonnes
from crr.resource_paths import compare

Rate = Annotated[str, Field(pattern=r"^(?:0(?:\.[0-9]{1,6})?|1(?:\.0{1,6})?)$")]
Signed = Annotated[str, Field(pattern=r"^-?[0-9]{1,9}(?:\.[0-9]{1,2})?$")]


class Supply(Record):
    material_id: Text
    current_net_sar_t: Signed
    handling_sar_t: Amount


class Route(Record):
    name: Text
    application_id: Text
    quote_reference: Text
    observed: date
    quote_through: date
    price_sar_input_t: Amount
    avoided_sar_output_t: Amount
    yield_rate: Rate
    adverse_yield: Rate
    adverse_avoided_sar_output_t: Amount
    processing_sar_input_t: Amount
    residual_sar_t: Amount
    distance_km: Amount
    haul_sar_t_km: Amount
    dispatch_sar: Amount
    mandatory_qa_sar: Amount
    investment_sar: Amount
    min_input_t: Tonnes
    max_input_t: Tonnes
    max_output_t: Tonnes
    shared: StrictBool

    @model_validator(mode="after")
    def check_terms(self):
        if self.observed > self.quote_through:
            raise ValueError("Quote ends before issue.")
        if D(self.yield_rate) <= 0 or D(self.adverse_yield) > D(self.yield_rate):
            raise ValueError("Use a positive yield and no higher adverse yield.")
        if D(self.adverse_avoided_sar_output_t) > D(self.avoided_sar_output_t):
            raise ValueError("Adverse avoided cost cannot exceed base.")
        if D(self.min_input_t) > D(self.max_input_t):
            raise ValueError("Minimum exceeds capacity.")
        return self


class Probe(Record):
    name: Text
    cost_sar: Amount
    pass_given_base: Rate
    pass_given_adverse: Rate


class Information(Record):
    basis: Text
    base_probability: Rate
    budget_sar: Amount
    probes: list[Probe] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def distinct(self):
        if len({p.name.casefold() for p in self.probes}) != len(self.probes):
            raise ValueError("Duplicate investigation.")
        return self


class Plan(Record):
    demo: StrictBool
    supplies: list[Supply] = Field(min_length=1, max_length=5)
    routes: list[Route] = Field(min_length=1, max_length=6)
    information: Information | None = None

    @model_validator(mode="after")
    def unique(self):
        if len({s.material_id for s in self.supplies}) != len(self.supplies):
            raise ValueError("Duplicate lot.")
        if len({r.name.casefold() for r in self.routes}) != len(self.routes):
            raise ValueError("Duplicate route.")
        return self


def money(x):
    return format(x, "f")


def ratio(n, d):
    return str(F(n) / F(d)) if d > 0 else None


def economics(route, pool, adverse=False):
    """pool = [(supply, tonnes)]. Returns exact decimal strings and rational thresholds."""
    with localcontext() as ctx:
        ctx.prec = 80
        tonnes = sum(t for _, t in pool)
        price = D(route.price_sar_input_t)
        y = D(route.adverse_yield if adverse else route.yield_rate)
        avoided = D(route.adverse_avoided_sar_output_t if adverse else route.avoided_sar_output_t)
        output = tonnes * y
        residual = D(route.residual_sar_t)
        fixed = D(route.dispatch_sar) + D(route.investment_sar) + D(route.mandatory_qa_sar)
        transport = D(route.haul_sar_t_km) * tonnes
        haul = transport * D(route.distance_km)
        process = D(route.processing_sar_input_t) * tonnes
        waste = (tonnes - output) * residual
        cost = process + haul + fixed + waste
        supplier = {}
        incumbent = D(0)
        floor = D("-1000000000")
        for supply, t in pool:
            current = D(supply.current_net_sar_t)
            handling = D(supply.handling_sar_t)
            net = participant_economics(
                perspective="SUPPLIER",
                conforming_output=t,
                price_per_unit=price,
                unit_cost=handling,
            ).margin
            supplier[supply.material_id] = net - current * t
            incumbent += (current + handling) * t
            floor = max(floor, current + handling)
        buyer = participant_economics(
            perspective="BUYER",
            conforming_output=tonnes,
            price_per_unit=price,
            unit_cost=y * avoided,
            fixed_cost=cost,
        ).margin
        joint = buyer + sum(supplier.values())
        room = output * avoided - cost
        contribution = joint + fixed
        # Prices are quoted in whole halalas. A tie does not justify a change.
        lower = max(0, int(floor * 100) + 1)
        upper = min(99999999999, -((-F(room) * 100) // F(tonnes)) - 1)
        proposed = money(D((lower + upper) // 2) / 100) if lower <= upper else None
        return {
            "negotiation_sar_input_t": proposed,
            "input_t": money(tonnes),
            "output_t": money(output),
            "residual_t": money(tonnes - output),
            "residual_cost_sar": money(waste),
            "haul_sar": money(haul),
            "processing_sar": money(process),
            "fixed_sar": money(fixed),
            "avoided_purchase_sar": money(output * avoided),
            "transfer_sar": money(price * tonnes),
            "baseline_plus_handling_sar": money(incumbent),
            "supplier_delta_sar": {k: money(v) for k, v in supplier.items()},
            "buyer_delta_sar": money(buyer),
            "joint_delta_sar": money(joint),
            "break_even": {
                "supplier_floor_sar_input_t": money(floor),
                "buyer_ceiling_sar_input_t": ratio(room, tonnes),
                "max_distance_km": ratio(joint + haul, transport),
                "min_yield": ratio(
                    incumbent + cost - waste + tonnes * residual, tonnes * (avoided + residual)
                ),
                "min_total_input_t": ratio(fixed * tonnes, contribution),
                "min_extra_input_t": ratio(max(D(0), -joint * tonnes), contribution),
                "max_investment_sar": money(joint + D(route.investment_sar)),
                "cost_cut_sar": money(max(D(0), -joint)),
            },
        }


def investigate(info, options):
    """One optional signal about a common two-state scenario across mutually exclusive options."""
    if not options:
        return {"status": "NO_SCREENED_OPTION"}
    if info is None:
        return {"status": "BOUNDS_ONLY", "reason": "No declared probability model."}
    p = F(info.base_probability)
    prior = {"base": p, "adverse": 1 - p}
    payoffs = {"keep": {"base": F(0), "adverse": F(0)}}
    for a in options:
        payoffs[a["id"]] = {s: F(a[s]["joint_delta_sar"]) for s in prior}
    rows = []
    for probe in info.probes:
        yes = {"base": F(probe.pass_given_base), "adverse": F(probe.pass_given_adverse)}
        likelihood = {"pass": yes, "fail": {k: 1 - v for k, v in yes.items()}}
        row = voi_of_action(
            prior=prior,
            payoffs_by_action=payoffs,
            observations=["pass", "fail"],
            likelihood=likelihood,
            action=probe.name,
            cost=D(probe.cost_sar),
        )
        row["affordable"] = D(probe.cost_sar) <= D(info.budget_sar)
        row["follow_up"] = {}
        for signal, weights in likelihood.items():
            values = {
                k: sum(v[s] * prior[s] * weights[s] for s in prior) for k, v in payoffs.items()
            }
            best = max(values.values())
            row["follow_up"][signal] = (
                ["unobservable"]
                if not sum(prior[s] * weights[s] for s in prior)
                else ["keep"]
                if best <= 0
                else [k for k, v in values.items() if v == best]
            )
        rows.append(row)
    rows.sort(key=lambda r: (-F(r["net_voi"]), r["action"]))
    valid = [r for r in rows if r["affordable"] and F(r["net_voi"]) > 0]
    return {
        "status": "INVESTIGATE" if valid else "STOP_OPTIONAL",
        "basis": info.basis,
        "evpi_sar": str(evpi(prior, payoffs)),
        "first": [r["action"] for r in valid if F(r["net_voi"]) == F(valid[0]["net_voi"])],
        "tests": rows,
    }


def evaluate(route, pool, records, today, option_id):
    app, use = records[route.application_id]
    blockers = []
    reviews = []
    quantities = []
    if not route.observed <= today <= route.quote_through:
        blockers.append("QUOTE_INACTIVE")
    if use.required_on and use.required_on > route.quote_through:
        blockers.append("REFRESH_QUOTE")
    for supply in pool:
        material, resource = records[supply.material_id]
        result = compare(material, resource, app, use, today)
        if not result:
            blockers.append("NO_FUNCTIONAL_PATH")
            continue
        reviews.append(
            {
                "material_id": supply.material_id,
                "batch": resource.batch,
                "material": result["material"],
                "application": result["application"],
                "lab": result["laboratory"],
                "facility": result["facility"],
                "checks": result["checks"],
                "qualification_request": {
                    "requirements": [
                        {
                            "property": rule.property_code,
                            "method": rule.method,
                            "unit": rule.unit,
                            "kind": "range",
                            "mandatory": True,
                            "uncertainty_rule": "guard_band",
                            rule.bound: rule.value,
                            "requirement_id": f"{resource.batch}-{idx}",
                        }
                        for idx, rule in enumerate(use.limits)
                    ],
                    "evidence_ids": [],
                },
                "review_steps": [
                    "Operator confirms batch identity, site and traceability",
                    "Independent lab supplies dated measurements with uncertainty",
                    "Qualified reviewer checks scope, methods, safety and regulatory conditions",
                    "Both parties confirm capacity, terms and authority separately",
                ],
                "missing": result["missing"],
                "conflicts": result["conflicts"],
                "required": result["evidence_needed"],
                "regulatory": result["regulatory_checks"],
            }
        )
        if result["status"] != "INVESTIGATE":
            blockers.append(result["status"])
        if resource.available_t is None:
            blockers.append("UNKNOWN_VOLUME")
        else:
            quantities.append((supply, D(resource.available_t)))
        if resource.current_sar_per_t is not None and D(resource.current_sar_per_t) != D(
            supply.current_net_sar_t
        ):
            blockers.append("BASELINE_MISMATCH")
    amount = sum(t for _, t in quantities)
    if len(quantities) == len(pool):
        if amount < D(route.min_input_t):
            blockers.append("BELOW_MINIMUM")
        if amount > D(route.max_input_t) or amount * D(route.yield_rate) > D(route.max_output_t):
            blockers.append("CAPACITY")
    row = {
        "id": option_id,
        "route": route.name,
        "lots": [s.material_id for s in pool],
        "reviews": reviews,
        "blockers": sorted(set(blockers)),
        "status": "BLOCKED",
    }
    if blockers:
        if row["blockers"] == ["BELOW_MINIMUM"]:
            row["additional_input_t"] = money(D(route.min_input_t) - amount)
        return row
    for key in ("base", "adverse"):
        row[key] = economics(route, quantities, key == "adverse")

    def improves(case):
        return D(case["buyer_delta_sar"]) > 0 and all(
            D(x) > 0 for x in case["supplier_delta_sar"].values()
        )

    base = row["base"]
    if improves(row["adverse"]):
        row["status"] = "ROBUST"
    elif improves(base):
        row["status"] = "SENSITIVE"
    elif base["negotiation_sar_input_t"] is not None:
        row["status"] = "RENEGOTIATE"
    else:
        row["status"] = "KEEP_CURRENT"
    # Reprice against downside first. Never silently replace the supplied quote.
    if row["status"] in ("SENSITIVE", "RENEGOTIATE"):
        proposed = row["adverse"]["negotiation_sar_input_t"]
        if proposed is None and row["status"] == "RENEGOTIATE":
            proposed = base["negotiation_sar_input_t"]
        if proposed is not None:
            revised = route.model_copy(update={"price_sar_input_t": proposed})
            normal = economics(revised, quantities)
            downside = economics(revised, quantities, True)
            if improves(normal):
                row["hypothetical_offer"] = {
                    "price_sar_input_t": proposed,
                    "downside_improves_all": improves(downside),
                    "supplier_delta_sar": normal["supplier_delta_sar"],
                    "buyer_base_sar": normal["buyer_delta_sar"],
                    "buyer_downside_sar": downside["buyer_delta_sar"],
                }
    return row


def plan(body: Plan, library, today: date):
    records = {r.record_id: (r, p) for r, p in library}
    for key, kind in [(s.material_id, "MATERIAL") for s in body.supplies] + [
        (r.application_id, "APPLICATION") for r in body.routes
    ]:
        if key not in records or records[key][0].kind != kind:
            raise LookupError("Current profile unavailable.")
    if len({records[s.material_id][1].batch for s in body.supplies}) != len(body.supplies):
        raise ValueError("Repeated batch identity.")
    options = []
    # The first lot is the anchor. No option consumes another option's gains.
    for route in body.routes:
        for n in range(len(body.supplies) if route.shared else 1):
            for others in combinations(body.supplies[1:], n):
                options.append(
                    evaluate(
                        route, [body.supplies[0], *others], records, today, f"R{len(options) + 1}"
                    )
                )
    robust = [r for r in options if r["status"] == "ROBUST"]
    best = max((D(r["adverse"]["joint_delta_sar"]) for r in robust), default=D(0))
    winners = [r["id"] for r in robust if D(r["adverse"]["joint_delta_sar"]) == best]
    eligible = [r for r in options if r["status"] in ("ROBUST", "SENSITIVE")]
    return {
        "as_of": today.isoformat(),
        "synthetic": True,
        "authorization": "NONE",
        "mandatory_review": True,
        "execution_allowed": False,
        "decision": "REVIEW"
        if winners
        else "ABSTAIN"
        if all(a["status"] == "BLOCKED" for a in options)
        else "KEEP_CURRENT",
        "review_first": winners,
        "options": options,
        "investigation": investigate(body.information, eligible),
        "assumptions": body.model_dump(mode="json"),
    }
