"""One read-only example. Every variation goes through the existing network solver."""

import json
from decimal import Decimal
from html import escape
from urllib.parse import urlencode

from fastapi.responses import HTMLResponse

from crr.decision_case import CONCRETE, percentage, road_case
from crr.invited import FEES, READINGS, case_url
from crr.journey import screen, t
from crr.network_planning import solve
from crr.recipient_workspace import hidden
from crr.workspace_ui import asset, current, icon


def variation(records, reading, fee, day):
    # library(demo=True) returns fresh examples. Never change a stored measurement.
    profiles = []
    for entry, profile in records:
        if entry.record_id == CONCRETE and reading != "sample":
            profile = profile.model_copy(deep=True)
            if reading == "outside":
                profile.reports[0] = profile.reports[0].model_copy(update={"value": "13"})
            else:
                profile.reports = []
        profiles.append((entry, profile))
    case = road_case(extra_fee=fee == "extra")
    network = case.network()
    return case, network, solve(network, profiles, day)


def choices(label, options, selected, address):
    links = ""
    for key, text in options:
        marker = ' aria-current="true"' if key == selected else ""
        links += f'<a href="{escape(address(key))}#comparison"{marker}>{text}</a>'
    return f"""<div class="switches"><strong>{label}</strong>
    <div class="segmented" role="group" aria-label="{label}">{links}</div></div>"""


def amount(number):
    return f"<bdi>{Decimal(number):,.2f} SAR</bdi>"


def estimate(case, network, data, fee):
    downside = data["adverse"]
    source = Decimal(case.supply.current_net_sar_t) * Decimal(downside["input_t"])
    buyer = Decimal(downside["avoided_purchase_sar"])
    earnings = Decimal(downside["supplier_delta_sar"][CONCRETE])
    savings = Decimal(downside["buyer_delta_sar"])
    supplier_pct = percentage(earnings, source)
    buyer_pct = percentage(savings, buyer)
    heading = t("Both sides could gain", "قد يستفيد الطرفان")
    total = t("Estimated combined gain", "المكسب المشترك المتوقع")
    metrics = f"""<div class="pair">
    <div>{t("Supplier earns", "زيادة عائد المورّد")}
    <strong><bdi dir="ltr">≈ +{supplier_pct}%</bdi></strong>
    <small>{t("vs. current return", "مقارنة بالعائد الحالي")}</small></div>
    <div>{t("Buyer spends", "انخفاض تكلفة المشتري")}
    <strong><bdi dir="ltr">≈ −{buyer_pct}%</bdi></strong>
    <small>{t("vs. new stone", "مقارنة بالحجر الجديد")}</small></div></div>"""
    output = Decimal(downside["output_t"]).normalize()
    text = t(f"{output} tonnes usable after sorting", f"{output} طن صالح للاستخدام بعد الفرز")
    panel = f"""<section class="forecast"><h2>{heading}</h2>{metrics}
    <div class="combined">{total} {amount(downside["joint_delta_sar"])}</div>
    </section>"""
    summary = t("How the estimate works", "كيف حُسب التقدير")
    breakdown = ""
    for label, value in [
        (t("Supplier’s current return", "عائد المورّد الحالي"), source),
        (t("Proposed return after handling", "العائد المقترح بعد المناولة"), source + earnings),
        (t("Cost of equivalent new stone", "تكلفة الحجر الجديد المكافئ"), buyer),
        (t("Proposed delivered cost", "التكلفة المقترحة مع التوصيل"), buyer - savings),
        (t("Dispatch included in that cost", "رسم الإرسال ضمن التكلفة"), case.route.dispatch_sar),
        (t("Haul included in that cost", "النقل ضمن التكلفة"), downside["haul_sar"]),
    ]:
        breakdown += f"<dt>{label}</dt><dd>{amount(value)}</dd>"
    note = t(
        "Conservative forecast for one load. Includes handling, testing, transport, "
        "processing and disposal. Only the buyer pays dispatch.",
        "توقع متحفظ لحمولة واحدة يشمل المناولة والفحص والنقل والمعالجة والتخلص من البقايا. "
        "يتحمل المشتري وحده رسم الإرسال.",
    )
    details = f"""<details><summary>{summary}</summary><p>{text}. {note}</p>
    <dl>{breakdown}</dl></details>"""
    query = escape(
        urlencode(dict(guided=1, demo=1, material=CONCRETE, application=case.route.application_id))
    )
    next_step = t(
        "Confirm the batch, permissions and capacity with both parties before proceeding.",
        "تحقّق مع الطرفين من الدفعة والتصاريح والسعة قبل المتابعة.",
    )
    # Carry the exact selected quote to the existing scoped services.
    terms = f"/workspace/planner?{query}&amp;example_fee={fee}"
    tools = f'<a href="{terms}">{t("Edit route terms", "تعديل شروط المسار")}</a>'
    if current.get().network:
        action = t("Check network capacity", "التحقق من سعة الشبكة")
        dest = f"/workspace/network?ar={int(current.get().arabic)}&amp;resume=road-sample-{fee}"
        tools = (
            f"""<form method="post" action="{dest}">
        {hidden("document", json.dumps(network.model_dump(mode="json")))}
        <button name="action" value="load">{action}{icon("arrow")}</button></form>"""
            + tools
        )
    from crr.review_ui import economics

    panel += economics(t, source, earnings, buyer, savings)
    return panel, details, next_step, tools


def show(request, records, now):
    params = request.query_params
    reading = params.get("reading", "sample")
    fee = params.get("fee", "standard")
    if reading not in READINGS or fee not in FEES:
        return HTMLResponse(status_code=404)
    case, network, report = variation(records, reading, fee, now.date())
    option = report["options"][0]
    check = option["reviews"][0]["checks"][0]
    limit = escape(check["required"]["value"])
    result = check["result"]
    current_ar = current.get().arabic
    title = t("Concrete for road base", "خرسانة لطبقة أساس الطريق")
    back = t("Home", "الرئيسية")
    language = t("العربية", "English")
    toggle = escape(case_url(reading, fee))
    original = next(profile for entry, profile in records if entry.record_id == CONCRETE)
    qty = escape(str(original.available_t))
    sample = escape(str(original.reports[0].value))
    route = t(
        f"{qty} tonnes of crushed concrete · {case.route.distance_km} km to the plant",
        f"{qty} طنًا من الخرسانة المكسرة · {case.route.distance_km} كم إلى المصنع",
    )
    extra = road_case(extra_fee=True).route.dispatch_sar
    controls = choices(
        t("Fine particles", "الحبيبات الدقيقة"),
        [
            ("sample", t(f"{sample}% sample", f"عينة {sample}%")),
            ("outside", t("Try 13%", "جرّب 13%")),
            ("missing", t("No test", "دون فحص")),
        ],
        reading,
        lambda k: case_url(k, fee),
    )
    controls += choices(
        t("Dispatch fee", "رسم الإرسال"),
        [
            ("standard", t("No extra fee", "دون رسم إضافي")),
            ("extra", f"<bdi>+ {extra} SAR</bdi>"),
        ],
        fee,
        lambda k: case_url(reading, k),
    )
    if result == "WITHIN" and option["status"] == "ROBUST" and report["best"]["selected"] == ["B"]:
        panel, details, next_step, tools = estimate(case, network, option, fee)
    else:
        if result == "MISSING":
            heading = t("A test is missing", "نتيجة الفحص مفقودة")
            next_step = t(
                "Request a dated fine particle test for this batch.",
                "اطلب فحصًا مؤرخًا للحبيبات الدقيقة لهذه الدفعة.",
            )
        elif result == "OUTSIDE":
            heading = t("Above the buyer’s limit", "تجاوز حد المشتري")
            next_step = t(
                "Check a different batch or discuss another use.",
                "افحص دفعة أخرى أو ناقش استخدامًا آخر.",
            )
        else:
            heading = t("Review required", "المراجعة مطلوبة")
            next_step = t(
                "Check capacity and terms before comparing costs.",
                "راجع السعة والشروط قبل مقارنة التكاليف.",
            )
        note = t(
            "The estimate is on hold until the checks pass.", "التقدير معلّق حتى اجتياز الفحوص."
        )
        panel = f'<section class="forecast hold"><h2>{heading}</h2><p>{note}</p></section>'
        details = ""
        restore = t("Restore sample", "استعادة العينة")
        tools = f'<a class="action" href="{escape(case_url("sample", fee))}">{restore}</a>'
    boundary = t(f"Buyer limit · {limit}% fines", f"حد المشتري · {limit}% حبيبات دقيقة")
    caution = t(
        "Synthetic example · Changes are for comparison only. No dispatch or approval.",
        "مثال افتراضي · التغييرات للمقارنة فقط. لا إرسال ولا اعتماد.",
    )
    label = t("What to check next", "ما الذي يجب التحقق منه؟")
    body = f"""<article class="decision">
    <div class="return"><a href="/workspace">{back}</a>
    <a href="{toggle}&amp;ar={int(not current_ar)}" lang="{t("ar", "en")}">{language}</a></div>
    <h1>{title}</h1><p class="route">{route}</p>
    <div class="comparison" id="comparison" tabindex="-1"><section class="inputs">
    <div class="spec">{asset("aggregate.svg")}<strong>{boundary}</strong></div>{controls}
    </section>{panel}</div>
    <section class="next"><div><h2>{label}</h2><p>{next_step}</p></div>
    <div class="actions">{tools}</div></section>
    {details}<p class="muted">{caution}</p></article>"""
    return screen(title, body, case=True)
