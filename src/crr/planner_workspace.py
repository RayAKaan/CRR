"""Phase 6. One calculation service for the Workspace, printable handoff and API."""

import json
from fractions import Fraction

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from crr import opportunity_planner as engine
from crr import recipient_api as api
from crr.api import _envelope, _fail
from crr.domain.errors import DomainError
from crr.recipient_workspace import hidden, page
from crr.resource_workspace import library
from crr.workspace_api import _esc as esc
from crr.workspace_api import _form, _require

ROOT = "/workspace/planner"
router = APIRouter()
HEADER = """<style>
main{max-width:1080px}main a{color:var(--accent)}
select{width:100%;margin-top:4px;min-height:44px;border-radius:5px}
.path{border-inline-start:5px solid #b88b4b}.ROBUST{border-color:#0d7056}
.BLOCKED{border-color:#97341c}pre{white-space:pre-wrap;word-break:break-word}
.planner-tools{display:flex;gap:12px;flex-wrap:wrap}
.hero h2{color:white}.hero p{margin-bottom:0}
@media print{nav,form,.planner-tools{display:none}.card{break-inside:avoid}}
</style><p><a href="/workspace/network">Network planning</a> ·
<a href="/workspace/paths">Resource discovery</a> ·
<a href="/workspace/planner?demo=1">Try a pooled delivery</a> ·
<a href="/workspace/planner">Saved profiles</a></p>
<p>One planning period · SAR · Synthetic only. No approval, reservation or spending.</p>"""
ROUTE = {
    "name": "Route name",
    "quote_reference": "Quote reference",
    "observed": "Issued",
    "quote_through": "Valid through",
    "price_sar_input_t": "Supplier price / input t",
    "avoided_sar_output_t": "Avoided purchase / output t",
    "yield_rate": "Usable fraction (0–1)",
    "adverse_yield": "Downside fraction (0–1)",
    "adverse_avoided_sar_output_t": "Downside avoided / output t",
    "processing_sar_input_t": "Processing / input t",
    "residual_sar_t": "Disposal / residual t",
    "distance_km": "Distance (km)",
    "haul_sar_t_km": "Haul / input t per km",
    "dispatch_sar": "Dispatch / run",
    "mandatory_qa_sar": "Mandatory QA / run",
    "investment_sar": "Investment charged to run",
    "min_input_t": "Minimum input (t)",
    "max_input_t": "Input capacity (t)",
    "max_output_t": "Output demand cap (t)",
}
SUPPLY = {"current_net_sar_t": "Current net / input t", "handling_sar_t": "New handling / input t"}
PROBE = {
    "name": "Optional check",
    "cost_sar": "Cost (SAR)",
    "pass_given_base": "P(pass | base)",
    "pass_given_adverse": "P(pass | downside)",
}


def sample():
    app = "demo-application-mining"
    common = dict(
        application_id=app,
        observed="2026-12-01",
        quote_through="2027-01-01",
        price_sar_input_t="300",
        avoided_sar_output_t="750",
        yield_rate="0.9",
        adverse_yield="0.65",
        adverse_avoided_sar_output_t="450",
        processing_sar_input_t="75",
        residual_sar_t="50",
        distance_km="80",
        haul_sar_t_km="0.20",
        dispatch_sar="1000",
        mandatory_qa_sar="500",
        investment_sar="1000",
        min_input_t="10",
        max_input_t="30",
        max_output_t="25",
        shared=False,
    )
    direct = {**common, "yield_rate": "0.7", "avoided_sar_output_t": "540", "investment_sar": "0"}
    pooled = {**common, "shared": True, "min_input_t": "20"}
    stable = {
        **common,
        "adverse_yield": "0.85",
        "adverse_avoided_sar_output_t": "680",
        "avoided_sar_output_t": "690",
        "processing_sar_input_t": "100",
        "investment_sar": "0",
    }
    return engine.Plan(
        demo=True,
        supplies=[
            engine.Supply(
                material_id="demo-material-" + k, current_net_sar_t="200", handling_sar_t="25"
            )
            for k in ("construction", "mining")
        ],
        routes=[
            engine.Route(name=name, quote_reference="Demo " + str(i + 1), **terms)
            for i, (name, terms) in enumerate(
                [
                    ("Current process", direct),
                    ("Shared screening", pooled),
                    ("Alternative processor", stable),
                ]
            )
        ],
        information=engine.Information(
            basis="Fictional two-state teaching example",
            base_probability="0.5",
            budget_sar="1500",
            probes=[
                engine.Probe(
                    name="Desktop check",
                    cost_sar="100",
                    pass_given_base="0.8",
                    pass_given_adverse="0.2",
                ),
                engine.Probe(
                    name="Pilot test",
                    cost_sar="1250",
                    pass_given_base="0.95",
                    pass_given_adverse="0.05",
                ),
            ],
        ),
    )


def calculate(body, db, org):
    records, now, _ = library(db, org, body.demo)
    return engine.plan(body, records, now.date())


@router.post("/v1/opportunity-plans/preview")
def preview(
    request: Request, response: Response, body: engine.Plan, db: api.DB, principal: api.Caller
):
    api.require(request, principal, api.READ)
    response.headers["Cache-Control"] = "no-store"
    try:
        return _envelope(request, calculate(body, db, principal.organization_id))
    except LookupError:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Current profile unavailable.")
    except ValueError as exc:
        _fail(request, 422, "INVALID_PLAN", "VALIDATION", str(exc))


def defaults():
    values = {"demo": "1", "investigate": "yes"}
    plan = sample().model_dump(mode="json")
    for key, prefix in (("supplies", "s"), ("routes", "r"), ("probes", "p")):
        data = plan if key != "probes" else plan["information"]
        for i, row in enumerate(data[key]):
            for field, value in row.items():
                values[f"{prefix}{i}_{field}"] = (
                    ("yes" if value else "") if isinstance(value, bool) else value
                )
    values.update({k: v for k, v in plan["information"].items() if k != "probes"})
    return values


def inputs(labels, values, prefix=""):
    result = ""
    for field, label in labels.items():
        key = prefix + field
        kind = "date" if field in ("observed", "quote_through") else "text"
        value = esc(values.get(key, ""))
        result += f'<label>{label}<input name="{key}" type="{kind}" value="{value}"></label>'
    return result


def choose(records, kind, label, key, v):
    result = f'<label>{label}<select name="{key}"><option value="">Unused</option>'
    for row, p in records:
        if row.kind != kind:
            continue
        suffix = f" · {p.batch} · {p.available_t or '?'} t" if kind == "MATERIAL" else ""
        selected = " selected" if row.record_id == v.get(key) else ""
        result += (
            f'<option value="{esc(row.record_id)}"{selected}>{esc(row.title + suffix)}</option>'
        )
    return result + "</select></label>"


def checkbox(key, v, label):
    checked = " checked" if v.get(key) == "yes" else ""
    return f'<label><input type="checkbox" name="{key}" value="yes"{checked}> {label}</label>'


def editor(records, info, v):
    body = f"""<form method="post" action="{ROOT}">{hidden("demo", v.get("demo", "0"))}
    <div class="card"><h2>1 · Select the lots</h2><p>{esc(info)}</p>
    <p>Use whole lots. Every option includes the first lot. Sharing tries each subset
    of the others. Confirm common collection terms and compare equivalent input grades.</p>"""
    for i in range(3):
        prefix = f"s{i}_"
        select = choose(
            records, "MATERIAL", "Main lot" if not i else f"Partner {i}", prefix + "material_id", v
        )
        body += f'<div class="fields">{select}{inputs(SUPPLY, v, prefix)}</div>'
    body += """</div><div class="card"><h2>2 · Compare uses and terms</h2>
    <p>Choose at least one application. Unused rows are ignored. Enter zero for a known
    free item. Leave unknown costs blank to stop the comparison. Buyer pays all route
    costs except supplier handling. Use the same transport rate and distance per input
    tonne for the entire run. Charge all fixed costs once.</p>"""
    for i in range(3):
        prefix = f"r{i}_"
        title = esc(v.get(prefix + "name") or f"Alternative {i + 1}")
        opened = " open" if not i else ""
        body += f"<details{opened}><summary>{title}</summary>"
        body += choose(records, "APPLICATION", "Desired use", prefix + "application_id", v)
        body += checkbox(prefix + "shared", v, "Also test shared processing and transport")
        body += f'<div class="fields">{inputs(ROUTE, v, prefix)}</div></details>'
    body += '</div><div class="card"><h2>3 · Decide whether to investigate</h2>'
    body += checkbox("investigate", v, "Use declared probabilities for optional checks")
    body += """<p>Leave unchecked without a defensible common base and downside model.
    Blank check names are ignored. These checks are additional to mandatory QA.</p>"""
    body += (
        '<div class="fields">'
        + inputs(
            {
                "basis": "Probability source",
                "base_probability": "P(base) from 0 to 1",
                "budget_sar": "Check budget (SAR)",
            },
            v,
        )
        + "</div>"
    )
    for i in range(2):
        body += f'<div class="fields">{inputs(PROBE, v, f"p{i}_")}</div>'
    return (
        body
        + """</div><div class="planner-tools"><button>Compare alternatives</button>
    <button name="download" value="yes">Download review packet</button></div></form>"""
    )


def parse(v):
    def fields(labels, prefix):
        return {key: v.get(prefix + key, "") for key in labels}

    supplies = [
        dict(material_id=v[f"s{i}_material_id"], **fields(SUPPLY, f"s{i}_"))
        for i in range(3)
        if v.get(f"s{i}_material_id")
    ]
    if not v.get("s0_material_id"):
        raise ValueError("Select the main lot.")
    routes = [
        dict(
            application_id=v[f"r{i}_application_id"],
            shared=v.get(f"r{i}_shared") == "yes",
            **fields(ROUTE, f"r{i}_"),
        )
        for i in range(3)
        if v.get(f"r{i}_application_id")
    ]
    info = None
    if v.get("investigate") == "yes":
        info = dict(
            basis=v.get("basis"),
            base_probability=v.get("base_probability"),
            budget_sar=v.get("budget_sar"),
            probes=[fields(PROBE, f"p{i}_") for i in range(2) if v.get(f"p{i}_name", "").strip()],
        )
    return engine.Plan.model_validate(
        dict(demo=v.get("demo") == "1", supplies=supplies, routes=routes, information=info)
    )


def number(raw):
    if raw is None:
        return "No finite threshold"
    return f"{float(Fraction(raw)):,.4f}".rstrip("0").rstrip(".")


def result(data):
    winners = ", ".join(data["review_first"])
    title = (
        "Review " + winners
        if winners
        else (
            "Resolve blocking evidence"
            if data["decision"] == "ABSTAIN"
            else "Keep current arrangement"
        )
    )
    body = f"""<section class="hero"><h2>{title}</h2>
    <p>As of {data["as_of"]}. Only options improving every participant in both scenarios
    can lead. Ranked by downside joint benefit. Options overlap, so never sum them.
    All reviews remain mandatory.</p></section>"""
    for row in data["options"]:
        body += (
            f'<article class="card path {row["status"]}"><h2>{row["id"]} · {esc(row["route"])}</h2>'
        )
        body += f"<p>{row['status']} · {esc(', '.join(row['lots']))}</p>"
        if row["blockers"]:
            body += f"<p>Blocked by {esc(', '.join(row['blockers']))}</p>"
            if "additional_input_t" in row:
                more = number(row["additional_input_t"])
                body += f"<p>Find at least {more} t of additional compatible supply.</p>"
        else:
            b = row["base"]
            a = row["adverse"]
            body += f"""<dl>
            <div><dt>Joint change (SAR)</dt><dd>{number(b["joint_delta_sar"])}</dd></div>
            <div><dt>Downside (SAR)</dt><dd>{number(a["joint_delta_sar"])}</dd></div>
            <div><dt>Buyer (SAR)</dt><dd>{number(b["buyer_delta_sar"])}</dd></div>
            <div><dt>Usable output (t)</dt><dd>{number(b["output_t"])}</dd></div></dl>"""
            for name, value in b["supplier_delta_sar"].items():
                body += f"<p>Supplier change · {esc(name)} · SAR {number(value)}</p>"
            thresholds = b["break_even"]
            body += "<details open><summary>What would change the decision?</summary>"
            if "hypothetical_offer" in row:
                offer = row["hypothetical_offer"]
                proposed = number(offer["price_sar_input_t"])
                scope = "both scenarios" if offer["downside_improves_all"] else "the base case only"
                body += f"<p>Test SAR {proposed} per input tonne. All parties gain in {scope}."
                body += " This requires a new quote.</p>"
            if row["status"] == "SENSITIVE":
                body += "<p>Obtain stronger downside terms before switching.</p>"
            for k, label in [
                ("supplier_floor_sar_input_t", "Supplier price floor (SAR/input t)"),
                ("buyer_ceiling_sar_input_t", "Buyer price ceiling (SAR/input t)"),
                ("max_distance_km", "Joint distance ceiling (km)"),
                ("min_yield", "Joint yield threshold (fraction)"),
                ("min_extra_input_t", "Extra input at same mix (t)"),
                ("max_investment_sar", "Investment ceiling (SAR)"),
                ("cost_cut_sar", "Cost cut to reach zero (SAR)"),
            ]:
                body += f"<p>{label} · {number(thresholds[k])}</p>"
            body += """<p>Base thresholds vary one input at a time. Negative ceilings and
            yields above 1 are infeasible. Zero gain is a tie. Extra tonnes may exceed
            capacity. Recheck before relying on a change.</p></details>"""
        body += "<details><summary>Independent review and calculation details</summary>"
        for review in row["reviews"]:
            body += f"<p>Batch {esc(review['batch'])} · {esc(review['lab'] or 'Select a lab')}</p>"
            for line in review["required"] + review["regulatory"] + review["review_steps"]:
                body += f"<p>• {esc(line)}</p>"
        body += (
            f"<pre>{esc(json.dumps(row, ensure_ascii=False, indent=2))}</pre></details></article>"
        )
    info = data["investigation"]
    body += '<section class="card"><h2>Next investigation</h2>'
    body += "<p>" + esc(", ".join(info.get("first", [])) or info["status"]) + "</p>"
    for item in info.get("tests", []):
        body += f"<p>{esc(item['action'])} · information SAR {number(item['evsi'])}"
        body += f" · net SAR {number(item['net_voi'])}"
        body += " · within budget</p>" if item["affordable"] else " · exceeds budget</p>"
    return (
        body
        + """<p>Optional research only. Never skip mandatory testing. Estimates are
    conditional on the supplied inputs. Display values rounded to four decimals.
    The review packet preserves exact values.</p></section>"""
    )


@router.get(ROOT)
def home(
    request: Request,
    db: api.DB,
    demo: bool = False,
    material: str = "",
    application: str = "",
    guided: bool = False,
):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, api.READ)
    from crr import invited

    if request.query_params.get("case") == "road":
        if not invited.enabled(request):
            return Response(status_code=404)
        from crr.accounts import remember_language
        from crr.road_preview import show

        records, now, _ = library(db, principal.organization_id, True)
        result = show(request, records, now)
        if "ar" in request.query_params:
            remember_language(result, request.query_params.get("ar") == "1")
        return result
    records, now, info = library(db, principal.organization_id, demo)
    if guided:
        from crr import journey

        return journey.quote(
            records,
            now,
            demo,
            material,
            application,
            extra_fee=invited.enabled(request)
            and request.query_params.get("example_fee") == "extra",
        )
    v = (
        defaults()
        if demo and not material and not application
        else {"demo": str(int(demo)), "s0_material_id": material, "r0_application_id": application}
    )
    return page("Improve a route", HEADER + editor(records, info, v))


@router.post(ROOT)
async def submit(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, api.READ)
    if not request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
        return page("Use the planner form", HEADER, 415)
    if len(await request.body()) > 64000:
        return page("Form too large", HEADER, 413)
    records, now, info = library(db, principal.organization_id, False)
    v = {}
    try:
        v = await _form(request)
        if v.get("demo") == "1":
            records, now, info = library(db, principal.organization_id, True)
        if v.get("guided") == "1":
            from crr import journey

            return journey.quote(
                records,
                now,
                v.get("demo") == "1",
                v.get("s0_material_id", ""),
                v.get("r0_application_id", ""),
                v,
            )
        report = engine.plan(parse(v), records, now.date())
    except (LookupError, ValueError, DomainError) as exc:
        if isinstance(exc, ValidationError):
            issue = exc.errors()[0]
            message = "Check " + ".".join(map(str, issue["loc"])) + " · " + issue["msg"]
        else:
            message = str(exc)
        return page(
            "Check inputs",
            HEADER + f'<p role="alert">{esc(message)}</p>' + editor(records, info, v),
            422,
        )
    if v.get("download") == "yes":
        return JSONResponse(
            report,
            headers={
                "Cache-Control": "no-store",
                "Content-Disposition": 'attachment; filename="crr-review.json"',
            },
        )
    return page("Route comparison", HEADER + result(report) + editor(records, info, v))
