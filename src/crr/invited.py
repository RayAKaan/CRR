"""Named returns for the opt-in synthetic preview. No client-provided URL is followed."""

import re
from functools import cache
from itertools import product
from urllib.parse import urlencode

from fastapi.responses import RedirectResponse

READINGS = ("sample", "outside", "missing")
FEES = ("standard", "extra")
PLANNER = "/workspace/planner"


def case_url(reading="sample", fee="standard"):
    return PLANNER + "?" + urlencode(dict(case="road", reading=reading, fee=fee))


CASES = {
    f"road-{reading}-{fee}": case_url(reading, fee) for reading, fee in product(READINGS, FEES)
}
PAGES = {
    "home": "/workspace",
    "settings": "/settings",
    "quotes": "/workspace/recipients",
    "search": "/workspace/recipients/find",
    "reviews": "/workspace/pilot",
    "terms": PLANNER,
    "sources": "/workspace/sources",
    "tools": "/workspace/sections",
    "assessment": "/workspace/run",
    "offer": "/workspace/paths",
    "need": "/workspace/market",
}
RETURNS = PAGES | CASES


def enabled(request):
    return bool(getattr(request.app.state.nazmak, "preview", False))


def draft_url(target):
    if re.fullmatch(r"draft-[0-9a-f]{32}", target):
        return PAGES["offer"] + "?draft=" + target[6:]


def login(request):
    """Recover only a known landing page or a fixed example, never a submitted body."""
    path = request.url.path
    query = request.query_params
    target = next((key for key, url in PAGES.items() if path == url), "")
    if path in (PAGES["offer"], PAGES["offer"] + "/draft") and draft_url(
        "draft-" + query.get("draft", "")
    ):
        target = "draft-" + query["draft"]
    if path == PAGES["offer"] and sample(query.get("sample", "")):
        target = query["sample"]
    if path == PLANNER and query.get("case") == "road":
        reading = query.get("reading", "sample")
        fee = query.get("fee", "standard")
        target = f"road-{reading}-{fee}"
        if target not in CASES:
            target = ""
    ar = query.get("ar", request.cookies.get("crr_language")) == "1"
    if path == "/workspace/network":
        target = "network_ar" if ar else "network_en"
        if request.method == "POST" and query.get("resume") in CASES:
            # Expiry never replays a form. Reopen the read-only example.
            target = query["resume"]
    return RedirectResponse("/login?" + urlencode({"ar": int(ar), "destination": target}), 303)


@cache
def examples():
    """Only the shipped, tenant-independent catalogue can generate a return."""
    from crr.resource_workspace import library

    return {
        row.record_id.removeprefix("demo-material-"): row.title
        for row, _ in library(None, None, True)[0]
        if row.kind == "MATERIAL" and row.record_id.startswith("demo-material-")
    }


def sample(target):
    intent, _, slug = target.partition("-")
    if intent in {"supply", "source", "cost", "quality"} and slug in examples():
        return intent, slug
