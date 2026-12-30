"""Bilingual, development-only network planning and watched decisions."""

import csv
import json

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from crr import network_api as service
from crr import network_operations as ops
from crr import recipient_api as api
from crr.network_planning import Network
from crr.recipient_workspace import hidden
from crr.workspace_api import _esc as e
from crr.workspace_api import _form, _require

ROOT = "/workspace/network"
router = APIRouter()


def shell(ar, body, status=200, ref="", live=False):
    from urllib.parse import quote

    from crr.workspace_ui import current, frame, guarded_forms

    t = arabic if ar else english
    pilot = current.get().path == "/workspace/pilot"
    title = t("Pilot outcomes", "نتائج التجارب") if pilot else t("Network planning", "تخطيط الشبكة")
    path = "/workspace/pilot" if pilot else ROOT
    url = f"{path}?ar={int(not ar)}&amp;ref={quote(ref, safe='')}"
    if live:
        url += "&amp;live=1"
    headers = {
        "Cache-Control": "no-store",
        "Referrer-Policy": "same-origin",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
    }
    if live:
        headers["Refresh"] = "60"
    tools = f"""<div class="toolset">
    <a href="{ROOT}?ar={int(ar)}">{t("New plan", "خطة جديدة")}</a>
    <a href="/workspace/planner?demo=1">{t("Route terms", "شروط المسارات")}</a>
    <a lang="{t("ar", "en")}" href="{url}">{t("العربية", "English")}</a></div>"""
    note = t(
        "Synthetic only · One period · SAR · Review required. No dispatch.",
        "بيانات تجريبية فقط · فترة واحدة · ريال · المراجعة مطلوبة. لا يسمح بالتنفيذ.",
    )
    content = f'<div class="planning"><p>{note}</p>{body}</div>'
    return HTMLResponse(
        frame(title, guarded_forms(content, headers), ar=ar, extra=tools),
        status_code=status,
        headers=headers,
    )


def language(request, ar):
    from crr.workspace_ui import current

    return ar if "ar" in request.query_params else current.get().arabic


def english(en, ar):
    return en


def arabic(en, ar):
    return ar


def editor(t, body, write):
    from crr.decision_case import label, road_case

    case_note = ""
    if body.demo and len(body.bids) == 1:
        for fee in (False, True):
            case = road_case(extra_fee=fee)
            if body == case.network():
                case_note = f"<p>{label(case.version(), t)}</p>"
                break
    data = body.model_dump(mode="json")
    plants = data.pop("plants")
    fields = ""
    for i, p in enumerate(plants):
        fields += f"""<fieldset><legend>{e(p["processor"])}</legend>
        {hidden(f"processor{i}", p["processor"])}
        <label>{t("Capacity (t)", "الطاقة (طن)")}
        <input name="cap{i}" required value="{e(p["capacity_t"])}" dir="ltr"></label>
        <label>{t("Test extra tonnes", "اختبار زيادة بالطن")}
        <input name="extra{i}" required value="{e(p["extra_t"])}" dir="ltr"></label></fieldset>"""
    terms = ""
    for i, b in enumerate(data["bids"]):
        terms += f"""<fieldset><legend>{e(b["name"])} · {e(b["processor"])}</legend>
        <p>{t("Dispatch fee per run", "رسم الإرسال للرحلة")}
        <bdi>{e(b["dispatch_sar"])} SAR</bdi></p>
        <label>{t("Price per tonne", "السعر للطن")}
        <input name="price{i}" dir="ltr" required value="{e(b.pop("price_sar_input_t"))}"></label>
        <label>{t("Valid through", "صالح حتى")}
        <input name="date{i}" type="date" required value="{e(b.pop("quote_through"))}"></label>
        </fieldset>"""
    for i, k in enumerate(data["needs"]):
        terms += f"""<label>{e(k["buyer"])} · {t("Demand (t)", "الطلب (طن)")}
        <input name="demand{i}" required dir="ltr" value="{e(k.pop("demand_t"))}"></label>"""
    save = (
        '<button name="action" value="watch">' + t("Watch this plan", "متابعة الخطة") + "</button>"
    )
    return f"""{case_note}<form method="post"><section>
    <h2>{t("Shared processing capacity", "طاقة المعالجة المشتركة")}</h2>
    {hidden("count", len(plants))}<div class="grid">{fields}</div>
    <details><summary>{t("Prices, expiry and demand", "الأسعار والصلاحية والطلب")}</summary>
    <div class="grid">{terms}</div></details>
    {hidden("terms", json.dumps(data))}
    <button name="action" value="solve">{t("Compare plans", "مقارنة الخطط")}</button>
    <button name="action" value="export">{t("Export JSON", "تصدير JSON")}</button>
    {save if write else ""}</section></form>
    <details><summary>{t("Load a complete plan", "تحميل خطة كاملة")}</summary>
    <form method="post"><label>{t("Synthetic JSON", "بيانات افتراضية JSON")}
    <textarea name="document" rows="12" dir="ltr">
    {e(body.model_dump_json(indent=2))}</textarea></label>
    <button name="action" value="load">{t("Load and compare", "تحميل ومقارنة")}</button>
    </form></details>"""


def report(t, r):
    best = r["best"]
    title = t("Downside value for review", "القيمة في السيناريو المتحفظ للمراجعة")
    selected = e(" + ".join(best["selected"])) or t(
        "Keep current arrangements", "الإبقاء على الوضع الحالي"
    )
    html = f"""<section class="hero"><p>{title} · {e(r["as_of"])}</p>
    <strong>{selected} · {e(best["downside_sar"])}</strong>
    {t("Largest first", "الأكبر أولاً")} {e(r["greedy"]["downside_sar"])} ·
    {t("Difference", "الفرق")} {e(r["improvement_sar"])} ·
    {t("Equal solutions", "حلول متساوية")} {best["equal_optima"]}</section>"""
    html += f"<p>{
        t(
            'Change in SAR versus current terms. Compare with taking the largest gain first.',
            'التغير بالريال عن الوضع الحالي. قارن باختيار أكبر مكسب أولاً.',
        )
    }</p>"
    html += '<div class="grid">'
    for k, name in [
        ("supplier_sar", t("Suppliers", "الموردون")),
        ("buyer_sar", t("Buyers", "المشترون")),
    ]:
        html += f"<section><h2>{name}</h2>"
        for party, value in r[k].items():
            html += f"<p>{e(party)} · {e(value)}</p>"
        html += "</section>"
    html += "</div>"
    html += t("Unassigned batches", "دفعات غير مخصصة") + " · " + e(", ".join(r["retained"]) or "—")
    for trial in r["capacity_trials"]:
        html += f"""<section>
        <h2>{t("Capacity test", "اختبار الطاقة")} · {e(trial["processor"])}</h2>
        <p>+{e(trial["extra_t"])} {t("tonnes", "طن")} ·
        {t("Maximum extra value before expansion cost", "أقصى قيمة إضافية قبل تكلفة التوسعة")}
        {e(trial["ceiling_sar"])}</p>
        {t("Revised selection", "الاختيار المعدل")} · {e(" + ".join(trial["selected"]) or "—")}
        </section>"""
    html += t("Trials are separate. Never add their gains.", "الاختبارات منفصلة ولا تُجمع مكاسبها.")
    states = {
        "ROBUST": "موجب للطرفين",
        "BLOCKED": "محظور",
        "SENSITIVE": "حساس للتغيرات",
        "RENEGOTIATE": "إعادة التفاوض",
        "KEEP_CURRENT": "الإبقاء على الوضع الحالي",
    }
    reasons = {
        "CAPACITY": "تجاوز الطاقة",
        "QUOTE_INACTIVE": "عرض غير ساري",
        "NO_FUNCTIONAL_PATH": "الاستخدام غير متوافق",
        "UNKNOWN_VOLUME": "كمية مجهولة",
        "MISSING_INPUT": "بيانات ناقصة",
        "CONFLICT": "تعارض في المتطلبات",
        "BASELINE_MISMATCH": "اختلاف خط الأساس",
        "REFRESH_QUOTE": "يلزم تحديث العرض",
        "BELOW_MINIMUM": "أقل من الحد الأدنى",
    }
    for row in r["options"]:
        blockers = [t(k.replace("_", " ").title(), reasons.get(k, k)) for k in row["blockers"]]
        state = row["status"]
        value = row.get("adverse", {}).get("joint_delta_sar", "—")
        html += f"""<details><summary>{e(row["id"])} · {e(row["processor"])} →
        {e(row["buyer"])} · {t(state, states[state])} · {e(value)}</summary>
        <p>{e(", ".join(row["lots"]))}</p>{e(row["quote"])} ·
        {t("Valid through", "صالح حتى")} {e(row["through"])}
        <p>{e(", ".join(blockers))}</p></details>"""
    return html


def writable(tier, principal):
    return tier == "team" and (
        "admin:*" in principal.scopes or api.WRITE.issubset(principal.scopes)
    )


@router.get(ROOT)
def home(request: Request, db: api.DB, ar: bool = False, ref: str = "", live: bool = False):
    principal, redirect = _require(request, db)
    if redirect:
        if request.app.state.nazmak and request.app.state.nazmak.preview:
            return redirect
        if getattr(request.app.state, "network_plans", {}):
            return RedirectResponse(f"/workspace/login?network=1&ar={int(ar)}", 303)
        return redirect
    tier = service.access(request, principal)
    ar = language(request, ar)
    t = arabic if ar else english
    write = writable(tier, principal)
    from crr import invited

    if invited.enabled(request) and not live and request.query_params.get("expert") != "1":
        from crr import version_workspace

        return version_workspace.home(request, db, principal, ar, tier, ref)
    if ref:
        data = service.check(request, db, principal, ref)
        labels = {
            "PLAN_CHANGED": "تغيرت الخطة",
            "VALUE_DOWN": "انخفضت القيمة",
            "PROFILE_UNAVAILABLE": "الملف غير متاح",
            "BLOCKED": "محظور",
            "EXPIRING": "ينتهي العرض خلال أسبوع",
            "CAPACITY": "فرصة زيادة الطاقة",
        }
        html = f"""<a href="{ROOT}?ar={int(ar)}&amp;ref={e(ref)}&amp;live={int(not live)}">
    {t("Pause refresh", "إيقاف التحديث") if live else t("Refresh each minute", "تحديث كل دقيقة")}
        </a><section role="status"><h2>{t("Alerts", "التنبيهات")}</h2>"""
        messages = {
            "PLAN_CHANGED": "Plan changed",
            "VALUE_DOWN": "Value decreased",
            "PROFILE_UNAVAILABLE": "Profile unavailable",
            "BLOCKED": "Blocked offer",
            "EXPIRING": "Quote expires within a week",
            "CAPACITY": "Additional capacity could help",
        }

        def describe(code):
            key, _, detail = code.partition(":")
            return f"{t(messages[key], labels[key])} {e(detail)}"

        for code in data["alerts"]:
            html += f"<p>{describe(code)}</p>"
        if not data["alerts"]:
            html += t("No active alerts", "لا توجد تنبيهات")
        html += "</section>"
        health = getattr(request.app.state, "network_health", {"status": "off"})
        statuses = {
            "off": "متوقفة",
            "starting": "قيد البدء",
            "ok": "تعمل",
            "failed": "فشلت",
            "degraded": "تعمل جزئياً",
        }
        state = health["status"]
        html += f"""<section><h2>{t("Server monitoring", "مراقبة الخادم")}</h2>
        {t(state, statuses[state])} · {e(health.get("checked", "—"))}
        <h3>{t("Recorded changes", "التغيرات المسجلة")}</h3>"""
        for event in ops.events(db, principal, ref):
            best = event["best"] or {}
            html += f"""<p>{e(event["at"])} · {e(best.get("downside_sar", "—"))}
            · {len(event["alerts"])} {t("alerts", "تنبيهات")}</p>"""
            html += "".join(f"<p>{describe(code)}</p>" for code in event["alerts"])
        html += f"""</section><details><summary>{t("Refresh quotes", "تحديث العروض")}</summary>
        <form method="post">{hidden("ref", ref)}
        <label>{t("One row per quote, including the header", "صف لكل عرض مع سطر العناوين")}
        <textarea name="quotes" dir="ltr" rows="6" required>{",".join(ops.HEADER)}
</textarea></label><button name="action" value="refresh">
        {t("Preview revision", "معاينة التحديث")}</button></form></details>"""
        html += f"<p>{t('Original downside estimate', 'التقدير المتحفظ الأصلي')} · <bdi>{
            e(data['baseline']['downside_sar'])
        } SAR</bdi></p>"
        if data["current"]:
            html += report(t, data["current"])
        if write:
            html += (
                f'<p><a href="/workspace/pilot?ar={int(ar)}&amp;ref={e(ref)}">'
                + t("Record outcome", "تسجيل النتيجة")
                + "</a></p>"
            )
            html += f"""<form method="post">{hidden("ref", ref)}<button name="action" value="stop">
            {t("Stop watching", "إلغاء المتابعة")}</button></form>"""
        return shell(ar, html, ref=ref, live=live)
    body = service.example()
    html = ""
    if tier == "team":
        html += (
            f'<p><a href="/workspace/pilot?ar={int(ar)}">'
            + t("Pilot records", "سجلات التجارب")
            + "</a></p>"
        )
        refs = service.listing(request, db, principal)
        if refs["active"]:
            html += f"<h2>{t('Recent watches', 'المتابعات الأخيرة')}</h2>"
            for key in refs["active"]:
                html += f'<a href="{ROOT}?ar={int(ar)}&amp;ref={e(key)}">{e(key[:12])}</a> '
    html += f'<p>{
        t(
            "Example network · Compare shared capacity or start with a material.",
            "شبكة افتراضية · قارن الطاقة المشتركة بين العروض. لاختبار مسارك ابدأ بمادة.",
        )
    } <a href="/workspace/paths">{t("Choose material", "اختر مادة")}</a></p>'
    try:
        html += report(t, service.compute(request, db, principal, body))
    except LookupError:
        html += t("Refresh expired profiles.", "حدّث الملفات المنتهية.")
    return shell(ar, html + editor(t, body, write))


@router.post(ROOT)
async def submit(request: Request, db: api.DB, ar: bool = False):
    principal, redirect = _require(request, db)
    if redirect:
        if request.app.state.nazmak and request.app.state.nazmak.preview:
            return redirect
        if getattr(request.app.state, "network_plans", {}):
            return RedirectResponse(f"/workspace/login?network=1&ar={int(ar)}", 303)
        return redirect
    tier = service.access(request, principal)
    ar = language(request, ar)
    t = arabic if ar else english
    if request.headers.get("origin") != str(request.base_url).rstrip("/"):
        return shell(ar, t("Use the original form.", "استخدم النموذج الأصلي."), 403)
    if not request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
        return shell(ar, "Unsupported form", 415)
    if len(await request.body()) > 128000:
        return shell(ar, "Form too large", 413)
    try:
        form = await _form(request)
        action = form["action"]
        from crr import invited

        if invited.enabled(request):
            from crr import version_workspace

            if action in version_workspace.ACTIONS:
                return version_workspace.submit(request, db, principal, ar, tier, form)
        url = f"{ROOT}?ar={int(ar)}"
        if action == "refresh":
            updated = ops.revision(request, db, principal, form["ref"], form["quotes"])
            body = Network.model_validate(updated["plan"])
            note = t("Original downside value", "القيمة الأصلية في السيناريو المتحفظ")
            html = f"<p>{note} · {e(updated['baseline']['downside_sar'])}</p>"
            return shell(
                ar, html + report(t, updated["report"]) + editor(t, body, writable(tier, principal))
            )
        if action == "stop":
            service.stop(request, db, principal, form["ref"])
            return RedirectResponse(url, 303)
        if action == "load":
            # An export is a snapshot. Only its plan can be used as input.
            document = json.loads(form["document"])
            if isinstance(document, dict) and set(document) == {"plan", "report"}:
                document = document["plan"]
            body = Network.model_validate(document)
            result = service.compute(request, db, principal, body)
            return shell(ar, report(t, result) + editor(t, body, writable(tier, principal)))
        if action not in {"solve", "watch", "export"}:
            raise ValueError
        raw = json.loads(form["terms"])
        if not isinstance(raw, dict) or "plants" in raw or not 1 <= int(form["count"]) <= 8:
            raise ValueError
        raw["plants"] = [
            dict(
                processor=form[f"processor{i}"],
                capacity_t=form[f"cap{i}"],
                extra_t=form[f"extra{i}"],
            )
            for i in range(int(form["count"]))
        ]
        for group, keys, limit in [
            ("bids", {"price": "price_sar_input_t", "date": "quote_through"}, 16),
            ("needs", {"demand": "demand_t"}, 16),
        ]:
            if not isinstance(raw[group], list) or len(raw[group]) > limit:
                raise ValueError
            for i, item in enumerate(raw[group]):
                if not isinstance(item, dict) or set(keys.values()).intersection(item):
                    raise ValueError
                item.update({key: form[f"{prefix}{i}"] for prefix, key in keys.items()})
        body = Network.model_validate(raw)
        if action == "watch":
            ref = service.save(request, db, principal, body)
            return RedirectResponse(url + "&ref=" + ref, 303)
        result = service.compute(request, db, principal, body)
        if action == "export":
            return JSONResponse(
                {"plan": body.model_dump(mode="json"), "report": result},
                headers={
                    "Cache-Control": "no-store",
                    "Content-Disposition": 'attachment; filename="network.json"',
                },
            )
        return shell(ar, report(t, result) + editor(t, body, writable(tier, principal)))
    except (ValueError, LookupError, RecursionError, csv.Error):
        return shell(
            ar, t("Check inputs and current profiles.", "تحقق من المدخلات والملفات الحالية."), 422
        )
