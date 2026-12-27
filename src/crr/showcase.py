"""Read-only, fictional network for the development demo only."""

import json
import re
from functools import cache
from importlib.resources import files
from itertools import product

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from crr.network_api import example
from crr.network_planning import Network, solve
from crr.resource_workspace import library

router = APIRouter()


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
            route = next(row for row in result["options"] if row["id"] == "B")
            check = route["reviews"][0]["checks"][0]
            cases["12/11/0.20"]["concrete"] = {
                **route["adverse"],
                "fines": check["reading"]["value"],
                "limit": check["required"]["value"],
                "km": next(b["distance_km"] for b in data["bids"] if b["name"] == "B"),
            }
    return json.dumps(cases, separators=(",", ":")).replace("<", r"\u003c")


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def showcase(ar: bool = False):
    page = (
        files("crr")
        .joinpath("showcase.html")
        .read_text("utf-8")
        .replace("@LANG@", "ar" if ar else "en")
        .replace("@DIR@", "rtl" if ar else "ltr")
        .replace("@DATA@", scenarios())
    )
    page = re.sub(r"\[\[([^|]+)\|([^\]]+)\]\]", lambda m: m[2 if ar else 1], page)
    return page.replace(
        "@SCENE@", files("crr").joinpath("industrial_scene.js").read_text("utf-8")
    ).replace("@STORY@", files("crr").joinpath("showcase.js").read_text("utf-8"))
