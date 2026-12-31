"""Reconcile only the facts explicitly shared in the existing two-role ledger."""

from decimal import Decimal

from crr import pilot_outcomes as pilot
from crr.recipient_workspace import hidden
from crr.review_ui import cash, metric, pair
from crr.workspace_api import _esc as e


def records(t, request, p, ledger, ref="", reason="", *, invalid=False):
    from crr.pilot_workspace import CHOICES

    html = f"""<div class="review"><h2>{t("Trial reconciliation", "مطابقة نتائج التجارب")}</h2>
    <p>{
        t(
            "Only accepted trials count. No payments or verified customer savings.",
            "يشمل الإجمالي السجلات التجريبية المقبولة فقط. لا مدفوعات أو وفورات فعلية مثبتة.",
        )
    }</p>"""
    if ledger["truncated"]:
        html += t("Latest 100 records only", "آخر ١٠٠ سجل فقط")
    total = cash(ledger["accepted_net_sar"]) if ledger["accepted_net_sar"] is not None else "—"
    html += f"""<p>{t("Accepted", "مقبولة")} · {ledger["accepted"]} · {t("Losses", "خسائر")} · {
        ledger["losses"]
    }
    · {t("Accepted net", "صافي المقبول")} · {total}</p>"""
    if not ledger["items"] and not ref:
        html += f'<p><a href="/workspace/network">{
            t("Review a network plan", "راجع خطة الشبكة")
        }</a></p>'
    pending = sum(item["review"] is None for item in ledger["items"])
    if pending:
        html += f'<p role="status">{t("Waiting for review", "بانتظار المراجعة")} · {pending} — {
            t("Excluded from accepted net.", "غير مشمولة في صافي المقبول.")
        }</p>'
    for x in sorted(ledger["items"], key=lambda item: (item["ref"] != ref, bool(item["review"]))):
        v = x["summary"]
        inputs = x["inputs"]
        decision = x["review"]
        difference = Decimal(v["net_sar"]) - Decimal(v["forecast_sar"])
        follow_up = (
            t(
                "Check the participant split before repeating this trial.",
                "راجع توزيع القيمة بين الأطراف قبل تكرار التجربة.",
            )
            if v["either_party_loses"]
            else t(
                "Check output, fees and review costs against the forecast.",
                "قارن الناتج والرسوم وتكاليف المراجعة بالتوقع.",
            )
            if difference < 0
            else t("Confirm the evidence and recorded costs.", "تحقق من الأدلة والتكاليف المسجلة.")
        )
        state = t("Awaiting independent review", "بانتظار مراجعة مستقلة")
        if decision:
            state = (
                t("Accepted", "مقبول")
                if decision["decision"] == "accept"
                else t("Rejected", "مرفوض")
            )
        html += f"""<section><h3><bdi>{e(inputs["evidence"])}</bdi> · {
            t(*CHOICES[inputs["disposition"]])
        }</h3>
        <p>{t("Net vs forecast after costs", "صافي الفرق عن التوقع بعد التكاليف")} · {
            cash(difference, True)
        }</p>
        <p>{follow_up}</p>
        <div class="verdict"><h2>{state}</h2>
        <div class="twins">{
            metric(
                t("Forecast", "التوقع"),
                cash(v["forecast_sar"]),
                t("Saved downside", "التقدير المتحفظ المحفوظ"),
            )
        }
        {
            metric(
                t("Reported gross", "الإجمالي المبلغ عنه"),
                cash(v["gross_sar"]),
                t("Before review and fees", "قبل المراجعة والرسوم"),
            )
        }</div>
        <p>{t("Variance before costs", "الفرق قبل التكاليف")} · {
            cash(v["variance_before_program_sar"], True)
        }</p></div>"""
        html += pair(
            t("Before", "قبل"),
            t("After", "بعد"),
            [
                (
                    t("Supplier net", "صافي المورد"),
                    cash(inputs["supplier_before"]),
                    cash(inputs["supplier_after"]),
                ),
                (
                    t("Buyer cost", "تكلفة المشتري"),
                    cash(inputs["buyer_before"]),
                    cash(inputs["buyer_after"]),
                ),
            ],
        )
        for label, number in [
            (t("Supplier change", "تغير المورد"), v["supplier_sar"]),
            (t("Buyer change", "تغير المشتري"), v["buyer_sar"]),
            (t("Review cost", "تكلفة المراجعة"), inputs["review_cost"]),
            (t("Simulated fee", "الرسوم الافتراضية"), inputs["fee"]),
            (t("Reported net", "الصافي المبلغ عنه"), v["net_sar"]),
        ]:
            html += f'<div class="amount"><span>{label}</span>{cash(number)}</div>'
        if v["either_party_loses"]:
            html += f'<p class="infeasible">{
                t("A participant loses value.", "يتكبد أحد الأطراف خسارة.")
            }</p>'
        html += f"""<details><summary>{t("Trace the variance", "تتبع الفرق")}</summary>
        <p>{
            t(
                "Supplier change plus buyer change, less forecast",
                "تغير المورد وتغير المشتري ناقص التوقع",
            )
        }</p>
        <bdi dir="ltr">{v["supplier_sar"]} + ({v["buyer_sar"]}) − ({v["forecast_sar"]}) = {
            v["variance_before_program_sar"]
        } SAR</bdi>
        <p>{t("Gross less review and fee", "الإجمالي ناقص تكلفة المراجعة والرسوم")}</p>
        <bdi dir="ltr">{v["gross_sar"]} − {inputs["review_cost"]} − {inputs["fee"]} = {
            v["net_sar"]
        } SAR</bdi>
        <p>{t("Break-even fee", "رسوم التعادل")} · {cash(v["break_even_fee_sar"])}</p>
        </details>"""
        if decision:
            html += (
                f"<p>{t('Review reason', 'سبب القرار')} · <bdi>{e(decision['reason'])}</bdi></p>"
            )
        elif pilot.reviewer(request, p) and not x["own"]:
            flags = (
                'aria-invalid="true" aria-describedby="form-error" autofocus'
                if invalid and ref == x["ref"]
                else ""
            )
            html += f"""<form method="post">{hidden("ref", x["ref"])}
            <label>{t("Reason", "السبب")}<input required name="reason" {
                flags
            } maxlength="80" value="{e(reason if ref == x["ref"] else "")}"></label>
            <div class="buttons"><button name="action" value="accept">{
                t("Accept record", "قبول السجل")
            }</button>
            <button name="action" value="reject">{t("Reject", "رفض")}</button></div></form>"""
        else:
            html += f"<p>{
                t(
                    'Saved. The designated reviewer decides next.',
                    'تم الحفظ. القرار التالي للمراجع المحدد.',
                )
            }</p>"
        html += "</section>"
    return html + "</div>"
