"""Two-role synthetic outcome review, in the planning workspace."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from crr import network_api as service
from crr import pilot_outcomes as pilot
from crr import recipient_api as api
from crr.network_workspace import arabic, english, shell
from crr.recipient_workspace import hidden
from crr.workspace_api import _esc as e
from crr.workspace_api import _form, _require

router = APIRouter()
ROOT = "/workspace/pilot"
FIELDS = {
    "supplier_before": ("Supplier net before", "صافي المورد قبل"),
    "supplier_after": ("Supplier net after", "صافي المورد بعد"),
    "buyer_before": ("Buyer cost before", "تكلفة المشتري قبل"),
    "buyer_after": ("Buyer cost after", "تكلفة المشتري بعد"),
    "review_cost": ("Additional review cost", "تكلفة المراجعة الإضافية"),
    "fee": ("Simulated fee", "الرسوم الافتراضية"),
    "evidence": ("Synthetic evidence reference", "مرجع الدليل الافتراضي"),
}
CHOICES = {
    "keep": ("Keep", "إبقاء"),
    "switch": ("Switch", "تغيير"),
    "abstain": ("Abstain", "امتناع"),
}


def editor(t, ref, values=None):
    values = values or {}
    fields = "".join(
        f'<label>{t(*label)}<input required name="{key}" value="{e(values.get(key, ""))}"></label>'
        for key, label in FIELDS.items()
    )
    choices = "".join(
        f'<option value="{k}" {"selected" if values.get("disposition") == k else ""}>{
            t(*v)
        }</option>'
        for k, v in CHOICES.items()
    )
    return f"""<section><form method="post">{hidden("ref", ref)}
    <p>{
        t(
            "Use equal output and one period. Count each cost once.",
            "استخدم نفس كمية المخرجات وفترة واحدة. احسب كل تكلفة مرة واحدة.",
        )
    }</p>
    <label>{t("Decision", "القرار")} <select name="disposition">{choices}</select></label>
    <div class="grid">{fields}</div>
    <label><input style="width:auto" type="checkbox" name="share_with_reviewer"
      value="synthetic-summary" required>
    {
        t(
            "Share these figures and reference with the designated reviewer.",
            "مشاركة الأرقام والمرجع مع المراجع المحدد.",
        )
    }</label>
    <button name="action" value="record">{t("Submit once for review", "إرسال مرة واحدة للمراجعة")}
    </button></form></section>"""


@router.get(ROOT)
def home(request: Request, db: api.DB, ar: bool = False, ref: str = ""):
    p, redirect = _require(request, db)
    if redirect:
        return redirect
    from crr.network_workspace import language

    ar = language(request, ar)
    t = arabic if ar else english
    ledger = pilot.ledger(request, db, p)
    html = f"""<h2>{t("Synthetic pilot records", "سجل التجارب الافتراضية")}</h2>
    <p>{
        t(
            "Internal reviews only. No customer savings or payments.",
            "مراجعات داخلية فقط. لا توجد وفورات أو مدفوعات فعلية.",
        )
    }</p>"""
    from crr import invited

    if invited.enabled(request):
        html = ""
    if ref:
        service.access(request, p, True, True)
        watch = service.get_watch(request, db, p, ref)
        forecast = watch.payload["baseline"]["downside_sar"]
        html += f'<section class="flow"><a href="/workspace/network?ar={int(ar)}&amp;ref={e(ref)}">{
            t("Watched plan", "الخطة المتابعة")
        }</a><h2>{t("Original downside estimate", "التقدير المتحفظ الأصلي")} · <bdi>{
            e(forecast)
        } SAR</bdi></h2></section>'
        if not any(x["ref"] == ref for x in ledger["items"]):
            html += editor(t, ref)
    if invited.enabled(request):
        from crr.trial_review import records

        return shell(ar, html + records(t, request, p, ledger, ref), ref=ref)
    if ledger["truncated"]:
        html += t("Latest 100 records only", "آخر ١٠٠ سجل فقط")
    html += f"""<section class="hero">{t("Accepted", "مقبولة")} {ledger["accepted"]} ·
    {t("Losses", "خسائر")} {ledger["losses"]} ·
    {t("Net SAR", "الصافي بالريال")} {e(ledger["accepted_net_sar"] or "—")}</section>"""
    for x in ledger["items"]:
        v = x["summary"]
        inputs = x["inputs"]
        html += f"""<section><h3>{e(inputs["evidence"])} · {t(*CHOICES[inputs["disposition"]])}</h3>
        <p>{t("Forecast", "التوقع")} {e(v["forecast_sar"])} ·
        {t("Gross", "الإجمالي")} {e(v["gross_sar"])} ·
        {t("Net", "الصافي")} {e(v["net_sar"])} ·
        {t("Break-even fee", "رسوم التعادل")} {e(v["break_even_fee_sar"])}</p>"""
        html += f"""<div class="grid"><p>{
            t("Change vs forecast before fees and review", "الفرق عن التوقع قبل الرسوم والمراجعة")
        }<br><bdi>{e(v["variance_before_program_sar"])} SAR</bdi></p>
        <p>{t("Supplier change", "تغير المورد")}<br><bdi>{e(v["supplier_sar"])} SAR</bdi></p>
        <p>{t("Buyer change", "تغير المشتري")}<br><bdi>{e(v["buyer_sar"])} SAR</bdi></p></div>"""
        if v["either_party_loses"]:
            html += t("A participant loses value.", "يتكبد أحد الأطراف خسارة.")
        for k, label in FIELDS.items():
            html += f"<p>{t(*label)} · {e(inputs[k])}</p>"
        decision = x["review"]
        if decision:
            state = (
                t("Accepted", "مقبول")
                if decision["decision"] == "accept"
                else t("Rejected", "مرفوض")
            )
            html += f"<p>{state} · {e(decision['reason'])}</p>"
        elif pilot.reviewer(request, p) and not x["own"]:
            html += f"""<form method="post">{hidden("ref", x["ref"])}
            <label>{t("Reason", "السبب")}<input required maxlength="80" name="reason"></label>
            <button name="action" value="accept">{t("Accept record", "قبول السجل")}</button>
            <button name="action" value="reject">{t("Reject", "رفض")}</button></form>"""
        else:
            html += t("Awaiting review", "بانتظار المراجعة")
        html += "</section>"
    return shell(ar, html, ref=ref)


@router.post(ROOT)
async def submit(request: Request, db: api.DB, ar: bool = False):
    p, redirect = _require(request, db)
    if redirect:
        return redirect
    from crr.network_workspace import language

    ar = language(request, ar)
    t = arabic if ar else english
    if request.headers.get("origin") != str(request.base_url).rstrip("/"):
        return shell(ar, t("Use the original form.", "استخدم النموذج الأصلي."), 403)
    if not request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
        return shell(ar, "Unsupported form", 415)
    action = ""
    try:
        form = await _form(request)
        ref = form.pop("ref")
        action = form.pop("action")
        if action == "record":
            pilot.submit(request, db, p, ref, pilot.Observation.model_validate(form))
        else:
            pilot.decide(
                request, db, p, ref, pilot.Decision(decision=action, reason=form["reason"])
            )
        return RedirectResponse(f"{ROOT}?ar={int(ar)}", 303)
    except (KeyError, ValueError):
        if action == "record":
            service.access(request, p, True, True)
            service.get_watch(request, db, p, ref)
            return shell(
                ar,
                f'<p role="alert">{
                    t("Check amounts and evidence.", "تحقق من المبالغ والأدلة.")
                }</p>'
                + editor(t, ref, form),
                422,
            )
        from crr import invited

        if invited.enabled(request) and action in ("accept", "reject"):
            from crr.trial_review import records

            ledger = pilot.ledger(request, db, p)
            warning = t("Check the review reason.", "تحقق من سبب المراجعة.")
            return shell(
                ar,
                f'<p role="alert">{warning}</p>'
                + records(t, request, p, ledger, ref, form.get("reason", "")),
                422,
            )
        return shell(ar, t("Check amounts and evidence.", "تحقق من المبالغ والدليل."), 422)
