"""Industrial source intake, preview, review and direct handoff to lot discovery."""

from __future__ import annotations

import csv
from datetime import timedelta
from io import StringIO
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from pydantic import ValidationError

from crr import industrial_source_api as commands
from crr import industrial_sources as sources
from crr import recipient_api as api
from crr.domain.errors import DomainError
from crr.recipient_workspace import ROOT as RECIPIENTS
from crr.recipient_workspace import details, hidden, page
from crr.workspace_api import _esc, _form, _require

IMPORT_SCRIPT = """
    const picker=document.getElementById("source-file");
    picker.onchange=async function(){
      const file=this.files[0];if(!file)return;
      const box=this.form.elements.csv_text;box.value="";
      if(file.size>64000){alert("Maximum size is 64,000 bytes.");return;}
      box.value=await file.text();
    };
    const kind=document.querySelector('select[name="kind"]');
    kind.onchange=()=>{const terms=document.querySelector(".terms");
      terms.hidden=terms.disabled=kind.value!=="REQUEST";};
    kind.onchange();
    """

ROOT = "/workspace/sources"
router = APIRouter(prefix=ROOT, default_response_class=HTMLResponse)
STYLE = """<style>
.source-nav{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin:12px 0 22px}
.source-nav a,article a{color:var(--accent);
text-decoration-thickness:1px;text-underline-offset:3px}
.state{font-size:.8rem;text-transform:uppercase;letter-spacing:.08em;font-weight:700}
.stage{border-inline-start:4px solid #ae631d}
.accepted{border-inline-start-color:#147451}
article header{display:flex;align-items:baseline;justify-content:space-between;gap:8px;
 flex-wrap:wrap}
article h2{font-size:1.22rem}
.actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.secondary{background:#e4eee9;color:#123f36}
.source-grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr))}
.source-grid article{margin:0}
.source-grid article:has(details[open]){grid-column:1/-1}
form select{min-height:40px;display:block;width:100%;margin-top:4px}
input[type=checkbox]{accent-color:#105646;width:17px;height:17px;vertical-align:middle}
.error{color:#8c2f19;background:#fff1e9;padding:12px}
</style>"""
LABELS = {
    "reference": "Source reference",
    "revision": "Revision (start at 1)",
    "issuer": "Issued by",
    "kind": "Record type",
    "subfamily": "Material code",
    "minimum_t": "Minimum lot (t)",
    "requested_t": "Requested quantity (t)",
    "property_code": "Property code",
    "bound": "Limit type",
}


def allowed(principal, scopes):
    return "admin:*" in principal.scopes or scopes.issubset(principal.scopes)


def encode(rows):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=sources.COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def examples():
    today = api._now().date()
    common = dict(
        issuer="Demo industrial network",
        revision="1",
        observed=str(today),
        valid_through=str(today + timedelta(days=14)),
        family="metal",
        subfamily="copper",
        grade="A",
        physical_form="offcuts",
    )
    return encode(
        [
            dict(
                **common,
                reference="IN-101",
                kind="USE",
                application="Decorative sheet stock",
                evidence_needed="Check surface condition and alloy suitability",
            ),
            dict(
                **common,
                reference="IN-102",
                kind="REQUEST",
                application="Wire feedstock",
                evidence_needed="Batch purity report",
                recipient="Example Cable Works",
                site="East",
                specification="T1",
                minimum_t="2",
                requested_t="12",
                property_code="purity",
                method="P1",
                unit="percent",
                bound="min",
                limit="98",
            ),
        ]
    )


def nav():
    return f"""{STYLE}<div class="source-nav"><a href="{RECIPIENTS}">Compare quotes</a>
    <a href="{RECIPIENTS}/find">Find recipients</a><a href="{ROOT}">Source inbox</a></div>"""


def control(k, values):
    label = LABELS.get(k, k.replace("_", " ").capitalize())
    value = _esc(values.get(k, "1" if k == "revision" else ""))
    if k in ("kind", "bound"):
        opts = (
            [("USE", "Possible use"), ("REQUEST", "Recipient request")]
            if k == "kind"
            else [("", "Select"), ("min", "Minimum"), ("max", "Maximum")]
        )
        options = "".join(
            f'<option value="{v}" {"selected" if v == value else ""}>{name}</option>'
            for v, name in opts
        )
        return f'<label>{label}<select name="{k}">{options}</select></label>'
    kind = "date" if k in ("observed", "valid_through") else "text"
    return f'<label>{label}<input type="{kind}" name="{k}" value="{value}"></label>'


def editor(values):
    basics = "".join(control(k, values) for k in sources.COLUMNS if k not in sources.REQUEST_FIELDS)
    extra = "".join(control(k, values) for k in sources.REQUEST_FIELDS)
    text = _esc(values.get("csv_text", ""))
    return f"""
    <div class="hero"><strong>What did you learn?</strong>
    <div>A possible use helps investigate a material. A recipient request also needs a
    named site, quantities and a measurable specification. Both need review.</div></div>
    <details class="card" {"open" if values and not text else ""}>
    <summary>Enter one source</summary>
    <form method="post" action="{ROOT}/preview">
    <p>Synthetic records only. Keep the reference stable for later revisions.</p>
    <div class="fields">{basics}</div>
    <fieldset class="terms"><legend>Recipient request only</legend>
    <p>Use the request for direct intake only. Record its declared minimum and total in tonnes.</p>
    <div class="fields">{extra}</div></fieldset>
    <button>Preview source</button></form></details>
    <details class="card" {"open" if text else ""}>
    <summary>Import a CSV or try two examples</summary>
    <p><a href="{ROOT}?example=true">Load copper examples</a> ·
    <a href="{ROOT}/sample.csv">Download sample CSV</a></p>
    <form method="post" action="{ROOT}/preview">
    <label>Local UTF-8 CSV <input type="file" accept=".csv" id="source-file"></label>
    <label>Source records (up to 25)
    <textarea name="csv_text" required rows="6">{text}</textarea></label>
    <button>Preview records</button></form></details>
    <script>{IMPORT_SCRIPT}</script>"""


def card(src, *, item=None, reviewer=False):
    status = item["status"] if item else "PREVIEW"
    label = "Recipient request" if src["kind"] == "REQUEST" else "Possible use"
    tone = "accepted" if status == "ACCEPTED" else ""
    body = f"""<article class="card stage {tone}"><header><span class="state">{label}</span>
    <span class="state">{status}</span></header>
    <h2>{_esc(src["application"])}</h2>
    <p>{_esc(src["subfamily"])} · {_esc(src["grade"])} · {_esc(src["physical_form"])}</p>
    <p>{_esc(src["issuer"])} · {_esc(src["reference"])} / v{src["revision"]}</p>
    <p>Valid through {src["valid_through"]} UTC</p>"""
    if src["kind"] == "REQUEST":
        body += f"<p>{_esc(src['recipient'])} · {_esc(src['site'])} · {src['requested_t']} t</p>"
    body += f"<details {'open' if not item else ''}><summary>Check source and conditions</summary>"
    body += details({k: v for k, v in src.items() if v is not None})
    if item:
        body += "<p>Submitted by " + _esc(item["submitted_by"]) + "</p>"
        if item["reviewed_by"]:
            body += (
                "<p>Review by "
                + _esc(item["reviewed_by"])
                + " · "
                + _esc(item["review_reason"])
                + "</p>"
            )
        if item["withdrawal_reason"]:
            body += "<p>Withdrawal · " + _esc(item["withdrawal_reason"]) + "</p>"
        if reviewer and status in ("PENDING", "ACCEPTED"):
            buttons = (
                (
                    '<button name="decision" value="accept">Accept for discovery</button> '
                    '<button name="decision" value="reject">Reject</button>'
                )
                if status == "PENDING"
                else ('<button name="decision" value="withdraw">Withdraw from discovery</button>')
            )
            body += f"""<form method="post" action="{ROOT}/{item["record_id"]}/review">
            <label>Reason for decision <input required maxlength="500" name="reason"></label>
            {buttons}</form>"""
    body += "</details>"
    if status == "ACCEPTED":
        fields = "".join(
            hidden(k, src[k]) for k in ("family", "subfamily", "grade", "physical_form")
        )
        body += f"""<form action="{RECIPIENTS}/find" method="post">{fields}
        <label>My lot (tonnes) <input name="tonnes" required inputmode="decimal"></label>
        <button>Check my lot</button></form>"""
    return body + "</article>"


def error(message):
    return f'<p role="alert" class="error">{_esc(message)}</p>'


@router.get("")
def home(
    request: Request,
    db: api.DB,
    after: str | None = None,
    example: bool = False,
    q: str = "",
    pending: bool = False,
):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, commands.READ)
    try:
        data = sources.inbox(
            db, principal.organization_id, api._now(), after=after, query=q, pending=pending
        )
    except DomainError as exc:
        return page("Source inbox", nav() + error(exc), 422)
    reviewer = principal.actor_id in request.app.state.synthetic_reviewers and allowed(
        principal, commands.REVIEW
    )
    body = nav()
    if allowed(principal, commands.WRITE):
        body += editor({"csv_text": examples()} if example else {})
    if reviewer:
        body += (
            "<p>Review the original declaration. Accept a request only if the site, dates, "
            "quantities and test conditions are explicit. No approval to transact follows.</p>"
        )
    body += f"""
    <form method="get" action="{ROOT}" class="card">
    <div class="fields"><label>Search by material, use, organization, site or reference
    <input name="q" maxlength="80" value="{_esc(q)}" type="search"></label></div>
    <div class="actions"><label><input type="checkbox" name="pending" value="true"
    {"checked" if pending else ""}> Awaiting review only</label>
    <button>Search sources</button><a href="{ROOT}">Clear</a></div></form>
    <h2>Source records</h2><div class="source-grid">"""
    if not data["items"]:
        body += "<p>No matching records.</p>" if q or pending else "<p>No records yet.</p>"
    for item in data["items"]:
        body += card(
            item["source"],
            item=item,
            reviewer=reviewer and principal.actor_id != item["submitted_by"],
        )
    body += "</div>"
    if cursor := data["next_cursor"]:
        params = _esc(urlencode({"after": cursor, "q": q, "pending": pending}))
        body += f'<a href="{ROOT}?{params}">Older records</a>'
    return page("Industrial sources", body)


@router.get("/sample.csv")
def template(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, commands.WRITE)
    return Response(
        examples(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=industrial-sources.csv"},
    )


@router.post("/preview")
async def preview(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, commands.WRITE)
    values = await _form(request)
    raw = (
        values["csv_text"]
        if "csv_text" in values
        else encode([{k: values.get(k, "") for k in sources.COLUMNS}])
    )
    try:
        rows = sources.parse(raw, api._now().date())
    except DomainError as exc:
        return page("Check source fields", nav() + error(exc) + editor(values), 422)
    body = nav()
    can_advise = allowed(principal, {"intelligence:advise"})
    if can_advise and values.get("check") in ("deterministic-fallback", "laya-local"):
        note = commands.advise(request, db, principal, rows[0], values["check"])
        body += '<p role="status" class="card">' + _esc(note) + "</p>"
    if can_advise:
        body += f"""<form method="post" action="{ROOT}/preview">{hidden("csv_text", raw)}
        <p>Optional family check for the first material code. Advisory only.</p>
        <button class="secondary" name="check" value="deterministic-fallback">Ask Jev</button>
        <button class="secondary" name="check" value="laya-local">Check with local Laya</button>
        </form>"""
    body += "".join(card(r.model_dump(mode="json")) for r in rows)
    body += f"""<form method="post" action="{ROOT}/import">{hidden("csv_text", raw)}
    <label><input type="checkbox" name="confirm" required>
    These records are synthetic and may be shared within this organization.</label>
    <button>Submit for independent review</button></form>"""
    return page("Review before submitting", body)


@router.post("/import")
async def save(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    form = await _form(request)
    try:
        body = commands.Import(
            csv_text=form.get("csv_text", ""), confirm_synthetic_sharing=form.get("confirm") == "on"
        )
        commands.import_rows(request, db, principal, body)
    except (ValidationError, DomainError) as exc:
        return page(
            "Check import",
            nav()
            + error(
                str(exc) if isinstance(exc, DomainError) else "Check CSV size and required fields."
            )
            + editor(form),
            422,
        )
    return RedirectResponse(ROOT, 303)


@router.post("/{record}/review")
async def decide(record: str, request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    try:
        action = sources.Action.model_validate(await _form(request))
        commands.review(request, db, principal, record, action)
    except (ValidationError, DomainError) as exc:
        return page(
            "Review blocked",
            nav()
            + error(
                str(exc) if isinstance(exc, DomainError) else "A decision and reason are required."
            ),
            409,
        )
    return RedirectResponse(ROOT, 303)
