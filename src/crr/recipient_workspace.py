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

IMPORT_SCRIPT = """
    document.querySelector('#quotes').onchange=async function() {
       const file=this.files[0]; if(!file)return;
       const box=this.form.elements.recipients_csv;
       box.value="";
       if(file.size>64000){alert("CSV must be at most 64000 bytes.");return;}
       box.value=await file.text();
    }
    """

ROOT = "/workspace/recipients"
router = APIRouter(prefix=ROOT, default_response_class=HTMLResponse)
STYLE = """<style>

fieldset {border:0;padding:12px 0;min-width:0}
legend,summary {font-weight:650}
.fields {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(185px,100%),1fr));gap:12px}
.fields input, textarea {box-sizing:border-box;width:100%;padding:9px;border:1px solid #82919d;
 border-radius:5px;background:var(--surface);margin-top:4px;font-size:16px}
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
.lead-select{cursor:pointer;font-size:16px;font-weight:650;color:var(--accent);padding:8px 0}
.lead-select input{accent-color:#105646;vertical-align:middle;width:18px;height:18px}
.lead-select:not(:has(input:checked)) + .fields{display:none}
.card:has(.lead-select input:checked){border:2px solid #105646}
form:has(.lead-select):not(:has(.lead-select input:checked)) .batch{display:none}
article p{margin:6px 0}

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


def tr(en, ar):
    from crr.workspace_ui import current

    return ar if current.get().arabic else en


def localized(title, body, status=200):
    from crr.journey import screen

    return screen(title, STYLE + body, status)


AR_LABEL = {
    "batch": "الدفعة",
    "family": "الفئة",
    "subfamily": "رمز المادة",
    "grade": "الدرجة",
    "physical_form": "الشكل المادي",
    "tonnes": "الوزن بالطن",
    "current_net_sar": "الصافي الحالي للدفعة بالريال",
    "issuer": "جهة الإصدار",
    "reference": "المرجع",
    "method": "طريقة القياس",
    "property_code": "رمز الخاصية",
    "unit": "الوحدة",
    "value": "القراءة",
    "uncertainty": "عدم اليقين المطلق",
    "observed": "تاريخ القياس",
    "valid_through": "صالح حتى",
    "recipient": "المستلم",
    "site": "الموقع",
    "application": "الاستخدام",
    "specification": "المواصفة",
    "bound": "نوع الحد",
    "limit": "الحد",
    "capacity_t": "الطاقة بالطن",
    "price_sar_t": "السعر بالريال للطن",
    "handling_sar_t": "المناولة بالريال للطن",
    "freight_sar": "إجمالي النقل بالريال",
    "qa_sar": "إجمالي الفحص بالريال",
    "quote_through": "العرض صالح حتى",
}


def fields(model, values, prefix=""):
    items = []
    for key in model.model_fields:
        name = prefix + key
        label = key.replace("_", " ").capitalize().replace("sar", "SAR")
        label = tr(label, AR_LABEL.get(key, label))
        kind = "date" if key in ("observed", "valid_through") else "text"
        value = _esc(values.get(name, ""))
        items.append(
            f'<label>{label}<input name="{name}" type="{kind}" value="{value}" '
            f"{'required' if not prefix else ''}></label>"
        )
    return '<div class="fields">' + "".join(items) + "</div>"


def single(values, error=""):
    title = tr("Compare a quote", "قارن عرضاً")
    alert = f'<p role="alert">{_esc(error)}</p>' if error else ""

    def group(keys):
        labels = {k: tr(TERMS.get(k, k.replace("_", " ").capitalize()), AR_LABEL[k]) for k in keys}
        return _inputs(labels, values, "offer_")

    criteria = [k for k in COLUMNS if k not in TERMS and k != "bound"]
    options = "".join(
        f'<option value="{key}" {"selected" if values.get("offer_bound") == key else ""}>{
            name
        }</option>'
        for key, name in [
            ("", tr("Select", "اختر")),
            ("min", tr("Minimum", "أدنى")),
            ("max", tr("Maximum", "أقصى")),
        ]
    )
    return localized(
        title,
        f"""
    <a href="{ROOT}">{tr("All comparisons", "كل المقارنات")}</a>
    <p>{
            tr(
                "Synthetic only. Blank costs are unknown. Enter zero only if confirmed.",
                "استخدم بيانات افتراضية فقط. التكلفة الفارغة مجهولة. أدخل صفراً عند التأكد فقط.",
            )
        }</p>
    {alert}<form method="post" action="{ROOT}">{hidden("single", 1)}
    <section class="card"><h2>{
            tr("Batch and current total net in SAR", "الدفعة وصافي قيمتها الحالية بالريال")
        }</h2>{fields(Lot, values)}</section>
    <section class="card"><h2>{tr("Offer terms", "شروط العرض")}</h2>{group(TERMS)}
    <details {"open" if error or not values.get("offer_recipient") else ""}><summary>{
            tr("Recipient and required specification", "المستلم والمواصفات المطلوبة")
        }</summary>
    {group(criteria)}<label>{tr("Limit type", "نوع الحد")}<select required name="offer_bound">{
            options
        }</select></label></details></section>
    <details {"open" if error else ""}><summary>{
            tr("Lab report · required for ranking", "تقرير المختبر · مطلوب للمفاضلة")
        }</summary>
    {fields(Report, values, "lab_")}</details>
    <button>{tr("Submit for independent review", "إرسال للمراجعة المستقلة")}</button></form>""",
        422 if error else 200,
    )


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
    <script>{IMPORT_SCRIPT}</script>"""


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
def home(
    request: Request,
    db: api.DB,
    example: bool = False,
    reuse: str | None = None,
    single_quote: bool = False,
    bulk: bool = False,
):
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
        if single_quote:
            if example:
                offer = next(csv.DictReader(StringIO(values["recipients_csv"])))
                values.update({"offer_" + k: v for k, v in offer.items()})
            return single(values)
        if not example and not reuse and not bulk:
            links_html = (
                f"<h2>{tr('Recent comparisons', 'المقارنات الأخيرة')}</h2><ul>{links}</ul>"
                if links
                else ""
            )
            discover = (
                f'<p><a href="{ROOT}/find">{
                    tr("Find recipients from recorded demand", "ابحث عن مستلمين من الطلب المسجل")
                }</a> · <a href="/workspace/sources">{
                    tr("Industrial sources", "المصادر الصناعية")
                }</a></p>'
                if api.can_discover(principal)
                else ""
            )
            return localized(
                tr("Compare recipient quotes", "قارن عروض المستلمين"),
                f"""
            <section class="flow"><h2>{
                    tr("What would you keep after costs?", "كم يتبقى لك بعد التكاليف؟")
                }</h2>
            <p>{
                    tr(
                        "Compare the whole batch. Ranking requires independent review.",
                        "قارن الدفعة بترتيبك الحالي. تتطلب المفاضلة مراجعة مستقلة.",
                    )
                }</p>
            <a class="proceed" href="{ROOT}?single_quote=1&amp;example=1">{
                    tr("Try one example quote", "جرّب عرضاً افتراضياً")
                }</a>
            <p><a href="{ROOT}?single_quote=1">{
                    tr("Enter a synthetic quote", "أدخل عرضاً افتراضياً")
                }</a></p></section>
            {discover}<p><a href="/workspace/paths">{
                    tr("Explore resources and uses", "استكشف المواد والاستخدامات")
                }</a></p>
            {links_html}<details><summary>{tr("Multiple quotes", "عروض متعددة")}</summary>
            <p><a href="{ROOT}?example=1">{
                    tr("Load three example quotes", "حمّل ثلاثة عروض افتراضية")
                }</a></p>
            <a href="{ROOT}?bulk=1">{tr("Import CSV", "استيراد CSV")}</a></details>""",
            )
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
    one = values.get("single") == "1"
    if one:
        stream = StringIO()
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerow({k: values.get("offer_" + k, "") for k in COLUMNS})
        values["recipients_csv"] = stream.getvalue()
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
        if one:
            return single(values, tr("Check these fields", "راجع الحقول") + " · " + errors)
        return page("Check the inputs", editor(values, "Check these fields: " + errors), 422)
    except DomainError as exc:
        if one:
            return single(values, str(exc))
        return page("Check the inputs", editor(values, str(exc)), 422)
    return RedirectResponse(f"{ROOT}/{ref}", 303)


def details(record):
    cells = []
    for name, value in record.items():
        label = name.replace("_sar_t", " (SAR/t)").replace("_sar", " (SAR)").replace("_", " ")
        if name == "capacity_t":
            label = "Capacity (t)"
        cells.append(
            f"<div><dt>{_esc(tr(label, AR_LABEL.get(name, label)))}</dt>"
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
    examples = f"""<p>{tr("Try an example", "جرّب مثالاً")} · {links}</p>""" if links else ""
    alert = f'<p role="alert">{_esc(error)}</p>' if error else ""
    return localized(
        tr("Find recipients", "ابحث عن مستلمين"),
        f"""
    <p><a href="{ROOT}">{tr("Back to comparisons", "العودة للمقارنات")}</a></p>
    <div class="hero"><strong>{tr("What do you have?", "ما المادة المتوفرة لديك؟")}</strong>
    <div>{
            tr(
                "Check recorded demand for your batch. No contact or offer is created.",
                "قارن دفعتك بطلب مؤسستك المسجل. البيانات افتراضية ولا تُنشأ عروض أو اتصالات.",
            )
        }</div></div>
    {alert}{examples}
    <form method="post" action="{ROOT}/find" class="card">
    <p>{
            tr(
                "Use the required state code for subfamily. Codes must match exactly.",
                "استخدم رمز الحالة المطلوب للمادة. يجب أن تتطابق الرموز تماماً.",
            )
        }</p>
    {fields(discovery.Search, values)}
    <button>{tr("Find recipients", "ابحث عن مستلمين")}</button></form>""",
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
    from crr import invited

    if invited.enabled(request) and example is None:
        return localized(
            tr("Find recipients", "ابحث عن مستلمين"),
            named_search(db, principal)
            + f'<p><a href="/workspace/paths">{
                tr("Describe a material", "صف المادة")
            }</a> · <a href="{ROOT}/find?example=-1">{tr("Advanced search", "بحث متقدم")}</a></p>',
        )
    return find_form(request, values)


def _inputs(labels, values, prefix=""):
    html = ""
    for key, label in labels.items():
        name = prefix + key
        kind = "date" if key == "quote_through" else "text"
        html += f'<label>{_esc(tr(label, AR_LABEL.get(key, label)))}<input name="{
            _esc(name)
        }" type="{kind}" '
        html += f'value="{_esc(values.get(name, ""))}"></label>'
    return f'<div class="fields">{html}</div>'


def _lead(row, index, allow, values, lot, prior=None):
    closes = datetime.fromisoformat(row["closes"]).strftime("%d %b %Y, %H:%M UTC")
    p = row["profile"]
    title = f"{p['recipient']} · {p['site']}"
    body = f'<article class="card"><h2>{_esc(title)}</h2>'
    body += f"<p>{_esc(p['application'])} · {_esc(p['reference'])}"
    body += f""" · {tr("revision", "الإصدار")} {row["version"]}</p>"""
    if row["remaining_t"] is not None:
        body += f"""<p>{tr("Minimum (t)", "الحد الأدنى بالطن")} {row["minimum_t"]} ·
        {tr("Remaining (t)", "المتبقي بالطن")} {row["remaining_t"]} ·
        {tr("Closes", "الإغلاق")} <bdi>{closes}</bdi></p>"""
    sign = "≤" if p["bound"] == "max" else "≥"
    criterion = f"{p['property_code']} {sign} {p['limit']} {p['unit']}"
    body += f"""<p>{tr("Evidence needed", "الأدلة المطلوبة")} · <bdi>{_esc(criterion)}</bdi>
    {tr("using", "باستخدام")} {_esc(p["method"])} ·
    {tr("Specification", "المواصفة")} {_esc(p["specification"])}</p>"""
    if row["blockers"]:
        why = " · ".join(row["blockers"]).replace("_", " ").lower()
        body += f'<p class="infeasible">{tr("Excluded", "مستبعد")} · {_esc(why)}</p>'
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
        question = tr(
            "Can you accept this entire batch before closing? Confirm the test method, "
            "documents, capacity, price, handling, freight, QA costs and quote expiry.",
            "هل يمكنكم قبول الدفعة قبل الإغلاق؟ أكدوا طريقة الفحص والمستندات والطاقة "
            "والسعر وتكاليف المناولة والشحن والجودة وصلاحية العرض.",
        )
        body += f"""<details><summary>{tr("What to ask this site", "ماذا تسأل الموقع؟")}</summary>
        <p>{_esc(lot.subfamily)} · {_esc(lot.tonnes)} {tr("t", "طن")} · {question}</p>
        </details><label class="lead-select">
        <input type="checkbox" name="{prefix}select" {checked}>
        {tr("Include for review", "إضافة للمراجعة")} · {_esc(p["recipient"])}</label>"""
        if prior:
            date, terms = prior
            body += f"<p>{tr('Your previous quote', 'عرضك السابق')} · {date} · {
                terms['price_sar_t']
            } {tr('SAR/t', 'ر.س للطن')}</p>"
            body += f'<button formaction="{ROOT}/find" name="reuse" value="{prefix}">{
                tr("Load terms for editing", "تحميل الشروط للتعديل")
            }</button>'
        opened = "open" if checked or any(values.get(prefix + k) for k in TERMS) else ""
        body += f"""<details {opened}><summary>{tr("Quote terms", "شروط العرض")}</summary>
        {_inputs(TERMS, values, prefix)}</details>"""
    return body + "</article>"


def recipient_order(row):
    # Prioritize expiring leads within this page. Keep the original quote field indices.
    return bool(row["blockers"]), len(row["blockers"]), datetime.fromisoformat(row["closes"])


def _results(request, db, principal, lot, values, error=""):
    after = values.get("after") or None
    data = discovery.search(
        db, principal.organization_id, lot, request.app.state.unit_registry, api._now(), after
    )
    coverage = data["coverage"]
    count = sum(not r["blockers"] for r in data["results"])
    allow = "admin:*" in principal.scopes or api.WRITE.issubset(principal.scopes)
    inputs = "".join(hidden(k, v) for k, v in lot.model_dump().items())
    body = f"""<p><a href="{ROOT}/find">{tr("New search", "بحث جديد")}</a></p>
    <div class="hero"><strong>{tr("Sites to check on this page", "المواقع المرشحة هنا")} · {
        count
    }</strong>
    <div>{_esc(lot.tonnes)} {tr("t", "طن")} · {_esc(lot.subfamily)} ·
    {tr("Grade", "الدرجة")} {_esc(lot.grade)} · {_esc(lot.physical_form)}</div></div>
    <p>{tr("Checked", "تم فحصها")} {coverage["scanned"]} ·
    {tr("Skipped", "تم تجاوزها")} {coverage["skipped"]}.
    {tr("Confirm capacity and price before comparing.", "أكد الطاقة والسعر قبل المقارنة.")}</p>"""
    if error:
        body += f'<p class="infeasible" role="alert">{_esc(error)}</p>'
    ideas = data["use_ideas"]
    if ideas["items"]:
        body += f"""<aside class="card"><h2>{
            tr("Possible uses to investigate", "استخدامات محتملة")
        }</h2>
        <p>{tr("References only. No request or price.", "مراجع فقط دون طلب أو سعر.")}</p>"""
        for idea in ideas["items"]:
            body += f"<p><strong>{_esc(idea['application'])}</strong> · {_esc(idea['reference'])}"
            body += f" · {tr('Evidence needed', 'الأدلة المطلوبة')} · {
                _esc(idea['evidence_needed'])
            }</p>"
        body += "</aside>"
    if ideas["truncated"]:
        body += '<p>See more in <a href="/workspace/sources">Industrial sources</a>.</p>'
    if not count:
        body += tr(
            "<p>No eligible demand here. Check the material codes and exclusions.</p>",
            "<p>لا يوجد طلب مطابق. راجع الرموز وأسباب الاستبعاد.</p>",
        )
    if cursor := coverage["next_cursor"]:
        body += f'<form method="post" action="{ROOT}/find">{inputs}{hidden("after", cursor)}{
            hidden("batch", values.get("batch", ""))
        }'
        body += tr(
            "<button>Next records</button> · Select quotes on one page at a time.</form>",
            "<button>التالي</button> اختر العروض من صفحة واحدة.</form>",
        )
    body += f'<form method="post" action="{ROOT}/find/compare">{inputs}'
    body += hidden("after", after or "")
    if count and allow:
        body += tr(
            "<p>Select sites and enter terms. Use 0 only for a confirmed zero cost.</p>",
            "<p>اختر المواقع وأدخل الشروط. استخدم صفراً لتكلفة صفرية مؤكدة فقط.</p>",
        )
    from crr import invited

    prior = (
        previous_terms(request, db, principal, lot, values.get("batch"), data["results"])
        if allow and invited.enabled(request)
        else {}
    )
    body += f"<p>{
        tr(
            'On this page, fewer blockers rank first, then earlier deadlines.',
            'في هذه الصفحة تظهر المواقع الأقل عوائق ثم الأقرب انتهاءً.',
        )
    }</p>"
    ordered = sorted(enumerate(data["results"]), key=lambda item: recipient_order(item[1]))
    for rank, (i, row) in enumerate(ordered, 1):
        key = row["demand_id"], row["version"]
        prefix = f"q{i}_"
        if (
            not error
            and values.get("reuse") == prefix
            and key in prior
            and values.get(prefix + "demand_id") == key[0]
            and values.get(prefix + "version") == str(key[1])
        ):
            values.update({prefix + k: v for k, v in prior[key][1].items()})
            body += f'<p role="status">{
                tr(
                    "Terms loaded. Check each amount and expiry before submitting.",
                    "تم تحميل الشروط. تحقق من المبالغ والصلاحية قبل الإرسال.",
                )
            }</p>'
        body += f"<small>{tr('Review order', 'ترتيب المراجعة')} {rank}</small>"
        body += _lead(row, i, allow, values, lot, prior.get(key))
    if count and allow:
        body += f'<section class="card batch"><h2>{
            tr("Batch and current arrangement", "الدفعة والوضع الحالي")
        }</h2>'
        body += _inputs({"batch": "Batch", "current_net_sar": "Current net (total SAR)"}, values)
        body += f"""<h2>{tr("Batch report", "تقرير الدفعة")}</h2>
        <p>{
            tr(
                "Use one report. State absolute uncertainty in the reading unit.",
                "استخدم تقريراً واحداً وعدم اليقين المطلق بوحدة القراءة.",
            )
        }</p>"""
        body += fields(Report, values, "lab_")
        body += f"""<button>{
            tr("Submit for independent review", "إرسال للمراجعة المستقلة")
        }</button></section>"""
    return localized(tr("Recorded demand", "الطلب المسجل"), body + "</form>", 422 if error else 200)


@router.post("/find")
@router.post("/find/compare")
async def search_or_submit(request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    submit_quotes = request.url.path.endswith("/compare")
    api.require(request, principal, (api.WRITE if submit_quotes else api.READ) | {"demands:read"})
    values = await _form(request)
    from crr import invited

    if invited.enabled(request) and not submit_quotes and "material_choice" in values:
        match = next(
            (
                fields
                for _, fields in discovery.named_materials(db, principal.organization_id)
                if signature(fields) == values["material_choice"]
            ),
            None,
        )
        if not match:
            return localized(
                tr("Choose a current material", "اختر مادة حالية"), named_search(db, principal), 409
            )
        values.update(match)
    if len(values.get("after", "")) > 80:
        return find_form(request, values, "Invalid page. Search again.")
    try:
        lot = discovery.Search.model_validate(
            {k: values.get(k, "") for k in discovery.Search.model_fields}
        )
    except ValidationError:
        if invited.enabled(request) and "material_choice" in values:
            return localized(
                tr("Check the amount in tonnes", "تحقق من الكمية بالطن"),
                named_search(db, principal, values.get("tonnes"), values.get("batch", "")),
                422,
            )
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
    title = tr(
        title,
        {
            "ABSTAIN": "لا يوجد عرض قابل للمقارنة بعد",
            "HIGHER_NET": "أعلى قيمة صافية بعد المراجعة",
            "TIE": "تعادل في القيمة الصافية",
            "KEEP_CURRENT": "احتفظ بالترتيب الحالي",
        }[data["outcome"]],
    )
    eligible = sum(r["economics"] is not None for r in rows)
    body = f"""<p><a href="{ROOT}">{tr("All comparisons", "كل المقارنات")}</a></p>
    <div class="hero"><h2>{title}</h2><strong>{_esc(" · ".join(names))}</strong>
    <div>{eligible} / {len(rows)} {tr("quotes comparable", "عروض قابلة للمقارنة")}
    · {tr("Current net SAR", "الصافي الحالي بالريال")} {data["lot"]["current_net_sar"]}
    · {tr("As of", "حتى")} {data["as_of"]} UTC</div></div>
    <p>{
        tr(
            "Modelled supplier proceeds only. No authorization to transact or ship.",
            "تقدير لعائد المورد فقط. لا إذن للتعامل أو الشحن.",
        )
    }</p>
    <details><summary>{tr("Lot and lab declaration", "بيانات الدفعة والمختبر")}</summary>{
        details(data["lot"])
    }
    {
        details(data["report"])
        if data["report"]
        else tr("No lab report supplied.", "لا يوجد تقرير مختبر.")
    }</details>"""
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
            from crr import invited

            if invited.enabled(request):
                from crr.review_ui import economics

                body += economics(tr, data["lot"]["current_net_sar"], money["delta_sar"])
            body += f'<p class="feasible result">{tr("Net SAR", "الصافي بالريال")} {net} '
            body += f"· {tr('Change SAR', 'التغير بالريال')} {money['delta_sar']}</p>"
            body += details({k: v for k, v in money.items() if k not in ("delta_sar", "net_sar")})
        else:
            body += (
                '<p class="unknown">'
                + _esc(" · ".join(row["blockers"]).replace("_", " ").lower())
                + "</p>"
            )
        expand = "open" if principal.actor_id in request.app.state.synthetic_reviewers else ""
        body += f"<details {expand}><summary>{
            tr('Quote and criteria', 'العرض والمعايير')
        }</summary>{details(profile)}</details>"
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
            <label>{
                tr("Review reason", "سبب المراجعة")
            } <input name="reason" maxlength="500" required></label>
            <button name="decision" value="accept" {disabled}>{
                tr("Confirm profile and report", "تأكيد الملف والتقرير")
            }</button>
            <button name="decision" value="reject">{tr("Reject", "رفض")}</button></form>"""
        body += "</article>"
    return localized(tr("Recipient comparison", "مقارنة المستلمين"), body)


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


def named_search(db, principal, amount=None, batch=""):
    """Choosing an explicit description supplies a search filter, never evidence."""
    options = discovery.named_materials(db, principal.organization_id)
    if not options:
        return f"<p>{
            tr(
                'No shared requests found in the first 100 active records.',
                'لا توجد طلبات مشتركة في أول ١٠٠ سجل نشط.',
            )
        }</p>"
    choices = "".join(
        f'<option value="{_esc(signature(fields))}">{_esc(label)}</option>'
        for label, fields in options
    )
    return f"""<div class="intake"><form class="paper" method="post" action="{ROOT}/find">
    <h2>{tr("Who could use it?", "من يمكنه استخدامها؟")}</h2>
    <p>{
        tr(
            "Confirm grade and form. Based on the first 100 active requests.",
            "اختر الوصف فقط عند تطابق الدرجة والشكل. من أول ١٠٠ طلب نشط.",
        )
    }</p>
    <label>{
        tr("Material, grade and form", "المادة والدرجة والشكل")
    }<select required name="material_choice" dir="auto">
    <option value="">{tr("Choose a material", "اختر مادة")}</option>{choices}</select></label>
    {_inputs({"tonnes": "Tonnes", "batch": "Batch"}, {"tonnes": amount or "", "batch": batch})}
    <button>{tr("Find recipients", "ابحث عن مستلمين")}</button></form></div>"""


def signature(fields):
    from hashlib import sha256

    return sha256("\x00".join(fields.values()).encode()).hexdigest()


def previous_terms(request, db, principal, lot, batch, rows):
    """Restrict reuse to the same actor, lot and current request revision."""
    from crr import recipient_service

    if not batch:
        return {}
    history = db.scalars(
        select(OutboxEvent)
        .where(
            OutboxEvent.organization_id == principal.organization_id,
            OutboxEvent.actor_id == principal.actor_id,
            OutboxEvent.aggregate_type == CASE,
        )
        .order_by(OutboxEvent.occurred_at.desc(), OutboxEvent.id)
        .limit(10)
    ).all()
    keys = {(r["demand_id"], r["version"]) for r in rows if not r["blockers"]}
    now = api._now()
    found = {}
    for event in history:
        if not any(
            (s["demand_id"], s["version"]) in keys for s in event.payload.get("demands", [])
        ):
            continue
        record = recipient_service.comparison(
            db,
            principal.organization_id,
            event.aggregate_id,
            now,
            request.app.state.synthetic_reviewers,
            api.registry_for(request, principal),
        )
        if (
            not record
            or record["lot"]["batch"] != batch
            or any(record["lot"][k] != v for k, v in lot.model_dump().items())
        ):
            continue
        for item in record["recipients"]:
            demand = item["demand"]
            key = (demand["demand_id"], demand["version"])
            quote = item["profile"]
            if (
                key not in keys
                or key in found
                or set(item["blockers"]) - {"INDEPENDENT_REVIEW_REQUIRED"}
            ):
                continue
            if not quote["quote_through"] or quote["quote_through"] < now.date().isoformat():
                continue
            found[key] = (event.occurred_at.date(), {k: quote[k] for k in TERMS})
    return found
