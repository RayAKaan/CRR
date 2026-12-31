"""Read-only, fictional network shared by the story and static export."""

import base64
import hashlib
import json
import re
from decimal import Decimal
from functools import cache
from importlib.resources import files
from itertools import product

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from crr.decision_case import CONCRETE, REFERENCE, percentage, road_case
from crr.invited import examples
from crr.network_api import example
from crr.network_operations import revised
from crr.network_planning import Network, alerts, solve
from crr.pilot_outcomes import Observation, reconcile
from crr.resource_paths import screen
from crr.resource_workspace import library
from crr.saudi_market import directory

router = APIRouter()


def _journey(data, records, now, baseline):
    """Rehearse a changed quote, a separate pilot and a buyer-led search without writes."""
    # Same complete revision set as docs/examples/quote-update.csv.
    updated = revised(
        data,
        "quote_reference,revision,observed,quote_through,price_sar_input_t,max_input_t,max_output_t\n"
        "Q-A,QA-2,2026-12-26,2027-02-10,300,30,25\n"
        "Q-B,QB-2,2026-12-26,2027-02-10,300,30,25\n"
        "Q-C,QC-2,2026-12-26,2027-02-10,300,10,25\n"
        "Q-D,QD-2,2026-12-26,2027-02-10,300,30,25\n",
    )
    rerun = solve(updated, records, now.date())
    # Fictional totals for equivalent output under the *revised* plan.
    trial = Observation(
        disposition="switch",
        supplier_before="7200",
        supplier_after="9900",
        buyer_before="20808",
        buyer_after="19408",
        review_cost="75",
        fee="25",
        evidence="Illustrative revised-plan ledger",
        share_with_reviewer="synthetic-summary",
    )
    need = next(pair for pair in records if pair[0].record_id == "demo-application-agriculture")
    materials = [pair for pair in records if pair[0].kind == "MATERIAL"]
    uses = [pair for pair in records if pair[0].kind == "APPLICATION"]
    matches = screen(need, materials, {}, now)
    return {
        "date_leads": directory("dates", 0)["count"],
        "uses": {
            pair[0].title: {
                item["application"]["title"]: item["status"]
                for item in screen(pair, uses, {}, now)["results"]
            }
            for pair in materials
        },
        "stone_limit": str(next(b.max_input_t for b in updated.bids if b.name == "C")),
        "updated": rerun["best"],
        "alerts": alerts(baseline, rerun),
        "trial": reconcile(trial, rerun["best"]["downside_sar"]),
        "review": trial.review_cost,
        "fee": trial.fee,
        "direction": matches["direction"],
        "review_required": matches["human_review_required"],
        "materials": {
            m["material"]["record_id"]: {
                "status": m["status"],
                "moisture": (m["checks"][0]["reading"] or {}).get("value"),
                "limit": m["checks"][0]["required"]["value"],
            }
            for m in matches["results"]
        },
    }


_STORY = ("12", "11", "0.20")


def _case(records, now, capacity, fines, haul):
    data = example().model_dump(mode="json")
    data["plants"][1]["capacity_t"] = capacity
    for bid in data["bids"]:
        bid["haul_sar_t_km"] = haul
    profiles = []
    for entry, profile in records:
        if entry.record_id == "demo-material-mining":
            profile = profile.model_copy(deep=True)
            report = profile.reports[0]
            profile.reports[0] = report.model_copy(update={"value": fines})
        profiles.append((entry, profile))
    result = solve(Network.model_validate(data), profiles, now.date())
    case = {
        "best": result["best"],
        "greedy": result["greedy"],
        "gain": result["improvement_sar"],
        "options": {
            row["id"]: {
                "status": row["status"],
                "value": row.get("adverse", {}).get("joint_delta_sar"),
            }
            for row in result["options"]
        },
    }
    if (capacity, fines, haul) == _STORY:
        case["journey"] = _journey(data, profiles, now, result["best"])
        route = next(row for row in result["options"] if row["id"] == "B")
        check = route["reviews"][0]["checks"][0]
        case["concrete"] = {
            **route["adverse"],
            "fines": check["reading"]["value"],
            "limit": check["required"]["value"],
            "km": next(b["distance_km"] for b in data["bids"] if b["name"] == "B"),
        }
    return case


@cache
def scenarios() -> str:
    """Keep all comparison cases available for engineering checks."""
    records, now, _ = library(None, None, True)
    cases = {
        "/".join(key): _case(records, now, *key)
        for key in product(("0", "12", "24"), ("11", "13"), ("0.20", "1.50"))
    }
    return json.dumps(cases, separators=(",", ":")).replace("<", r"\u003c")


@cache
def story_facts() -> str:
    # Only expose the rounded comparisons and physical evidence to the public scene.
    records, now, _ = library(None, None, True)
    base = _case(records, now, *_STORY)
    load = base["concrete"]
    story = base["journey"]
    trial = story["trial"]
    material = CONCRETE
    alternate = solve(road_case(extra_fee=True).network(), records, now.date())["options"][0][
        "adverse"
    ]
    network = example()

    def allocations(winner):
        return [
            next(
                (
                    bid.processor
                    for bid in network.bids
                    if bid.name in winner["selected"] and material_id in bid.lots
                ),
                None,
            )
            for material_id in (CONCRETE, "demo-material-mining", "demo-material-paper")
        ]

    lot = next(lot for lot in network.lots if lot.material_id == material)
    current = Decimal(lot.current_net_sar_t) * Decimal(load["input_t"])
    facts = {
        "case": REFERENCE,
        "feeBuyer": percentage(alternate["buyer_delta_sar"], alternate["avoided_purchase_sar"]),
        "routes": dict(
            first=allocations(base["greedy"]),
            best=allocations(base["best"]),
            revised=allocations(story["updated"]),
        ),
        "output": str(Decimal(load["output_t"]).normalize()),
        "samples": {name: slug for slug, name in examples().items()},
        "uses": story["uses"],
        "moisture": story["materials"]["demo-material-agriculture"]["moisture"],
        "moistureLimit": story["materials"]["demo-material-agriculture"]["limit"],
        "fines": load["fines"],
        "limit": load["limit"],
        "km": load["km"],
        "input": load["input_t"],
        "stoneLimit": story["stone_limit"],
        "usable": percentage(load["output_t"], load["input_t"]),
        "supplier": percentage(load["supplier_delta_sar"][material], current),
        "buyer": percentage(load["buyer_delta_sar"], load["avoided_purchase_sar"]),
        "advantage": percentage(base["gain"], base["greedy"]["downside_sar"]),
        "beforeFees": percentage(trial["gross_sar"], trial["forecast_sar"]),
        "net": percentage(trial["net_sar"], trial["forecast_sar"]),
    }
    return json.dumps(facts, separators=(",", ":")).replace("<", r"\u003c")


def script_source(code):
    digest = base64.b64encode(hashlib.sha256(code.encode("utf8")).digest()).decode()
    return f"'sha256-{digest}'"


def render(ar=False, *, public=False, accounts=False, demo=False, invited=False):
    """Public exports have no account entry point, even when built on a configured host."""
    prefix = "/ar" if ar else ""
    route = "/crr/demo" if demo else "/crr"
    switch = ("" if ar else "/ar") + route + "/" if public else route + f"?ar={int(not ar)}"
    page = (
        files("crr")
        .joinpath("showcase.html")
        .read_text("utf-8")
        .replace("@LANG@", "ar" if ar else "en")
        .replace("@DIR@", "rtl" if ar else "ltr")
        .replace("@VIEW@", "demo" if demo else "story")
        .replace("@LANG_LINK@", switch)
    )
    notes = enter = ""
    if public:
        action = (
            f'<a id="login" href="{prefix}/crr/demo/">'
            '[[Try CRR|جرّب CRR]] <span aria-hidden="true">↗</span></a>'
        )
        notes = (
            f'<div class="links"><a href="{prefix}/privacy/">[[Privacy|الخصوصية]]</a>'
            f'<a href="{prefix}/terms/">[[Demo terms|شروط العرض]]</a></div>'
        )
    elif accounts and invited:
        action = (
            f'<a href="/login?ar={int(ar)}">[[Sign in|دخول]]</a>'
            f'<a id="login" href="/crr/demo?ar={int(ar)}">[[Try CRR|جرّب CRR]]</a>'
        )
        enter = (
            f'<a data-invited href="/login?destination=road-sample-standard&amp;ar={int(ar)}">'
            "[[Continue in CRR|متابعة في CRR]]</a>"
        )
        styles = files("crr").joinpath("experience.css").read_text("utf8")
        page = page.replace("</style>", styles + "</style>")
    elif accounts:
        action = (
            f'<a href="/login?ar={int(ar)}">[[Sign in|دخول]]</a>'
            f'<a id="login" href="/signup?ar={int(ar)}">[[Get started|ابدأ الآن]]</a>'
        )
        enter = (
            f'<a href="/login?start=offer&amp;ar={int(ar)}">'
            "[[Open my workspace|افتح مساحة عملي]]</a>"
        )
    else:
        action = '<button id="login" type="button">[[Try CRR|جرّب CRR]]</button>'
    if not public and not demo:
        page = page.replace(switch, "/?ar=1" if not ar else "/")
    page = page.replace("@ACTION@", action).replace("@NOTES@", notes).replace("@ENTER@", enter)
    page = re.sub(r"\[\[([^|]+)\|([^\]]+)\]\]", lambda m: m[2 if ar else 1], page)
    page = page.replace("@DATA@", story_facts())
    return page.replace(
        "@SCENE@", files("crr").joinpath("industrial_scene.js").read_text("utf-8")
    ).replace("@STORY@", files("crr").joinpath("showcase.js").read_text("utf-8"))


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def showcase(request: Request, ar: bool = False):
    provider = request.app.state.nazmak
    return render(ar, accounts=bool(provider), invited=bool(provider and provider.preview))
