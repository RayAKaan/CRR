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
CSS = """body{margin:auto;max-width:960px;padding:20px;background:#f5f4ee;color:#172f2d;
font:16px/1.6 system-ui,sans-serif;overflow-wrap:anywhere}
fieldset{min-width:0}
section,details{background:white;border:1px solid #d3ded6;padding:16px;margin:14px 0}
.hero{background:#123c34;color:white;padding:24px}.hero strong{font-size:2rem;display:block}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr))}
a{color:#075748;text-underline-offset:3px}button,input,textarea{font:inherit;padding:9px;
box-sizing:border-box}input,textarea{width:100%;border:1px solid #76877e}
textarea{font:14px/1.5 monospace}button{background:#125648;color:white;border:none;
margin:6px 0;cursor:pointer}summary{cursor:pointer}h1,h2,p{margin:6px 0}
:focus-visible{outline:3px solid #bf6000;outline-offset:2px}
@media print{nav,form{display:none}section{break-inside:avoid}}"""


def shell(ar, body, status=200, ref="", live=False):
    t = arabic if ar else english
    title = t("Network planning", "تخطيط شبكة الموارد")
    lang = "ar" if ar else "en"
    direction = "rtl" if ar else "ltr"
    url = f"{ROOT}?ar={int(not ar)}&amp;ref={e(ref)}"
    headers = {
        "Cache-Control": "no-store",
        "Referrer-Policy": "same-origin",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
    }
    if live:
        headers["Refresh"] = "60"
    return HTMLResponse(
        f"""<!doctype html><html lang="{lang}" dir="{direction}">
    <head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title} · CRR</title><style>{CSS}</style></head><body>
    <nav><a href="{ROOT}?ar={int(ar)}">{t("New plan", "خطة جديدة")}</a> ·
    <a href="/workspace/planner?demo=1">{t("Route terms", "شروط المسار")}</a> ·
    <a href="{url}">{t("العربية", "English")}</a> ·
    <a href="/workspace/logout">{t("Sign out", "تسجيل الخروج")}</a></nav>
    <main><h1>{title}</h1><p>{
            t(
                "Synthetic only · One period · SAR · Review required. No dispatch.",
                "بيانات افتراضية فقط · فترة واحدة · ريال سعودي · المراجعة مطلوبة ولا يُسمح بالشحن.",
            )
        }</p>
    {body}</main></body></html>""",
        headers=headers,
        status_code=status,
    )


def english(en, ar):
    return en


def arabic(en, ar):
    return ar


def editor(t, body, write):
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
    return f"""<form method="post"><section>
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
    return tier == "team" and ("admin:*" in principal.scopes or api.WRITE <= principal.scopes)


@router.get(ROOT)
def home(request: Request, db: api.DB, ar: bool = False, ref: str = "", live: bool = False):
    principal, redirect = _require(request, db)
    if redirect:
        if getattr(request.app.state, "network_plans", {}):
            return RedirectResponse(f"/workspace/login?network=1&ar={int(ar)}", 303)
        return redirect
    tier = service.access(request, principal)
    t = arabic if ar else english
    write = writable(tier, principal)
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
    html += editor(t, body, write)
    try:
        html += report(t, service.compute(request, db, principal, body))
    except LookupError:
        html += t("Refresh expired profiles.", "حدّث الملفات المنتهية.")
    return shell(ar, html)


@router.post(ROOT)
async def submit(request: Request, db: api.DB, ar: bool = False):
    principal, redirect = _require(request, db)
    if redirect:
        if getattr(request.app.state, "network_plans", {}):
            return RedirectResponse(f"/workspace/login?network=1&ar={int(ar)}", 303)
        return redirect
    tier = service.access(request, principal)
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
            return shell(ar, editor(t, body, writable(tier, principal)) + report(t, result))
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
        return shell(ar, editor(t, body, writable(tier, principal)) + report(t, result))
    except (ValueError, LookupError, RecursionError, csv.Error):
        return shell(
            ar, t("Check inputs and current profiles.", "تحقق من المدخلات والملفات الحالية."), 422
        )
