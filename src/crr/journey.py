"""Guided, read-only journeys over existing discovery, planner and network contracts."""

import json
from decimal import Decimal
from html import escape as e
from urllib.parse import quote_plus, urlencode

from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import ValidationError

from crr import opportunity_planner, resource_paths
from crr.decision_case import CONCRETE, ROAD, DecisionCase, percentage, road_case
from crr.decision_case import label as case_label
from crr.domain.errors import DomainError
from crr.intake import DIGITS
from crr.recipient_workspace import hidden
from crr.workspace_ui import current, frame, guarded_forms, mark_invalid


def t(en, ar):
    return ar if current.get().arabic else en


def screen(title, body, status=200, *, case=False):
    headers = {
        "Cache-Control": "no-store",
        "Referrer-Policy": "same-origin",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    }
    return HTMLResponse(
        frame(title, guarded_forms(body, headers), ar=current.get().arabic, custom_heading=case),
        status_code=status,
        headers=headers,
    )


def url(page="paths", **fields):
    return "/workspace/" + page + "?" + e(urlencode(dict(guided=1, **fields)))


# Translate the bundled examples only. Organization text stays verbatim.
EXAMPLES = {
    "Carbon media trial": "تجربة وسائط الكربون",
    "Carbon feedstock study": "دراسة مواد إنتاج الكربون",
    "Containerboard furnish": "ألياف ورق التغليف",
    "Pellet trial": "تجربة التحبيب",
    "Billet intake": "مدخلات الكتل المعدنية",
    "Remelt intake": "مواد لإعادة الصهر",
    "Glass furnace trial": "تجربة فرن الزجاج",
    "Nonwoven felt": "لباد غير منسوج",
    "Mat compound": "خلطة الحصائر",
    "Road base trial": "تجربة أساس الطريق",
    "Aggregate trial": "تجربة الركام",
    "Mineral filler": "حشوة معدنية",
    "Copper rod intake": "مدخلات قضبان النحاس",
    "Cooling loop study": "دراسة دورة التبريد",
    "Composting trial": "تجربة التسميد",
    "Binder trial": "تجربة مادة رابطة",
    "Pilot trial": "تجربة أولية",
    "Prepare aggregate": "تجهيز الركام",
    "Prepare carbon feed": "تجهيز مواد الكربون",
    "Prepare ceramic fill": "تجهيز حشوة السيراميك",
    "Prepare cooling feed": "تجهيز مياه التبريد",
    "Prepare copper feed": "تجهيز النحاس",
    "Prepare elastic fill": "تجهيز الحشوة المطاطية",
    "Prepare fibre feed": "تجهيز الألياف",
    "Prepare glass feed": "تجهيز الزجاج",
    "Prepare gypsum feed": "تجهيز الجبس",
    "Prepare light metal": "تجهيز المعدن الخفيف",
    "Prepare organic feed": "تجهيز المواد العضوية",
    "Prepare polymer feed": "تجهيز البوليمر",
    "Prepare pulp feed": "تجهيز اللب",
    "Prepare steel charge": "تجهيز شحنة الفولاذ",
    "Confirm permitted use and handling": "تأكيد السماح بالاستخدام والمناولة",
    "Confirm source and batch": "التحقق من المصدر والدفعة",
    "Independent acceptance review": "مراجعة مستقلة للقبول",
}


def example_text(value, demo):
    return t(value, EXAMPLES.get(value, value)) if demo else value


def title(pair, demo):
    row, profile = pair
    names = profile.aliases if current.get().arabic else []
    name = next((v for v in names if any("ء" <= c <= "ي" for c in v)), row.title)
    volume = getattr(profile, "available_t", None)
    return e(example_text(name, demo)) + (
        f" · {e(str(volume))} " + t("t", "طن") if volume is not None else ""
    )


def start(records, demo, need, info):
    kind = "APPLICATION" if need else "MATERIAL"
    choices = [pair for pair in records if pair[0].kind == kind]
    heading = (
        t("What do you need?", "ما الاستخدام المطلوب؟")
        if need
        else t("What material do you have?", "ما المادة المتوفرة لديك؟")
    )
    label = (
        t(
            "Choose a use to see which materials could work.",
            "اختر استخداماً لمعرفة المواد المناسبة.",
        )
        if need
        else t(
            "Choose a batch to see where it could be used.", "اختر دفعة لمعرفة أين يمكن استخدامها."
        )
    )
    body = f"<p>{label}</p>"
    if choices:
        options = "".join(
            f'<option value="{e(pair[0].record_id)}" dir="auto">{title(pair, demo)}</option>'
            for pair in choices
        )
        body += f"""<form class="card" action="/workspace/paths">
        {hidden("guided", 1)}{hidden("demo", int(demo))}
        <label>{
            t("Fictional examples · 26 Dec 2026", "أمثلة افتراضية · ٢٦ ديسمبر ٢٠٢٦")
            if demo
            else t("Saved profiles", "الملفات المحفوظة")
        }
        <select name="ref">{options}</select></label>
        <button>{
            t("Find materials", "ابحث عن مواد")
            if need
            else t("Find possible uses", "ابحث عن استخدامات")
        }</button></form>"""
    elif not demo:
        body += f"<p>{
            t(
                'No active profiles here yet. Explore a separate example.',
                'لا توجد ملفات نشطة هنا بعد. استكشف مثالاً منفصلاً.',
            )
        }</p>"
    if not demo:
        ref = ROAD if need else CONCRETE
        example = (
            t("Find materials for a road base", "ابحث عن مواد لطبقة أساس الطريق")
            if need
            else t("Explore 12 t of crushed concrete", "استكشف ١٢ طناً من الخرسانة المكسرة")
        )
        body += f"""<section class="flow"><small>{
            t("Example · fictional data", "مثال · بيانات افتراضية")
        }</small>
        <h2><a href="{url(demo=1, ref=ref)}">{example}</a></h2>
        <a href="{url(demo=1, need=int(need))}">{
            t("Browse all examples", "تصفح جميع الأمثلة")
        }</a></section>"""
    else:
        body += f'<p><a href="/workspace/{"market" if need else "paths"}">{
            t("Return to saved profiles", "العودة إلى الملفات المحفوظة")
        }</a></p>'
    body += f"""<details><summary>{t("More tools", "أدوات إضافية")}</summary><p dir="auto">{
        e(info)
    }</p>
    <p><a href="/workspace/paths?advanced=1&amp;demo={int(demo)}">{
        t("Search or inspect a specification", "ابحث أو راجع مواصفة")
    }</a></p>
    <a href="/workspace/market?offset=0">{
        t("Saudi market research", "أبحاث السوق السعودية")
    }</a></details>"""
    return screen(heading, body)


def matches(selected, records, demo, now, *, intent=""):
    row = selected[0]
    need = row.kind == "APPLICATION"
    candidates = [r for r in records if r[0].kind != row.kind]
    results = resource_paths.screen(selected, candidates, {}, now)["results"]
    index = {r[0].record_id: r for r in candidates}
    body = f"""<a href="{url(demo=int(demo), need=int(need))}">{
        t("Change selection", "تغيير الاختيار")
    }</a>
    <section class="flow"><h2 dir="auto">{title(selected, demo)}</h2>
    {
        t(
            "Preliminary match. Confirm quality, permissions and demand.",
            "فحص مبدئي فقط. تحقق من الجودة والتصاريح والطلب قبل الاعتماد على النتيجة.",
        )
    }</section>"""
    if intent:
        directions = {
            "source": t(
                "Choose a use to compare other materials against the same requirements.",
                "اختر استخدامًا لمقارنة المواد الأخرى بالمتطلبات نفسها.",
            ),
            "cost": t(
                "Check fit first. Then compare delivery and processing costs for a viable use.",
                "تحقق من الملاءمة ثم قارن تكاليف النقل والمعالجة للاستخدام المناسب.",
            ),
            "supply": t(
                "Find a possible use and check what a buyer would need from you.",
                "ابحث عن استخدام محتمل وراجع ما يحتاجه المشتري منك.",
            ),
            "quality": t(
                "Review missing tests and conflicts before requesting a quote.",
                "راجع الفحوصات الناقصة والتعارضات قبل طلب عرض سعر.",
            ),
        }
        slug = row.record_id.removeprefix("demo-material-")
        language = t("العربية", "English")
        switch = urlencode(dict(destination=f"{intent}-{slug}", ar=int(not current.get().arabic)))
        body += f"""<div class="flow"><p>{directions[intent]}</p>
        <a href="/login?{e(switch)}" lang="{t("ar", "en")}">{language}</a></div>"""
    if not results:
        body += f"<p>{
            t(
                'No matching function found. Check the specification or try another profile.',
                'لم نجد وظيفة مطابقة. راجع المواصفات أو اختر ملفاً آخر.',
            )
        }</p>"

    def rank(item):
        pair = item["material"]["record_id"], item["application"]["record_id"]
        return item["status"] != "INVESTIGATE", demo and pair != (CONCRETE, ROAD)

    for item in sorted(results, key=rank):
        ready = item["status"] == "INVESTIGATE"
        label = (
            t("Worth investigating", "يستحق الدراسة")
            if ready
            else (
                t("Requirement conflict", "تعارض مع المتطلبات")
                if item["status"] == "CONFLICT"
                else t("Missing evidence", "الأدلة ناقصة")
            )
        )
        other = index[item["material" if need else "application"]["record_id"]]
        body += f'<article class="card"><strong>{label}</strong><h2 dir="auto">{
            title(other, demo)
        }</h2>'
        if demo and (item["material"]["record_id"], item["application"]["record_id"]) == (
            CONCRETE,
            ROAD,
        ):
            limit = e(str(item["checks"][0]["required"]["value"]))
            caption = t("Story example · fine particle limit", "مثال القصة · حد الحبيبات الدقيقة")
            body += f"<p>{caption} <bdi>{limit}%</bdi></p>"
        for key, name in [
            ("conflicts", t("Does not meet", "غير مطابق")),
            ("missing", t("Check first", "تحقق أولاً")),
            ("process", t("Processing", "المعالجة")),
            ("evidence_needed", t("Evidence", "الأدلة")),
            ("regulatory_checks", t("Permissions", "التصاريح")),
        ]:
            if item[key]:
                body += f"<p>{name} · <bdi>{
                    e(', '.join(example_text(v, demo) for v in item[key]))
                }</bdi></p>"
        if intent == "source":
            reverse = url(demo=1, ref=other[0].record_id)
            compare = t("Compare inputs for this use", "قارن المواد لهذا الاستخدام")
            body += f'<p><a href="{reverse}">{compare}</a></p>'
        if ready and current.get().compare:
            target = url(
                "planner",
                demo=int(demo),
                material=item["material"]["record_id"],
                application=item["application"]["record_id"],
            )
            body += f'<a class="proceed" href="{target}">{
                t("Check route value", "احسب قيمة المسار")
            }</a>'
        body += "</article>"
    body += f'<p><a href="/workspace/paths?demo={int(demo)}&amp;ref={
        e(quote_plus(row.record_id))
    }">{t("Review measurements and sources", "راجع القياسات والمصادر")}</a></p>'
    return screen(
        t("Possible materials", "المواد المحتملة")
        if need
        else t("Possible uses", "الاستخدامات المحتملة"),
        body,
    )


AR = {
    "current_net_sar_t": "صافي القيمة الحالية لكل طن وارد",
    "handling_sar_t": "المناولة الجديدة لكل طن وارد",
    "name": "اسم المسار",
    "quote_reference": "مرجع العرض",
    "observed": "تاريخ الإصدار",
    "quote_through": "صالح حتى",
    "price_sar_input_t": "سعر المورد لكل طن وارد",
    "avoided_sar_output_t": "تكلفة الشراء المتجنبة لكل طن منتج",
    "yield_rate": "نسبة الإنتاج (٠ إلى ١)",
    "adverse_yield": "النسبة في السيناريو المتحفظ (٠ إلى ١)",
    "adverse_avoided_sar_output_t": "الشراء المتجنب لكل طن منتج في السيناريو المتحفظ",
    "processing_sar_input_t": "المعالجة لكل طن وارد",
    "residual_sar_t": "التخلص لكل طن متبقٍ",
    "distance_km": "المسافة (كم)",
    "haul_sar_t_km": "النقل لكل طن وارد لكل كم",
    "dispatch_sar": "تكلفة الرحلة",
    "mandatory_qa_sar": "فحص الجودة للدفعة",
    "investment_sar": "الاستثمار المحمل على الدفعة",
    "min_input_t": "الحد الأدنى للمدخلات (طن)",
    "max_input_t": "طاقة الاستقبال (طن)",
    "max_output_t": "سقف الطلب (طن)",
}


def route_form(values, demo, error):
    from crr.planner_workspace import ROUTE, SUPPLY

    main = {"price_sar_input_t", "distance_km", "current_net_sar_t", "avoided_sar_output_t"}
    swap = ""
    if demo and (values["s0_material_id"], values["r0_application_id"]) == (CONCRETE, ROAD):
        main.add("dispatch_sar")
        fee = road_case(extra_fee=True).route.dispatch_sar
        if values.get("r0_dispatch_sar") == "0":
            caption = t("Try dispatch fee of", "جرّب رسم إرسال")
            swap = (
                f'<button name="compare_fee" value="extra">{caption} <bdi>{fee} SAR</bdi></button>'
            )
        else:
            caption = t("Try without dispatch fee", "جرّب دون رسم إرسال")
            swap = f'<button name="compare_fee" value="none">{caption}</button>'
    quick = more = ""
    for prefix, labels in [("s0_", SUPPLY), ("r0_", ROUTE)]:
        for key, label in labels.items():
            field = prefix + key
            kind = "date" if key in ("observed", "quote_through") else "text"
            line = f'<label>{t(label, AR[key])}<input required dir="auto" type="{kind}" name="{
                field
            }" value="{e(values.get(field, ""))}"></label>'
            if key in main:
                quick += line
            else:
                more += line
    identity = "".join(
        hidden(k, values[k]) for k in ("demo", "s0_material_id", "r0_application_id")
    )
    return f"""<form method="post" action="/workspace/planner" class="card">{identity}{
        hidden("guided", 1)
    }
    <h2>{t("Route assumptions · SAR", "افتراضات المسار · ريال سعودي")}</h2>{error}
    <div class="grid">{quick}</div>
    <details {"open" if error or not demo else ""}><summary>{
        t("Quote, yield, costs and limits", "العرض ونسب الإنتاج والتكاليف والحدود")
    }</summary>
    <div class="grid">{more}</div></details>
    <button>{t("Calculate value", "احسب القيمة")}</button>
    {swap}<button name="download" value="yes">{
        t("Export calculation", "تصدير الحساب")
    }</button></form>"""


BLOCK = {
    "QUOTE_INACTIVE": ("Check the quote dates.", "تحقق من تواريخ العرض."),
    "REFRESH_QUOTE": (
        "Extend coverage to the date of need.",
        "تحقق من صلاحية العرض حتى تاريخ الطلب.",
    ),
    "NO_FUNCTIONAL_PATH": ("Choose a compatible use.", "اختر استخداماً متوافقاً."),
    "UNKNOWN_VOLUME": ("Confirm batch weight.", "تحقق من وزن الدفعة."),
    "BASELINE_MISMATCH": (
        "Match the current net to the saved profile.",
        "طابق القيمة الحالية مع الملف المحفوظ.",
    ),
    "BELOW_MINIMUM": (
        "Below the minimum. Review pooled delivery.",
        "الكمية دون الحد الأدنى. راجع التجميع.",
    ),
    "CAPACITY": ("Check input capacity and output demand.", "تحقق من طاقة الاستقبال والطلب."),
    "CONFLICT": ("Resolve the specification conflict.", "عالج تعارض المواصفات."),
    "MISSING_INPUT": ("Obtain the missing evidence.", "استكمل الأدلة الناقصة."),
}
DECISION = {
    "ROBUST": ("Both parties gain in both cases", "يستفيد الطرفان في الحالتين"),
    "SENSITIVE": ("The downside puts a gain at risk", "المكسب معرض للخطر في السيناريو المتحفظ"),
    "RENEGOTIATE": ("Review the price split", "راجع توزيع القيمة"),
    "KEEP_CURRENT": ("Keep the current arrangement", "احتفظ بالترتيب الحالي"),
    "BLOCKED": ("Resolve these checks first", "عالج هذه الملاحظات أولاً"),
}


def transfer(plan):
    return DecisionCase.from_plan(plan).network().model_dump(mode="json")


def amount(raw, signed=False):
    number = Decimal(raw)
    decimals = max(2, -number.as_tuple().exponent)
    return format(number, ("+" if signed else "") + f",.{decimals}f")


def outcome(option, plan):
    status = option["status"]
    html = f'<section class="flow" role="status"><h2>{t(*DECISION[status])}</h2>'
    for code in option["blockers"]:
        html += f"<p>{t(*BLOCK[code])}</p>"
    if status == "BLOCKED":
        return html + "</section>"
    version = DecisionCase.from_plan(plan).version()
    if current.get().preview:
        from crr.review_ui import economics

        adverse = option["adverse"]
        source = Decimal(plan.supplies[0].current_net_sar_t) * Decimal(adverse["input_t"])
        html += economics(
            t,
            source,
            next(iter(adverse["supplier_delta_sar"].values())),
            adverse["avoided_purchase_sar"],
            adverse["buyer_delta_sar"],
        )
    if version:
        cost = plan.routes[0].dispatch_sar
        caption = t("Dispatch fee", "رسم الإرسال")
        html += f"<p>{case_label(version, t)} · {caption} <bdi>{amount(cost)} SAR</bdi></p>"
        downside = option["adverse"]
        if status == "ROBUST" and Decimal(downside["avoided_purchase_sar"]) > 0:
            saving = percentage(downside["buyer_delta_sar"], downside["avoided_purchase_sar"])
            caption = t(
                "Buyer savings versus new stone in the downside case",
                "وفر المشتري مقارنة بالحجر الجديد في السيناريو المتحفظ",
            )
            html += f"<p>{caption} <bdi>≈ {saving}%</bdi></p>"
    html += (
        t(
            "Change from today’s arrangement · SAR per batch",
            "التغير عن الوضع الحالي · ريال لكل دفعة",
        )
        + '</section><div class="grid">'
    )
    for key, label in [
        ("base", t("Base case", "الحالة الأساسية")),
        ("adverse", t("Downside", "السيناريو المتحفظ")),
    ]:
        case = option[key]
        supplier = next(iter(case["supplier_delta_sar"].values()))
        html += f'<section class="card"><h3>{label}</h3><strong class="total"><bdi>{
            amount(case["joint_delta_sar"], True)
        }</bdi></strong><dl>'
        for name, value in [
            (t("Supplier", "المورد"), supplier),
            (t("Buyer", "المشتري"), case["buyer_delta_sar"]),
            (t("Usable tonnes", "الأطنان الصالحة"), case["output_t"]),
            (t("Haul", "النقل"), case["haul_sar"]),
            (t("Processing", "المعالجة"), case["processing_sar"]),
            (t("Fixed costs", "التكاليف الثابتة"), case["fixed_sar"]),
            (t("Residual cost", "تكلفة المتبقي"), case["residual_cost_sar"]),
        ]:
            html += f'<div class="amount"><dt>{name}</dt><dd><bdi>{amount(value)}</bdi></dd></div>'
        html += "</dl></section>"
    html += "</div>"
    if status == "ROBUST" and current.get().network:
        html += f"""<form action="/workspace/network?ar={int(current.get().arabic)}" method="post">
        {hidden("document", json.dumps(transfer(plan)))}
        <p>{
            t(
                "One supplier, processor and buyer. Recheck limits today without dispatch.",
                "مورد ومعالج ومشترٍ واحد. تحقق من الحدود بتاريخ اليوم دون شحن.",
            )
        }</p>
        <button name="action" value="load">{
            t("Check network capacity", "تحقق من طاقة الشبكة")
        }</button></form>"""
    return html


def quote(records, now, demo, material, application, submitted=None, *, extra_fee=False):
    from crr.planner_workspace import ROUTE, SUPPLY, sample

    index = {(row.kind, row.record_id): (row, p) for row, p in records}
    source = index.get(("MATERIAL", material))
    use = index.get(("APPLICATION", application))
    if not source or not use:
        return screen(
            t("Profile unavailable", "الملف غير متاح"),
            f'<a href="/workspace/paths">{t("Choose a material", "اختر مادة")}</a>',
            404,
        )
    values = {"demo": str(int(demo)), "s0_material_id": material, "r0_application_id": application}
    reference = (
        road_case(extra_fee=extra_fee)
        if demo and (material, application) == (CONCRETE, ROAD)
        else None
    )
    if demo:
        example = sample()
        for prefix, keys, obj in [
            ("s0_", SUPPLY, reference.supply if reference else example.supplies[0]),
            ("r0_", ROUTE, reference.route if reference else example.routes[-1]),
        ]:
            data = obj.model_dump(mode="json")
            values.update({prefix + k: data[k] for k in keys})
    if source[1].current_sar_per_t is not None:
        values["s0_current_net_sar_t"] = str(source[1].current_sar_per_t)
    body = f"<p><bdi>{title(source, demo)}</bdi> / <bdi>{title(use, demo)}</bdi> · {now.date()}</p>"
    if demo:
        body += f"<p>{
            t(
                'Illustrative terms for this example only. Replace them to test another scenario.',
                'شروط افتراضية لهذا المثال فقط. غيّرها لاختبار سيناريو آخر.',
            )
        }</p>"
    if reference:
        caption = t(
            "The buyer pays any dispatch fee. Compare the same load with or without it.",
            "يتحمل المشتري رسم الإرسال. قارن الحمولة نفسها مع الرسم وبدونه.",
        )
        body += f"<p>{caption}</p>"
    invalid = ""
    error = ""
    if submitted is not None:
        values.update(submitted)
        if current.get().preview:
            for prefix, keys in (("s0_", SUPPLY), ("r0_", ROUTE)):
                for key in keys:
                    field = prefix + key
                    if field in values and key not in {"name", "quote_reference"}:
                        values[field] = values[field].translate(DIGITS)
        if reference and submitted.get("compare_fee") in ("extra", "none"):
            values["r0_dispatch_sar"] = road_case(
                extra_fee=submitted["compare_fee"] == "extra"
            ).route.dispatch_sar
        try:
            plan = opportunity_planner.Plan.model_validate(
                dict(
                    demo=demo,
                    supplies=[
                        dict(material_id=material, **{k: values.get("s0_" + k) for k in SUPPLY})
                    ],
                    routes=[
                        dict(
                            application_id=application,
                            shared=False,
                            **{k: values.get("r0_" + k) for k in ROUTE},
                        )
                    ],
                )
            )
            report = opportunity_planner.plan(plan, records, now.date())
            if values.get("download") == "yes":
                return JSONResponse(
                    report,
                    headers={
                        "Cache-Control": "no-store",
                        "Content-Disposition": 'attachment; filename="crr-review.json"',
                    },
                )
            body += outcome(report["options"][0], plan)
        except (ValueError, LookupError, DomainError) as exc:
            label = t(
                "Check dates, yield, downside assumptions and capacity.",
                "تحقق من التواريخ والنسب والافتراضات والطاقة.",
            )
            if isinstance(exc, ValidationError):
                loc = exc.errors()[0]["loc"]
                key = loc[-1] if loc else None
                if key in (SUPPLY | ROUTE):
                    invalid = ("s0_" if key in SUPPLY else "r0_") + key
                    label = (
                        t("Check this field", "راجع الحقل")
                        + " · "
                        + t((SUPPLY | ROUTE)[key], AR[key])
                    )
            error = f'<p id="form-error" role="alert">{label}</p>'
    form = route_form(values, demo, "" if invalid else error)
    body += mark_invalid(form, invalid, label) if invalid else form
    body += f'<p><a href="{url(demo=int(demo), ref=material)}">{
        t("Other uses", "استخدامات أخرى")
    }</a> · <a href="/workspace/planner?demo={int(demo)}">{
        t("Separate multi-route planner", "مخطط متعدد المسارات منفصل")
    }</a></p>'
    return screen(t("Route value", "قيمة المسار"), body, 422 if error else 200)
