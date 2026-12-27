"""Workspace entry, review queue and comparison for synthetic direct sales."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from io import StringIO

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from pydantic import ValidationError
from sqlalchemy import select

from crr import recipient_api as api
from crr import recipient_discovery as discovery
from crr.domain.errors import DomainError
from crr.models import OutboxEvent
from crr.recipient_screen import COLUMNS, Lot, Report
from crr.recipient_service import CASE
from crr.workspace_api import _esc, _form, _page, _require

ROOT = "/workspace/recipients"
router = APIRouter(prefix=ROOT, default_response_class=HTMLResponse)
STYLE = """<style>
main {margin:auto;max-width:960px;overflow-wrap:anywhere}
fieldset {border:0;padding:12px 0;min-width:0}
legend,summary {font-weight:650}
.fields {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(185px,100%),1fr));gap:12px}
.fields input, textarea {box-sizing:border-box;width:100%;padding:9px;border:1px solid #82919d;
 border-radius:5px;background:white;margin-top:4px;font-size:16px}
textarea {font:14px monospace;white-space:pre;overflow:auto}
button {background:#105646;color:white;border:0;border-radius:6px;padding:10px;cursor:pointer}
button[value=reject]{background:#853a28}
summary {cursor:pointer;padding:10px 0}
.hero {background:#153831;color:white;padding:20px;border-radius:8px;line-height:1.6}
main p {line-height:1.5}
main h2{margin:4px 0 10px}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(132px,1fr));gap:12px;margin:12px 0}
dt{font-size:13px;color:#4a596a}
dd{margin:3px 0;font-weight:600;font-variant-numeric:tabular-nums}
button:disabled{background:#69727a;cursor:not-allowed}
.result{font-size:1.12rem;font-weight:650}
.card{padding:18px}
input,button{max-width:100%;box-sizing:border-box}
textarea{line-height:1.6}
.lead-select{cursor:pointer;font-size:16px;font-weight:650;color:#105646;padding:8px 0}
.lead-select input{accent-color:#105646;vertical-align:middle;width:18px;height:18px}
.lead-select:not(:has(input:checked)) + .fields{display:none}
.card:has(.lead-select input:checked){border:2px solid #105646}
form:has(.lead-select):not(:has(.lead-select input:checked)) .batch{display:none}
article p{margin:6px 0}
body nav{line-height:1.8}
main h1{letter-spacing:-.03em}
.hero strong{font-size:1.25rem}
</style>"""


def page(title, body, status=200):
    response = _page(title, STYLE + body, status_code=status, mobile=True)
    response.headers["Cache-Control"] = "no-store"
    return response


def sample():
    today = api._now().date()
    until = today + timedelta(days=14)
    csv = ",".join(COLUMNS) + "\n"
    for name, site, capacity, price, freight in [
        ("Mill A", "North", 15, 780, 400),
        ("Mill B", "East", 10, 820, 1100),
        ("Mill C", "West", 4, 920, 200),
    ]:
        csv += f"{name},{site},Pulp,REV1,paper,corrugated,A,bales,{capacity},{price},20,"
        csv += f"{freight},100,{until},moisture,percent,M1,max,8\n"
    return {
        "batch": "DEMO-1",
        "family": "paper",
        "subfamily": "corrugated",
        "grade": "A",
        "physical_form": "bales",
        "tonnes": "10",
        "current_net_sar": "6000",
        "lab_issuer": "Synthetic lab",
        "lab_reference": "TEST-42",
        "lab_batch": "DEMO-1",
        "lab_method": "M1",
        "lab_property_code": "moisture",
        "lab_unit": "percent",
        "lab_value": "7",
        "lab_uncertainty": "0.2",
        "lab_observed": str(today),
        "lab_valid_through": str(until),
        "recipients_csv": csv,
    }


def fields(model, values, prefix=""):
    items = []
    for key in model.model_fields:
        name = prefix + key
        label = key.replace("_", " ").capitalize().replace("sar", "SAR")
        kind = "date" if key in ("observed", "valid_through") else "text"
        value = _esc(values.get(name, ""))
        items.append(
            f'<label>{label}<input name="{name}" type="{kind}" value="{value}" '
            f"{'required' if not prefix else ''}></label>"
        )
    return '<div class="fields">' + "".join(items) + "</div>"


def editor(values, error=""):
    csv_text = _esc(values.get("recipients_csv", ""))
    message = f'<p role="alert" class="infeasible">{_esc(error)}</p>' if error else ""
    return f"""
    {message}
    <p>Compare one whole lot with direct offers. Use synthetic data only.
    <a href="{ROOT}?example=1">Load three example quotes</a></p>
    <form method="post" action="{ROOT}">
    <fieldset><legend>1. Current arrangement</legend>
    <p>Enter total net SAR for this lot after costs. A disposal fee is negative.</p>
    {fields(Lot, values)}</fieldset>
    <fieldset><legend>2. Third-party lab report</legend>
    <p>Enter one measured property with absolute uncertainty in the same unit.
    Leave all report fields blank if unavailable. Missing evidence blocks ranking.</p>
    {fields(Report, values, "lab_")}</fieldset>
    <fieldset><legend>3. Recipient quotes</legend>
    <p><a href="{ROOT}/template.csv">Download sample CSV</a>. Paste CSV or load a UTF-8 file.
    Price and handling are SAR per tonne. Freight and QA are totals per lot.
    Enter 0 for a confirmed zero cost. Leave unknown costs empty.</p>
    <label>Load CSV <input id="quotes" type="file" accept=".csv"></label>
    <label>Quotes (up to 25)
    <textarea name="recipients_csv" rows="6" required>{csv_text}</textarea>
    </label></fieldset><button>Submit for independent review</button></form>
    <script>
    document.querySelector('#quotes').onchange=async function() {{
       const file=this.files[0]; if(!file)return;
       const box=this.form.elements.recipients_csv;
       box.value="";
       if(file.size>64000){{alert("CSV must be at most 64000 bytes.");return;}}
       box.value=await file.text();
    }}
    </script>"""


@router.get("/template.csv")
def template(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, api.READ)
    return Response(
        sample()["recipients_csv"],
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=recipient-quotes.csv"},
    )


@router.get("")
def home(request: Request, db: api.DB, example: bool = False, reuse: str | None = None):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, api.READ)
    recent = db.scalars(
        select(OutboxEvent)
        .where(
            OutboxEvent.organization_id == principal.organization_id,
            OutboxEvent.aggregate_type == CASE,
        )
        .order_by(OutboxEvent.occurred_at.desc())
        .limit(20)
    )
    links = "".join(
        f'<li><a href="{ROOT}/{r.aggregate_id}">{r.occurred_at:%Y-%m-%d %H:%M} UTC'
        f" · {_esc(r.aggregate_id[-8:])}</a></li>"
        for r in recent
        if api.can_discover(principal) or not r.payload.get("demands")
    )
    body = f"<h2>Recent comparisons</h2><ul>{links}</ul>" if links else ""
    body = '<p><a href="/workspace/paths">Explore resources and uses</a></p>' + body
    if api.can_discover(principal):
        body = '<p><a href="/workspace/sources">Industrial sources</a></p>' + body
        body = f'<p><a href="{ROOT}/find">Find recipients from recorded demand</a></p>' + body
    if "admin:*" in principal.scopes or api.WRITE.issubset(principal.scopes):
        values = sample() if example else {"recipients_csv": ",".join(COLUMNS) + "\n"}
        if reuse:
            prior = api.load(request, db, principal, reuse)
            if prior["recipients"][0].get("demand"):
                return RedirectResponse(f"{ROOT}/find", 303)
            # Carry forward the quotes only. A new batch needs fresh evidence and review.
            stream = StringIO()
            writer = csv.DictWriter(stream, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(row["profile"] for row in prior["recipients"])
            values = {"recipients_csv": stream.getvalue()}
            body += "<p>Quotes copied. Check validity and enter the new lot and report.</p>"
        body += editor(values)
    elif not body:
        body = "<p>No lots waiting for review.</p>"
    return page("Compare recipient quotes", body)


@router.post("")
async def submit(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, api.WRITE)
    values = await _form(request)
    lab = {k: values.get("lab_" + k, "").strip() for k in Report.model_fields}
    try:
        body = api.Intake.model_validate(
            {
                "lot": {k: values.get(k, "") for k in Lot.model_fields},
                "report": lab if any(lab.values()) else None,
                "recipients_csv": values.get("recipients_csv", ""),
            }
        )
        ref = api.intake(request, db, principal, body)
    except ValidationError as exc:
        errors = ", ".join(" ".join(map(str, e["loc"])) for e in exc.errors())
        return page("Check the inputs", editor(values, "Check these fields: " + errors), 422)
    except DomainError as exc:
        return page("Check the inputs", editor(values, str(exc)), 422)
    return RedirectResponse(f"{ROOT}/{ref}", 303)


def details(record):
    cells = []
    for name, value in record.items():
        label = name.replace("_sar_t", " (SAR/t)").replace("_sar", " (SAR)").replace("_", " ")
        if name == "capacity_t":
            label = "Capacity (t)"
        cells.append(
            f"<div><dt>{_esc(label)}</dt>"
            f"<dd>{_esc(value if value is not None else 'unknown')}</dd></div>"
        )
    return "<dl>" + "".join(cells) + "</dl>"


TERMS = {
    "capacity_t": "Confirmed capacity (t)",
    "price_sar_t": "Price (SAR/t)",
    "handling_sar_t": "Handling (SAR/t)",
    "freight_sar": "Freight (total SAR)",
    "qa_sar": "QA (total SAR)",
    "quote_through": "Quote valid through",
}


def hidden(key, value):
    return f'<input type="hidden" name="{_esc(key)}" value="{_esc(value)}">'


def find_form(request, values, error=""):
    links = " ".join(
        f'<a href="{ROOT}/find?example={i}">{_esc(item["subfamily"])}</a>'
        for i, item in enumerate(getattr(request.app.state, "discovery_examples", []))
    )
    examples = f"<p>Try an example · {links}</p>" if links else ""
    alert = f'<p role="alert">{_esc(error)}</p>' if error else ""
    return page(
        "Find recipients",
        f"""
    <p><a href="{ROOT}">Back to comparisons</a></p>
    <div class="hero"><strong>What do you have?</strong>
    <div>Check your whole lot against recorded demand in this organization.
    Synthetic data only. No contacts or offers are created.</div></div>
    {alert}{examples}
    <form method="post" action="{ROOT}/find" class="card">
    <p>Use the required state code for subfamily. Codes must match exactly.</p>
    {fields(discovery.Search, values)}
    <button>Find recipients</button></form>""",
        422 if error else 200,
    )


@router.get("/find")
def start_search(request: Request, db: api.DB, example: int | None = None):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, api.READ | {"demands:read"})
    examples = getattr(request.app.state, "discovery_examples", [])
    values = examples[example] if example is not None and 0 <= example < len(examples) else {}
    return find_form(request, values)


def _inputs(labels, values, prefix=""):
    html = ""
    for key, label in labels.items():
        name = prefix + key
        kind = "date" if key == "quote_through" else "text"
        html += f'<label>{_esc(label)}<input name="{_esc(name)}" type="{kind}" '
        html += f'value="{_esc(values.get(name, ""))}"></label>'
    return f'<div class="fields">{html}</div>'


def _lead(row, index, allow, values, lot):
    closes = datetime.fromisoformat(row["closes"]).strftime("%d %b %Y, %H:%M UTC")
    p = row["profile"]
    title = f"{p['recipient']} · {p['site']}"
    body = f'<article class="card"><h2>{_esc(title)}</h2>'
    body += f"<p>{_esc(p['application'])} · {_esc(p['reference'])}"
    body += f" · revision {row['version']}</p>"
    if row["remaining_t"] is not None:
        body += f"<p>{row['minimum_t']} t minimum · {row['remaining_t']} t remaining"
        body += f" · closes {closes}</p>"
    sign = "≤" if p["bound"] == "max" else "≥"
    criterion = f"{p['property_code']} {sign} {p['limit']} {p['unit']}"
    body += f"<p>Evidence needed · {_esc(criterion)} using {_esc(p['method'])}"
    body += f" · specification {_esc(p['specification'])}</p>"
    if row["blockers"]:
        why = " · ".join(row["blockers"]).replace("_", " ").lower()
        body += f'<p class="infeasible">Excluded · {_esc(why)}</p>'
    elif allow:
        prefix = f"q{index}_"
        body += hidden(prefix + "demand_id", row["demand_id"]) + hidden(
            prefix + "version", row["version"]
        )
        if values.get(prefix + "demand_id") != row["demand_id"] or values.get(
            prefix + "version"
        ) != str(row["version"]):
            values = {}
        checked = "checked" if values.get(prefix + "select") else ""
        body += f"""<details><summary>What to ask this site</summary>
        <p>Can the {_esc(p["site"])} site accept {_esc(lot.tonnes)} t of
        {_esc(lot.subfamily)} (grade {_esc(lot.grade)}, {_esc(lot.physical_form)})
        before {closes}? Confirm {_esc(criterion)} by {_esc(p["method"])},
        required documents and any other restrictions. Please specify capacity,
        price and handling per tonne, total freight and QA in SAR, and quote expiry.</p>
        </details><label class="lead-select">
        <input type="checkbox" name="{prefix}select" {checked}>"""
        body += f" Include {_esc(p['recipient'])} for review</label>"
        body += _inputs(TERMS, values, prefix)
    return body + "</article>"


def _results(request, db, principal, lot, values, error=""):
    after = values.get("after") or None
    data = discovery.search(
        db, principal.organization_id, lot, request.app.state.unit_registry, api._now(), after
    )
    coverage = data["coverage"]
    count = sum(not r["blockers"] for r in data["results"])
    allow = "admin:*" in principal.scopes or api.WRITE.issubset(principal.scopes)
    inputs = "".join(hidden(k, v) for k, v in lot.model_dump().items())
    noun = "site" if count == 1 else "sites"
    body = f"""<p><a href="{ROOT}/find">New search</a></p>
    <div class="hero"><strong>{count} {noun} to check on this page</strong>
    <div>{_esc(lot.tonnes)} t · {_esc(lot.subfamily)} · grade {_esc(lot.grade)}
    · {_esc(lot.physical_form)}</div></div>
    <p>{coverage["scanned"]} records checked · {coverage["skipped"]} skipped.
    Confirm capacity and price with each site before comparing.</p>"""
    if error:
        body += f'<p class="infeasible" role="alert">{_esc(error)}</p>'
    ideas = data["use_ideas"]
    if ideas["items"]:
        body += '<aside class="card"><h2>Possible uses to investigate</h2>'
        body += "<p>Reviewed references only. No recipient request or price.</p>"
        for idea in ideas["items"]:
            body += f"<p><strong>{_esc(idea['application'])}</strong> · {_esc(idea['reference'])}"
            body += f" · Evidence needed: {_esc(idea['evidence_needed'])}</p>"
        body += "</aside>"
    if ideas["truncated"]:
        body += '<p>See more in <a href="/workspace/sources">Industrial sources</a>.</p>'
    if not count:
        body += "<p>No eligible demand here. Check the material codes and exclusions.</p>"
    if cursor := coverage["next_cursor"]:
        body += f'<form method="post" action="{ROOT}/find">{inputs}{hidden("after", cursor)}'
        body += "<button>Next records</button> · Select quotes on one page at a time.</form>"
    body += f'<form method="post" action="{ROOT}/find/compare">{inputs}'
    body += hidden("after", after or "")
    if count and allow:
        body += "<p>Select sites to enter quoted terms. Use 0 only for a confirmed zero cost.</p>"
    for i, row in enumerate(data["results"]):
        body += _lead(row, i, allow, values, lot)
    if count and allow:
        body += '<section class="card batch"><h2>Batch and current arrangement</h2>'
        body += _inputs({"batch": "Batch", "current_net_sar": "Current net (total SAR)"}, values)
        body += "<h2>Batch report</h2><p>Use one report for all selected sites."
        body += " Enter absolute uncertainty in the same unit as the reading.</p>"
        body += fields(Report, values, "lab_")
        body += "<button>Submit for independent review</button></section>"
    return page("Recorded demand", body + "</form>", 422 if error else 200)


@router.post("/find")
@router.post("/find/compare")
async def search_or_submit(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    submit_quotes = request.url.path.endswith("/compare")
    api.require(request, principal, (api.WRITE if submit_quotes else api.READ) | {"demands:read"})
    values = await _form(request)
    if len(values.get("after", "")) > 80:
        return find_form(request, values, "Invalid page. Search again.")
    try:
        lot = discovery.Search.model_validate(
            {k: values.get(k, "") for k in discovery.Search.model_fields}
        )
    except ValidationError:
        return find_form(request, values, "Use exact material codes and a positive tonnage.")
    if not submit_quotes:
        return _results(request, db, principal, lot, values)
    quotes = []
    for i in range(discovery.PAGE):
        prefix = f"q{i}_"
        if values.get(prefix + "select"):
            version = values.get(prefix + "version", "")
            quotes.append(
                {
                    **{k: values.get(prefix + k, "") for k in TERMS},
                    "demand_id": values.get(prefix + "demand_id", ""),
                    "version": int(version) if version.isdecimal() and len(version) < 16 else 0,
                }
            )
    try:
        body = discovery.Submission.model_validate(
            {
                "lot": {
                    **lot.model_dump(),
                    "batch": values.get("batch", ""),
                    "current_net_sar": values.get("current_net_sar", ""),
                },
                "report": {k: values.get("lab_" + k, "") for k in Report.model_fields},
                "quotes": quotes,
            }
        )
        ref = api.intake(request, db, principal, body)
    except ValidationError as exc:
        errors = ", ".join(" ".join(map(str, e["loc"])) for e in exc.errors())
        # A new result ordering must never attach a previous price to the wrong site.
        return _results(request, db, principal, lot, values, "Check these fields: " + errors)
    except DomainError as exc:
        return _results(request, db, principal, lot, {}, str(exc))
    return RedirectResponse(f"{ROOT}/{ref}", 303)


@router.get("/{ref}")
def result(ref: str, request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    data = api.load(request, db, principal, ref)
    rows = data["recipients"]
    names = ["Current arrangement"] if "current" in data["best_ids"] else []
    for r in rows:
        if r["qualification_id"] in data["best_ids"]:
            p = r["profile"]
            names.append(f"{p['recipient']} / {p['site']} / {p['application']}")
    title = {
        "ABSTAIN": "No comparable offer yet",
        "HIGHER_NET": "Highest reviewed net value",
        "TIE": "Equal net value",
        "KEEP_CURRENT": "Keep the current arrangement",
    }[data["outcome"]]
    eligible = sum(r["economics"] is not None for r in rows)
    body = f"""<p><a href="{ROOT}">All comparisons</a></p>
    <div class="hero"><h2>{title}</h2><strong>{_esc(" · ".join(names))}</strong>
    <div>{eligible} of {len(rows)} quotes comparable
    · Current net SAR {data["lot"]["current_net_sar"]}
    · As of {data["as_of"]} UTC</div></div>
    <p>Modelled supplier proceeds only. No authorization to transact or ship.</p>
    <h2>Lot and lab declaration</h2>{details(data["lot"])}
    {details(data["report"]) if data["report"] else "No lab report supplied."}"""
    if rows[0].get("demand"):
        body += f'<p><a href="{ROOT}/find">Check current demand for a new lot</a></p>'
    elif "admin:*" in principal.scopes or api.WRITE.issubset(principal.scopes):
        body += f'<p><a href="{ROOT}?reuse={_esc(ref)}">Reuse quotes for another lot</a></p>'
    for row in rows:
        profile = row["profile"]
        qid = row["qualification_id"]
        body += (
            f'<article class="card"><h2>{_esc(profile["recipient"])} · {_esc(profile["site"])}</h2>'
        )
        if source := row.get("demand"):
            body += f"<p>Demand {_esc(source['demand_id'])} · revision {source['version']}"
            body += f" · {_esc(source['reference'])}</p>"
        if money := row["economics"]:
            net = money["net_sar"]
            body += f'<p class="feasible result">Net SAR {net} '
            body += f"· Change SAR {money['delta_sar']}</p>"
            body += details({k: v for k, v in money.items() if k not in ("delta_sar", "net_sar")})
        else:
            body += (
                '<p class="unknown">'
                + _esc(" · ".join(row["blockers"]).replace("_", " ").lower())
                + "</p>"
            )
        expand = "open" if principal.actor_id in request.app.state.synthetic_reviewers else ""
        body += (
            f"<details {expand}><summary>Quote and criteria</summary>{details(profile)}</details>"
        )
        if row["reason"]:
            body += f"<p>Review · {_esc(row['reason'])}</p>"
        if (
            principal.actor_id != data["submitted_by"]
            and principal.actor_id in request.app.state.synthetic_reviewers
            and ("admin:*" in principal.scopes or api.REVIEW.issubset(principal.scopes))
            and row["review_status"] == "PENDING_EVIDENCE"
        ):
            disabled = "" if row["blockers"] == ["INDEPENDENT_REVIEW_REQUIRED"] else "disabled"
            body += f"""<form method="post" action="{ROOT}/{ref}/{qid}">
            <label>Review reason <input name="reason" maxlength="500" required></label>
            <button name="decision" value="accept" {disabled}>Confirm profile and report</button>
            <button name="decision" value="reject">Reject</button></form>"""
        body += "</article>"
    return page("Recipient comparison", body)


@router.post("/{ref}/{qid}")
async def review(ref: str, qid: str, request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    try:
        body = api.Review.model_validate(await _form(request))
        api.decide(request, db, principal, ref, qid, body)
    except ValidationError:
        return page("Review incomplete", "Enter a review reason and decision.", 422)
    except DomainError as exc:
        return page("Review blocked", _esc(exc), 409)
    return RedirectResponse(f"{ROOT}/{ref}", 303)
