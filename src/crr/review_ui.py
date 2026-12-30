"""Bilingual comparisons shared by network, case and trial views."""

from decimal import Decimal as D

from crr.journey import BLOCK, DECISION, amount
from crr.workspace_api import _esc as e

FIELDS = {
    "capacity_t": ("Intake limit (t)", "حد الاستقبال (طن)"),
    "extra_t": ("Test extra tonnes", "اختبار زيادة بالطن"),
    "demand_t": ("Usable demand (t)", "الطلب القابل للاستخدام (طن)"),
    "price_sar_input_t": ("Price per input tonne", "سعر طن المدخلات"),
    "dispatch_sar": ("Dispatch per trip", "الإرسال لكل رحلة"),
    "quote_through": ("Valid through", "صالح حتى"),
    "observed": ("Issued", "تاريخ الإصدار"),
    "quote_reference": ("Quote", "العرض"),
    "max_input_t": ("Quote intake (t)", "استقبال العرض (طن)"),
    "max_output_t": ("Quote output (t)", "مخرجات العرض (طن)"),
}
REASONS = (
    BLOCK
    | DECISION
    | {
        "TAKEN": ("A selected route already uses this batch.", "يستخدم مسار مختار هذه الدفعة."),
        "PLANT_FULL": (
            "Insufficient remaining intake at the plant.",
            "الطاقة المتبقية في المصنع لا تكفي.",
        ),
        "PLANT_SMALL": (
            "Increase plant capacity to fit the whole load.",
            "ارفع طاقة المصنع لاستيعاب الحمولة كاملة.",
        ),
        "DEMAND_FULL": (
            "Remaining demand cannot take this output.",
            "الطلب المتبقي لا يستوعب هذه الكمية.",
        ),
        "DEMAND_SMALL": (
            "Confirm enough demand for the usable output.",
            "تأكد من وجود طلب كاف على الناتج.",
        ),
        "ALTERNATIVE": ("Outside the selected combination.", "خارج المجموعة المختارة."),
    }
)


def cash(value, signed=False):
    return f'<bdi dir="ltr">{amount(value, signed)} SAR</bdi>'


def pair(left, right, rows):
    cells = "".join(
        f'<tr><th scope="row">{label}</th><td>{a}</td><td>{b}</td></tr>' for label, a, b in rows
    )
    return f"""<table class="paired"><thead><tr><td></td><th scope="col">{left}</th>
    <th scope="col">{right}</th></tr></thead><tbody>{cells}</tbody></table>"""


def economics(t, source, delta, cost=None, saving=None):
    rows = [(t("Supplier net", "صافي المورد"), cash(source), cash(D(source) + D(delta)))]
    if cost is not None:
        rows.append((t("Buyer cost", "تكلفة المشتري"), cash(cost), cash(D(cost) - D(saving))))
    return pair(t("Current", "الحالي"), t("Proposed", "المقترح"), rows)


def metric(label, value, caption):
    return f"<div><span>{label}</span><strong>{value}</strong><small>{caption}</small></div>"


def path(best, t):
    return e(" + ".join(best["selected"])) or t("Keep current", "إبقاء الوضع الحالي")


def batch_names(t, view):
    names = view.material_names()
    if view.plan.demo:
        from crr.resource_workspace import library

        for row, profile in library(None, None, True)[0]:
            if row.kind == "MATERIAL":
                arabic = next(
                    (v for v in profile.aliases if any("ء" <= char <= "ي" for char in v)), row.title
                )
                names[row.record_id] = t(row.title, arabic)
    return {lot.material_id: names.get(lot.material_id, lot.supplier) for lot in view.plan.lots}


def change_note(t, view, baseline):
    labels = batch_names(t, view)
    lost = set(baseline["selected"] if baseline else []) - set(view.best["selected"])
    for row in view.report["options"]:
        if row["id"] not in lost:
            continue
        reasons = view.exclusions(row)
        name = e(" + ".join(labels[k] for k in row["lots"]))
        if "PLANT_SMALL" in reasons:
            plant = e(row["processor"])
            limit = next(p.capacity_t for p in view.plan.plants if p.processor == row["processor"])
            required = row["base"]["input_t"]
            return t(
                f"{name} needs {required} t of capacity. {plant} can take {limit} t. "
                "Check another plant or restore capacity.",
                f"تحتاج دفعة {name} إلى سعة {required} طن. يستوعب {plant} الآن {limit} طن. "
                "تحقق من مصنع آخر أو استعد السعة.",
            )
        return f"<bdi>{name}</bdi> · {t(*REASONS[reasons[0]])}"
    if not view.selected:
        return t(*REASONS[view.exclusions(view.report["options"][0])[0]])
    if view.report["retained"]:
        kept = e(" + ".join(labels[k] for k in view.report["retained"]))
        return t(
            f"Still unassigned · {kept}. Check the limits below.",
            f"لم يخصص بعد · {kept}. راجع الحدود أدناه.",
        )
    return t(
        "Confirm capacity and evidence with both parties.", "تحقق من الطاقة والأدلة مع الطرفين."
    )


def headline(t, view, baseline=None):
    selected = view.selected
    best = view.best
    if selected:
        heading = t("Review the proposed routes", "راجع المسارات المقترحة")
        if baseline and set(baseline["selected"]) != set(best["selected"]):
            heading = t("The allocation changed", "تغير تخصيص الدفعات")
    else:
        heading = t("Keep the current arrangement", "احتفظ بالترتيب الحالي")
    note = change_note(t, view, baseline)
    if baseline:
        label = t("Original forecast", "التوقع الأصلي")
        left = baseline["downside_sar"]
        detail = path(baseline, t)
    else:
        label = t("Current arrangement", "الترتيب الحالي")
        left = "0"
        detail = t("No change", "دون تغيير")
    right = best["downside_sar"]
    # An input tonne occupies a plant; the buyer receives only usable output.
    flow = ""
    if selected:
        intake = sum(D(x["base"]["input_t"]) for x in selected)
        usable = sum(D(x["adverse"]["output_t"]) for x in selected)
        flow = f"""<div class="process" aria-label="{t("Proposed allocation", "التخصيص المقترح")}">
        <span>{t("Proposed intake", "المدخلات المقترحة")} <bdi>{intake} t</bdi></span><i></i>
        <span>{t("Downside output", "الناتج المتحفظ")} <bdi>{usable} t</bdi></span></div>"""
    return f"""<div class="verdict" role="status">{flow}<h2>{heading}</h2><p>{note}</p>
    <div class="twins">{metric(label, cash(left), detail)}
    {metric(t("Proposed forecast", "التوقع المقترح"), cash(right), path(best, t))}</div>
    <p>{t("Change in downside gain", "التغير في المكسب المتحفظ")} · {
        cash(D(right) - D(left), True)
    }</p></div>"""


def allocation(t, view):
    labels = batch_names(t, view)
    html = f"<h2>{t('Where the material goes', 'وجهة المواد')}</h2>"
    suppliers = {lot.material_id: lot.supplier for lot in view.plan.lots}
    for row in view.selected:
        data = row["base"]
        source = e(" + ".join(f"{suppliers[k]} · {labels[k]}" for k in row["lots"]))
        html += f"""<div class="route-line"><strong><bdi>{e(row["id"])}</bdi></strong>
        <div><bdi>{source}</bdi> · <bdi>{e(row["processor"])}</bdi>
        <small>{t("Input", "المدخلات")} · {e(data["input_t"])} t</small></div>
        <span aria-hidden="true">→</span><div><bdi>{e(row["buyer"])}</bdi>
        <small>{t("Base output", "الناتج الأساسي")} · {e(data["output_t"])} t</small></div></div>"""
    if view.report["retained"]:
        html += f"<p>{t('Unassigned', 'غير مخصص')} · <bdi>{
            e(', '.join(labels[k] for k in view.report['retained']))
        }</bdi></p>"
    plants, needs = view.usage()
    rows = []
    for label, used, limit in [
        *((p.processor, plants[p.processor], p.capacity_t) for p in view.plan.plants),
        *((n.buyer, needs[n.application_id], n.demand_t) for n in view.plan.needs),
    ]:
        meter = (
            f'<meter aria-hidden="true" min="0" max="{limit}" value="{used}"></meter>'
            if D(limit) > 0
            else ""
        )
        rows.append(
            (e(label), f"<bdi>{used} / {limit}</bdi>{meter}", f"<bdi>{D(limit) - used}</bdi>")
        )
    html += pair(t("Used / limit (t)", "المستخدم / الحد (طن)"), t("Free (t)", "المتبقي (طن)"), rows)
    html += f'<p class="muted">{
        t(
            "Plants count intake. Buyers count usable base output. Batches stay whole.",
            "تعتمد الطاقة على وزن المدخلات بالمصنع والناتج الأساسي عند المشتري. الدفعات لا تتجزأ.",
        )
    }</p>'
    return html


def option_list(t, view):
    html = f"<h2>{t('Alternatives and evidence', 'البدائل والأدلة')}</h2>"
    for row in sorted(view.report["options"], key=lambda r: r["id"] not in view.best["selected"]):
        reasons = view.exclusions(row)
        state = t("Not selected", "غير مختار") if reasons else t("Selected", "مختار")
        why = " ".join(t(*REASONS[k]) for k in reasons)
        html += f"""<details><summary><bdi>{e(row["id"])} · {e(row["processor"])} → {
            e(row["buyer"])
        }</bdi>
        · {state}<small>{why}</small></summary>
        <p>{t("Quote", "العرض")} <bdi>{e(row["quote"])}</bdi> · {t("Valid through", "صالح حتى")} {
            e(row["through"])
        }</p>"""
        if "adverse" in row:
            labels = [
                ("input_t", t("Input (t)", "المدخلات (طن)")),
                ("output_t", t("Usable (t)", "الناتج (طن)")),
                ("residual_t", t("Residual (t)", "المتبقي (طن)")),
                ("transfer_sar", t("Transfer", "التحويل")),
                ("avoided_purchase_sar", t("Avoided purchase", "تكلفة الشراء المتجنبة")),
                ("processing_sar", t("Processing", "المعالجة")),
                ("haul_sar", t("Haul", "النقل")),
                ("fixed_sar", t("Fixed costs", "التكاليف الثابتة")),
                ("residual_cost_sar", t("Residual cost", "تكلفة المتبقي")),
                ("buyer_delta_sar", t("Buyer gain", "مكسب المشتري")),
                ("joint_delta_sar", t("Combined gain", "المكسب المشترك")),
            ]
            html += pair(
                t("Base", "الأساسي"),
                t("Downside", "المتحفظ"),
                [(label, e(row["base"][k]), e(row["adverse"][k])) for k, label in labels],
            )
        for review in row["reviews"]:
            material = review["material"]
            app = review["application"]
            html += f"""<p><bdi>{e(material["title"])}</bdi> · <bdi>{e(app["title"])}</bdi></p>"""
            for check in review["checks"]:
                req = check["required"]
                reading = check["reading"]
                observed = t("Missing reading", "قراءة مفقودة")
                if reading:
                    observed = e(
                        f"{reading['value']} ± {reading['uncertainty']} {reading['unit']} · "
                        f"{reading['method']} · {reading['issuer']} · {reading['reference']} · "
                        f"{reading['observed']} — {reading['valid_through']}"
                    )
                html += f"""<p>{t("Required", "المطلوب")} · <bdi>{e(req["property_code"])} {
                    "≤" if req["bound"] == "max" else "≥"
                } {e(req["value"])} {e(req["unit"])} · {e(req["method"])}</bdi>
                <br>{t("Reported", "المبلغ عنه")} · <bdi>{observed}</bdi></p>"""
            for item in [material, app]:
                html += f"<small><bdi>{e(item['source'])} · {e(item['source_revision'])} · {
                    e(item['evidence'])
                } · {e(item['valid_through'])}</bdi></small>"
            html += f"<p>{t('Confirm', 'تحقق من')} · <bdi>{
                e(' · '.join(review['required'] + review['regulatory']))
            }</bdi></p>"
        html += "</details>"
    return html


def compare(t, view, baseline=None, original=None, previous=None):
    html = ""
    if original:
        changes = list(view.changes(original))
        if changes:
            html += f"<h2>{t('What changed', 'ما الذي تغير')}</h2>"
            html += pair(
                t("Before", "قبل"),
                t("Now", "الآن"),
                [(f"{e(who)} · {t(*FIELDS[key])}", e(a), e(b)) for who, key, a, b in changes],
            )
    parties = []
    for group, label in [
        ("supplier_sar", t("Supplier", "المورد")),
        ("buyer_sar", t("Buyer", "المشتري")),
    ]:
        old = previous.get(group, {}) if previous else {}
        values = view.report[group]
        for name in sorted(values.keys() | old.keys()):
            a = cash(old.get(name, "0")) if previous or not baseline else "—"
            parties.append((f"{label} · {e(name)}", a, cash(values.get(name, "0"))))
    if parties:
        html += f"<h2>{t('Downside gain by party', 'المكسب المتحفظ لكل طرف')}</h2>"
        html += pair(t("Before", "قبل"), t("Proposed", "المقترح"), parties)
    html += allocation(t, view)
    for trial in view.report["capacity_trials"]:
        html += f"""<p>{t("Capacity test", "اختبار الطاقة")} · {e(trial["processor"])} +{
            e(trial["extra_t"])
        } t
        · {t("Maximum gain before expansion cost", "أقصى مكسب قبل تكلفة التوسع")} {
            cash(trial["ceiling_sar"])
        }
        · {e(" + ".join(trial["selected"]) or "—")}</p>"""
    html += option_list(t, view)
    html += f"""<p class="muted">{t("Equal solutions", "حلول متساوية")} · {
        view.best["equal_optima"]
    }
    · {t("Gain over largest first", "الفرق عن اختيار الأكبر أولًا")} {
        cash(view.report["improvement_sar"])
    }
    · {e(view.report["as_of"])}</p>"""
    return html
