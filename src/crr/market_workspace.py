"""Development-only Saudi research. No licensing, availability or demand inference."""

from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from crr import recipient_api as api
from crr import resource_paths as paths
from crr import saudi_market as market
from crr.api import _envelope, _fail
from crr.recipient_workspace import page
from crr.resource_workspace import STYLE, library, link
from crr.workspace_api import _esc as esc
from crr.workspace_api import _require

router = APIRouter()
ROOT = "/workspace/market"


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activity: str = Field(default="17", max_length=3)
    region: str = Field(default="Riyadh", max_length=40)
    cost: int = Field(default=300, ge=0, le=1000000)
    hs: str = Field(default="", pattern=r"^(?:[0-9]{6})?$")
    need: str = Field(default="", max_length=80)
    q: str = Field(default="", max_length=80)
    offset: int = Field(default=0, ge=0, le=10000)


def reverse(need):
    """Only fictional profiles enter the matcher. Retain failures for review."""
    records, now, _ = library(None, None, True)
    uses = {r.record_id: (r, p) for r, p in records if r.kind == "APPLICATION"}
    if need and need not in uses:
        raise ValueError("Unknown trial")
    matches = []
    if need:
        for row, profile in records:
            if row.kind != "MATERIAL":
                continue
            match = paths.compare(row, profile, *uses[need], now.date())
            if match:
                tags = [tag for tag, (_, title, _) in market.CLUES.items() if title == row.title]
                matches.append(
                    dict(
                        resource=row.title,
                        status=match["status"],
                        missing=match["missing"],
                        conflicts=match["conflicts"],
                        questions=match["evidence_needed"],
                        clues=tags if match["status"] == "INVESTIGATE" else [],
                    )
                )
    return {"synthetic": True, "uses": {k: v[0].title for k, v in uses.items()}, "matches": matches}


def fetch(request, principal, filters):
    api.require(request, principal, {"knowledge:read"})
    try:
        return market.research(**filters.model_dump(exclude={"need"})) | {
            "reverse": reverse(filters.need)
        }
    except ValueError:
        _fail(
            request, 422, "INVALID_FILTER", "VALIDATION", "Select a listed activity, region or HS."
        )


@router.get("/v1/saudi-market")
def preview(request: Request, principal: api.Caller, filters: Annotated[Filters, Query()]):
    return JSONResponse(
        _envelope(request, fetch(request, principal, filters)),
        headers={"Cache-Control": "no-store"},
    )


def options(items, current):
    return "".join(
        f'<option value="{esc(k)}"{" selected" if k == current else ""}>{esc(v)}</option>'
        for k, v in items
    )


def controls(f, reverse):
    needs = options([("", "Select a synthetic demand"), *reverse["uses"].items()], f.need)
    activities = options([(market.activity_id(u), u[0]) for u in market.rows("uses")], f.activity)
    codes = options(
        [("", "Use activity link")]
        + sorted({(r[0], r[0] + " · " + r[2]) for r in market.rows("trade")}),
        f.hs,
    )
    regions = options([(r[0], r[0]) for r in market.rows("regions")], f.region)
    return f"""<form class="card">
    <div class="path-grid">
    <label>What do you need?<select name="need">{needs}</select></label>
    <label>Industry<select name="activity">{activities}</select></label>
    <label>Trade code override<select name="hs">{codes}</select></label>
    <label>Extra route cost · SAR/t
    <input type="number" name="cost" min="0" max="1000000" required value="{f.cost}"></label>
    <label>Water study region<select name="region">{regions}</select></label>
    <label>Directory only · licence or clue
    <input name="q" dir="auto" maxlength="80" value="{esc(f.q)}" placeholder="dates, تمور"></label>
    </div><button>Review evidence</button> <a href="{ROOT}">Reset</a></form>"""


def flow(row, name):
    item = row.get(name)
    if not item:
        return "unknown"
    value = esc(item.get("sar_t", "mass unavailable"))
    return f'<a rel="noreferrer" href="{esc(item["url"])}">{value}</a>'


def evidence(data, url):
    title, use, proof, related = data["activity"]
    html = f"""<section class="card"><h2>{esc(title)}</h2><h3>{esc(use)}</h3>
    <p>{esc(proof)}</p><p>Related code only · {esc(related)}. Check grade and current
    alternative with both parties. A trade code cannot establish substitutability.</p></section>
    <h2>What could the route cost?</h2>
    <p>WITS · Saudi trade · SAR per input tonne. At 90% yield and 12% discount,
    break-even cost = 0.792 × import unit value − export unit value.
    Subtract {data["cost"]:,} for the scenario margin. Both flows must reach 1,000 t.
    A positive result warrants a new quote. Never carry the price forward.</p>"""
    if not data["trade"]:
        html += "<p>No related series. Request delivered costs directly.</p>"
    for r in data["trade"]:
        detail = esc(r["hold"])
        if r["eligible"]:
            detail = f"Break-even {esc(r['cost_limit'])} · margin {esc(r['net'])}"
        html += f"""<div class="card"><b>{r["year"]} / {esc(r["hs"])} · {esc(r["family"])}</b>
        <p>Import {flow(r, "Imports")} · Export {flow(r, "Exports")}</p>{detail}</div>"""
    html += "<details><summary>Positive historical screens across all industries</summary>"
    for r in data["leaders"]:
        html += f"""<p><a href="{url(hs=r["hs"])}">{r["year"]} · {r["hs"]} · {esc(r["family"])}
        </a> · {esc(r["net"])} SAR/t</p>"""
    html += """</details><h2>Would the signal have lasted?</h2>
    <p>2022–24 decisions checked one year later at the same scenario cost.
    Each selection counts once at one tonne. Missing outcomes stay unscored.
    Gross compares unit values alone. Net applies the scenario. Stress requires
    80% yield, 25% discount and another 150 SAR/t to still clear zero.
    All outcomes use next-year base margins. These totals cover different selections.</p>"""
    for r in data["replay"]:
        total = r["total"] + " SAR" if r["total"] is not None else "unscored"
        html += f"""<details><summary><b>{r["rule"].title()}</b> · {total} ·
        {r["selected"]} of {r["eligible"]} selected · {r["missing"]} missing</summary>
        <p>{r["positive"]} positive · {r["negative"]} negative</p>"""
        for d in r["decisions"]:
            html += f"""<p><a href="{url(hs=d["hs"])}">{d["hs"]} · {d["year"]}</a>
            → {esc(d["next_net"] or "unknown")}</p>"""
        html += "</details>"
    w = data["region"]
    return (
        html
        + f"""<h2>{esc(w["name"])} · water reuse</h2>
    <p><a rel="noreferrer" href="{esc(w["source"])}">MEWA 2024</a> ·
    {w["reused"]:,} m³ reused of {w["treated"]:,} treated. The difference is not
    available supply. Check pipeline access, salinity, seasonal flow and permission.
    Region affects this water study alone.</p>"""
    )


@router.get(ROOT)
def home(request: Request, db: api.DB, filters: Annotated[Filters, Query()]):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    if not request.query_params:
        from crr import journey

        api.require(request, principal, {"knowledge:read"})
        from crr import intake_workspace as intake

        if intake.allowed(principal):
            return intake.start(True)
        saved, _, info = library(db, principal.organization_id, False)
        return journey.start(saved, False, True, info)
    data = fetch(request, principal, filters)
    records, _, _ = library(db, principal.organization_id, True)
    demos = {row.title: link(True, row) for row, _ in records}

    def url(**changes):
        return esc(ROOT + "?" + urlencode(filters.model_dump() | changes))

    html = (
        STYLE
        + """<style>main input,main select{display:block;width:100%;box-sizing:border-box}
    main details{padding:10px 0}main{max-width:960px}main summary{line-height:1.6}
    @media print{nav,form{display:none}.card{break-inside:avoid}}</style>
    <p><a href="/workspace/paths?demo=1">Explore functions</a> ·
    <a href="/workspace/planner?demo=1">Test synthetic terms</a></p>
    <p>Saudi Arabia · December 2026 research snapshot. Public historical evidence.
    No verified purchases, quotes or approval. Use synthetic data for exercises.</p>"""
    )
    rev = data["reverse"]
    html += controls(filters, rev)
    if filters.need:
        title = rev["uses"][filters.need]
        html += f"""<h2>Work backwards from {esc(title)}</h2>
        <p>Fictional inputs only. Open the
        <a href="{demos[title]}">demand profile and optional local advisor</a>.
        Directory links suggest processes to investigate. No material is confirmed.</p>"""
        for match in rev["matches"]:
            issues = match["conflicts"] + match["missing"]
            name = match["resource"]
            html += f"""<article class="card"><a href="{demos[name]}">{esc(name)}</a>
            · {esc(match["status"])} {esc(", ".join(issues))}
            <p>{esc(" · ".join(match["questions"]))}</p>"""
            for tag in match["clues"]:
                html += f'<a href="{url(q=tag, offset=0)}#directory">Investigate {tag}</a> '
            html += "</article>"
    html += evidence(data, url)
    directory = data["directory"]
    html += f"""<section id="directory"><h2>Who could you investigate?</h2>
    <p>SFDA manufacturer directory · {directory["count"]} matches in 1,183 registrations.
    1,120 are food listings. Search independently of trade and water.
    Name clues are tentative. Recheck licence numbers on the linked pages as listings move.
    Examples open separate fictional profiles with optional local advice.</p>"""
    for tag, (ar, _, _) in market.CLUES.items():
        html += f'<a href="{url(q=tag, offset=0)}#directory">{tag} · {ar}</a> &nbsp; '
    for entry in directory["items"]:
        example = entry["example"]
        html += f"""<article class="card"><a rel="noreferrer" href="{esc(entry["source"])}">
        {esc(entry["license"])}</a> · {esc(entry["sector"])} ·
        {esc(entry["clue"] or "unclassified")}<p>{esc(entry["check"])}</p>"""
        if example:
            html += f'<a href="{demos[example]}">Try synthetic example · {esc(example)}</a>'
        html += "</article>"
    if filters.offset:
        html += f'<a href="{url(offset=max(0, filters.offset - 10))}#directory">Previous</a> '
    if filters.offset + 10 < directory["count"]:
        html += f'<a href="{url(offset=filters.offset + 10)}#directory">Next ten</a>'
    return page("Saudi market research", html + "</section>")
