"""Read-only, fictional network shared by the story and static export."""

import base64
import hashlib
import json
import re
from functools import cache
from importlib.resources import files
from itertools import product

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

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


@cache
def scenarios() -> str:
    records, now, _ = library(None, None, True)
    cases = {}
    for capacity, fines, haul in product(("0", "12", "24"), ("11", "13"), ("0.20", "1.50")):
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
        cases[f"{capacity}/{fines}/{haul}"] = {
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
        if (capacity, fines, haul) == ("12", "11", "0.20"):
            cases["12/11/0.20"]["journey"] = _journey(data, profiles, now, result["best"])
            route = next(row for row in result["options"] if row["id"] == "B")
            check = route["reviews"][0]["checks"][0]
            cases["12/11/0.20"]["concrete"] = {
                **route["adverse"],
                "fines": check["reading"]["value"],
                "limit": check["required"]["value"],
                "km": next(b["distance_km"] for b in data["bids"] if b["name"] == "B"),
            }
    return json.dumps(cases, separators=(",", ":")).replace("<", r"\u003c")


def script_source(code):
    digest = base64.b64encode(hashlib.sha256(code.encode("utf8")).digest()).decode()
    return f"'sha256-{digest}'"


def render(ar=False, *, public=False, accounts=False, demo=False):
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
    notes = ""
    if public:
        action = (
            f'<a id="login" href="{prefix}/crr/demo/">'
            '[[Try CRR|جرّب CRR]] <span aria-hidden="true">↗</span></a>'
        )
        page = re.sub(r"@OPEN@.*?@END@", action, page)
        page = re.sub(r"@WORK@.*?@END@", "", page, flags=re.S)
        notes = (
            f'<div class="links"><a href="{prefix}/privacy/">[[Privacy|الخصوصية]]</a>'
            f'<a href="{prefix}/terms/">[[Demo terms|شروط العرض]]</a></div>'
        )
        page = page.replace("<noscript>", f"<noscript>{notes}")
    else:
        page = page.replace("@OPEN@", "").replace("@WORK@", "").replace("@END@", "")
        if accounts:
            page = re.sub(r"\[\[Operator sign-in\|[^\]]+\]\]", "Nazmak", page)
            page = page.replace("/workspace/login?", "/login?")
        if not demo:
            page = page.replace(switch, "/?ar=1" if not ar else "/")
    page = page.replace("@NOTES@", notes)
    page = re.sub(r"\[\[([^|]+)\|([^\]]+)\]\]", lambda m: m[2 if ar else 1], page)
    page = page.replace("@DATA@", scenarios())
    return page.replace(
        "@SCENE@", files("crr").joinpath("industrial_scene.js").read_text("utf-8")
    ).replace("@STORY@", files("crr").joinpath("showcase.js").read_text("utf-8"))


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def showcase(request: Request, ar: bool = False):
    return render(ar, accounts=bool(request.app.state.nazmak))
