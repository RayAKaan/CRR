"""Review a synthetic plan against the last saved forecast without replacing it."""

import csv
import json
from urllib.parse import quote

from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import ValidationError

from crr import network_api as api
from crr import network_operations as operations
from crr import review_ui as ui
from crr.network_planning import Network
from crr.network_workspace import ROOT, arabic, english, shell, writable
from crr.plan_review import EDITABLE, Projection, amend
from crr.recipient_workspace import hidden
from crr.workspace_api import _esc as e
from crr.workspace_ui import mark_invalid


def address(ar, ref=""):
    return f"{ROOT}?ar={int(ar)}&ref={quote(ref, safe='')}"


def version(t, event):
    name = ui.path(event.payload["baseline"], t)
    return f"{name} · {event.occurred_at:%Y-%m-%d %H:%M} UTC · {e(event.aggregate_id[-6:])}"


def controls(t, origin, body, ref="", quotes="", values=None):
    values = values or {}
    source = hidden("ref", ref) if ref else hidden("origin", origin.model_dump_json())
    fields = ""
    for group, keys in EDITABLE.items():
        parts = ""
        for i, item in enumerate(getattr(body, group)):
            data = item.model_dump(mode="json")
            title = data.get("name") or data.get("buyer") or data["processor"]
            parts += f"<fieldset><legend>{e(title)}</legend>"
            for key in keys:
                name = f"{key}_{i}"
                value = values.get(name, data[key])
                hint = " · YYYY-MM-DD" if key == "quote_through" else ""
                parts += f'<label>{t(*ui.FIELDS[key])}{hint}<input name="{
                    name
                }" dir="ltr" required value="{e(value)}"></label>'
            parts += "</fieldset>"
        fields += f'<div class="grid">{parts}</div>'
    return f"""<details {"open" if values else ""} id="terms"><summary>
    {t("Change capacity, demand or quote terms", "تعديل الطاقة والطلب وشروط العرض")}</summary>
    <form method="post">{source}{hidden("quotes", quotes)}{fields}
    <button name="action" value="compare_version">{t("Compare changes", "قارن التغييرات")}</button>
    </form></details>"""


def archive(t, ar, event, view, db, p):
    ref = event.aggregate_id
    saved = event.payload
    html = (
        f"<details><summary>{t('Saved inputs and history', 'المدخلات المحفوظة والسجل')}</summary>"
    )
    html += f"<p>{version(t, event)} · {ui.cash(saved['baseline']['downside_sar'])}</p>"
    if previous := saved.get("previous"):
        parent = api.owned(db, p, previous)
        if parent:
            html += f'<a href="{e(address(ar, previous))}">{
                t("Open previous version", "فتح النسخة السابقة")
            } · {version(t, parent)}</a>'
    if snap := saved.get("snapshot"):
        html += f"<p>{t('As saved', 'عند الحفظ')} · {e(snap['as_of'])}</p>"
        html += ui.allocation(t, Projection(view.plan, snap)) + ui.option_list(
            t, Projection(view.plan, snap)
        )
        html += f'<form method="post">{
            hidden("ref", ref)
        }<button name="action" value="download_saved">{
            t("Download saved plan and evidence", "تنزيل الخطة والأدلة المحفوظة")
        }</button></form>'
    else:
        html += f"<p>{
            t(
                'Older plan. Only the saved selection and total are available.',
                'خطة قديمة. يتوفر الاختيار والإجمالي المحفوظان فقط.',
            )
        }</p>"
    for event_data in operations.events(db, p, ref):
        html += f"<p>{e(event_data['at'])} · {e(', '.join(event_data['alerts']))}</p>"
    return html + "</details>"


def refresh(t, ref, text=""):
    return f"""<details {"open" if text else ""}><summary>{
        t("Replace the full quote set", "استبدال مجموعة العروض")
    }</summary>
    <form method="post">{hidden("ref", ref)}
    <label>{t("CSV with one new reference per quote", "بيانات CSV بمرجع جديد لكل عرض")}
    <textarea name="quotes" required dir="ltr" rows="5">{
        e(text or ",".join(operations.HEADER) + chr(10))
    }</textarea></label>
    <button name="action" value="compare_quotes">{t("Preview revision", "معاينة التحديث")}</button>
    </form></details>"""


def actions(t, view, write, origin, ref, quotes):
    form = hidden("ref", ref) if ref else hidden("origin", origin.model_dump_json())
    form += hidden("quotes", quotes)
    for group, keys in EDITABLE.items():
        for i, item in enumerate(getattr(view.plan, group)):
            for field in keys:
                form += hidden(f"{field}_{i}", getattr(item, field))
    if write:
        caption = (
            t("Save as a separate plan", "حفظ كخطة منفصلة")
            if ref
            else t("Save and watch", "حفظ ومتابعة")
        )
        form += f'<button name="action" value="save_version">{caption}</button>'
    form += f'<button name="action" value="export_version">{
        t("Export comparison", "تصدير المقارنة")
    }</button>'
    return f'<form method="post" class="buttons">{form}</form>'


def render(
    request, db, p, ar, tier, plan, report, *, origin=None, event=None, quotes="", edited=False
):
    t = arabic if ar else english
    write = writable(tier, p)
    ref = event.aggregate_id if event else ""
    view = Projection(plan, report)
    baseline = previous = None
    original = None
    source = origin or plan
    if event:
        source = Network.model_validate(event.payload["inputs"])
        baseline = event.payload["baseline"]
        original = source
        previous = event.payload.get("snapshot")
        if (
            not edited
            and event.payload.get("previous")
            and previous
            and previous | {"as_of": report["as_of"]} == report
        ):
            parent = api.owned(db, p, event.payload["previous"])
            if parent:
                original = Network.model_validate(parent.payload["inputs"])
                baseline = parent.payload["baseline"]
                previous = parent.payload.get("snapshot")
    elif origin:
        previous = api.compute(request, db, p, origin)
        baseline = previous["best"]
        original = origin
    state = t("Preview · unsaved", "معاينة · غير محفوظة")
    if event and not edited:
        state = (
            t("Saved · rechecked today", "محفوظة · أعيد فحصها اليوم") + " · " + version(t, event)
        )
    html = f'<div class="review"><p class="stamp">{state}</p>'
    if plan.demo and len(plan.bids) == 1:
        from crr.decision_case import label, road_case

        for extra in (False, True):
            case = road_case(extra_fee=extra)
            if plan == case.network():
                html += f'<p class="stamp">{label(case.version(), t)}</p>'
                break
    html += ui.headline(t, view, baseline)
    if event and edited:
        html += f'<a href="{e(address(ar, ref))}">{
            t("Return to saved version", "العودة للنسخة المحفوظة")
        }</a>'
    if not event or edited:
        html += actions(t, view, write, source, ref, quotes)
    elif write:
        html += f'<p><a class="proceed" href="/workspace/pilot?ar={int(ar)}&amp;ref={e(ref)}">{
            t("Reconcile a trial", "مطابقة نتائج التجربة")
        }</a></p>'
    html += controls(t, source, plan, ref, quotes)
    if baseline:
        html += ui.watch_actions(t, baseline, view.report)
    html += ui.route_map(t, view, baseline)
    html += ui.compare(t, view, baseline, original, previous)
    if event:
        html += archive(t, ar, event, Projection(source, report), db, p) + refresh(t, ref)
        html += f'<p><a href="{e(address(ar, ref))}&amp;expert=1">{
            t("Monitoring, live alerts and watch controls", "المراقبة والتنبيهات والتحكم بالمتابعة")
        }</a></p>'
    elif tier == "team":
        refs = api.listing(request, db, p)["active"]
        if refs:
            html += f"<h2>{t('Saved plans', 'الخطط المحفوظة')}</h2>"
            for key in refs:
                if item := api.owned(db, p, key):
                    html += f'<p><a href="{e(address(ar, key))}">{version(t, item)} · {
                        ui.cash(item.payload["baseline"]["downside_sar"])
                    }</a></p>'
    html += f"""<details><summary>{t("Expert tools", "أدوات متقدمة")}</summary>
    <form method="post"><label>{t("Load or inspect a full plan", "تحميل خطة كاملة أو فحصها")}
    <textarea name="document" dir="ltr" rows="9">{
        e(plan.model_dump_json(indent=2))
    }</textarea></label>
    <button name="action" value="load">{t("Load and compare", "تحميل ومقارنة")}</button></form>
    <a href="/workspace/planner?demo=1">{
        t("Multi-route planner", "مخطط متعدد المسارات")
    }</a></details></div>"""
    return shell(ar, html, ref=ref)


def home(request, db, p, ar, tier, ref):
    event = api.get_watch(request, db, p, ref) if ref else None
    plan = Network.model_validate(event.payload["inputs"]) if event else api.example()
    try:
        report = api.compute(request, db, p, plan)
    except LookupError:
        t = arabic if ar else english
        html = f'<p role="alert">{
            t(
                "A profile is unavailable. Check the source before replanning.",
                "أحد الملفات غير متاح. تحقق من المصدر قبل تعديل الخطة.",
            )
        }</p>'
        if event:
            html += archive(t, ar, event, Projection(plan, {}), db, p)
        return shell(
            ar,
            html + f'<a href="/workspace/paths">{t("Check profiles", "راجع الملفات")}</a>',
            ref=ref,
        )
    return render(request, db, p, ar, tier, plan, report, event=event)


def download(inputs, report):
    return JSONResponse(
        {"plan": inputs, "report": report},
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": 'attachment; filename="network.json"',
        },
    )


ACTIONS = {
    "compare_version",
    "compare_quotes",
    "save_version",
    "export_version",
    "download_saved",
    "load",
}


def submit(request, db, p, ar, tier, form):
    t = arabic if ar else english
    action = form["action"]
    ref = form.get("ref", "")
    event = api.get_watch(request, db, p, ref) if ref else None
    quotes = form.get("quotes", "")
    if action == "download_saved":
        if not event or "snapshot" not in event.payload:
            raise ValueError
        return download(event.payload["inputs"], event.payload["snapshot"])
    if action == "load":
        try:
            data = json.loads(form["document"])
            if isinstance(data, dict) and set(data) == {"plan", "report"}:
                data = data["plan"]
            plan = Network.model_validate(data)
            report = api.compute(request, db, p, plan)
        except (ValueError, LookupError, RecursionError):
            return shell(
                ar,
                f"""<form method="post"><label role="alert">{
                    t("Check the plan and current profiles.", "راجع الخطة والملفات الحالية.")
                }
            <textarea name="document" dir="ltr" rows="10" aria-invalid="true" autofocus>{
                    e(form["document"])
                }</textarea></label>
            <button name="action" value="load">{t("Try again", "حاول مجددًا")}</button></form>""",
                422,
            )
        return render(request, db, p, ar, tier, plan, report)
    origin = (
        Network.model_validate(event.payload["inputs"])
        if event
        else Network.model_validate_json(form["origin"])
    )
    if quotes or action == "compare_quotes":
        if not event:
            raise ValueError
        try:
            base = operations.revised(event.payload["inputs"], quotes)
        except (ValueError, csv.Error):
            return shell(
                ar,
                f'<p role="alert">{
                    t("Check every quote, date and revision.", "راجع كل عرض وتاريخه وإصداره.")
                }</p>'
                + refresh(t, ref, quotes),
                422,
                ref,
            )
    else:
        base = origin
    try:
        plan = base if action == "compare_quotes" else amend(base, form)
        report = api.compute(request, db, p, plan)
    except (ValueError, LookupError, KeyError) as exc:
        alert = t(
            "Check the limits, dates, prices and active profiles. Nothing saved.",
            "تحقق من الحدود والتواريخ والأسعار والملفات المتاحة. لم يتم الحفظ.",
        )
        editor = controls(t, origin, base, ref, quotes, form)
        invalid = ""
        if isinstance(exc, ValidationError):
            loc = exc.errors()[0]["loc"]
            if len(loc) == 3 and loc[2] in EDITABLE.get(loc[0], ()):
                field = loc[2]
                invalid = f"{field}_{loc[1]}"
                alert = t("Check this field", "راجع الحقل") + " · " + t(*ui.FIELDS[field])
        return shell(
            ar,
            mark_invalid(editor, invalid, alert),
            422,
            ref,
        )
    if action == "save_version":
        key = api.save(request, db, p, plan, parent=ref or None)
        return RedirectResponse(address(ar, key), 303)
    if action == "export_version":
        return download(plan.model_dump(mode="json"), report)
    return render(
        request,
        db,
        p,
        ar,
        tier,
        plan,
        report,
        origin=origin,
        event=event,
        quotes=quotes,
        edited=True,
    )
