"""Invited preview only. Forms work without script, model service or third-party assets."""

from html import escape as e
from uuid import uuid4

from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm.exc import StaleDataError

from crr import intake as service
from crr import journey, resource_paths
from crr import recipient_api as api
from crr.intake import Draft
from crr.journey import screen, t
from crr.recipient_workspace import hidden
from crr.resource_workspace import ROOT, extract, library
from crr.workspace_ui import current, icon, mark_invalid


def allowed(p):
    return (
        current.get().preview
        and current.get().compare
        and ("admin:*" in p.scopes or api.WRITE <= set(p.scopes))
    )


def url(key):
    return f"{ROOT}?draft={key}"


def language():
    return t("en", "ar")


def link(row):
    data = Draft.model_validate(row.payload)
    name = data.name or data.note[:60]
    label = t("Need", "احتياج") if data.need else t("Supply", "عرض")
    if data.sample:
        label = t("Example", "مثال")
    return f'<a href="{url(row.id)}">{icon("box")}<span>{label} · <bdi>{e(name)}</bdi> <bdi>{
        e(data.batch)
    }</bdi></span><time>{row.updated_at.date()}</time>{icon("arrow")}</a>'


def history(db, p, page):
    page = min(max(page, 1), 1000000)
    rows = service.recent(db, p, 26, 25 * (page - 1))
    body = f'<section class="work">{"".join(map(link, rows[:25]))}</section>'
    if page > 1:
        body += f'<a href="?drafts={page - 1}">{t("Previous", "السابق")}</a> '
    if len(rows) > 25:
        body += f'<a href="?drafts={page + 1}">{t("Next", "التالي")}</a>'
    return screen(
        t("My drafts", "مسوداتي"),
        body + f'<p><a href="{ROOT}">{t("New draft", "مسودة جديدة")}</a></p>',
    )


def field(key, label, value="", limit=80):
    return f'<label>{label}<input dir="auto" name="{key}" maxlength="{limit}" value="{
        e(value)
    }"></label>'


def quantity(data):
    return f"""<div class="measure">{field("amount", t("Amount", "الكمية"), data.amount, 24)}
    <label>{t("Unit", "الوحدة")}<select name="unit">
    <option value="t">{t("Tonnes", "طن")}</option>
    <option value="kg" {"selected" if data.unit == "kg" else ""}>{
        t("Kilograms", "كيلوغرام")
    }</option></select></label></div>"""


def describe(data):
    return f"""<label>{
        t("Description or lines from a sample report", "الوصف أو أسطر من تقرير تجريبي")
    }
    <textarea name="note" dir="auto" rows="3" maxlength="4096">{e(data.note)}</textarea></label>"""


def name_field(data):
    label = t("Intended use", "الاستخدام المطلوب") if data.need else t("Material", "المادة")
    return field("name", label, data.name, 120)


def example(need):
    return (
        t("I need 8 tonnes for a road base trial", "أحتاج إلى ٨ أطنان من أجل تجربة أساس الطريق")
        if need
        else t("I have 12 tonnes of crushed concrete", "لدي ١٢ طن من خرسانة مكسرة")
    )


def start(need, values=None, error="", invalid="note"):
    values = values or {}
    data = Draft(
        need=need,
        language=language(),
        note=values.get("note", "")[:4096],
        name=values.get("name", "")[:120],
        amount=values.get("amount", "")[:24],
        unit="kg" if values.get("unit") == "kg" else "t",
    )
    title = t("What do you need?", "ماذا تحتاج؟") if need else t("What do you have?", "ماذا لديك؟")
    flag = hidden("need", int(need)) + hidden("submission", uuid4().hex)
    form = f'<form method="post" action="{ROOT}/draft">{flag}'
    opposite = (
        t("I have a material", "لدي مادة") if need else t("I need a material", "أحتاج إلى مادة")
    )
    other = ROOT if need else "/workspace/market"
    body = f"""<div class="intake"><section class="paper">
    {form}{describe(data)}
    <p class="hint">{
        t(
            "Jev finds names and a quantity. Add Batch: and Site: on separate lines.",
            "يستخرج Jev الأسماء والكمية. اكتب دفعة: وموقع: في سطرين منفصلين.",
        )
    }</p>
    <p class="hint">{t("For example", "مثال")} · {example(need)}</p>
    <details {"open" if data.name or data.amount or invalid == "amount" else ""}><summary>{
        t("Enter details by hand", "إدخال التفاصيل يدويًا")
    }</summary>
    {name_field(data)}{quantity(data)}</details>
    <div class="actions"><button>{t("Save and review", "حفظ ومراجعة")}{icon("arrow")}</button>
    <button name="example" value="1" class="quiet">{
        t("Try the example", "جرّب المثال")
    }</button></div>
    </form></section>
    <p class="hint">{
        t(
            "Use fictional data only. Leave anything you don’t know blank.",
            "استخدم بيانات افتراضية فقط. اترك ما لا تعرفه فارغًا.",
        )
    }</p>
    <details {"open" if "csv" in values else ""}><summary>{
        t("Add more · multiple batches or CSV", "إضافة المزيد · دفعات متعددة أو CSV")
    }</summary>
    {form}<p>{
        t(
            "Paste up to 25 rows with distinct batch names. Use kg or t.",
            "الصق حتى ٢٥ صفًا بأسماء دفعات مختلفة. استخدم kg أو t.",
        )
    }</p>
    <pre dir="ltr">name,amount,unit,batch
Crushed concrete,8000,kg,A</pre>
    <label>{
        t("CSV including header", "بيانات CSV مع العناوين")
    }<textarea dir="ltr" rows="4" name="csv" required maxlength="15000">{
        e(values.get("csv", ""))
    }</textarea></label>
    <button>{t("Check and save drafts", "تحقق واحفظ المسودات")}</button></form></details>
    <div class="lane"><a href="{journey.url(demo=0, need=int(need))}">{
        t("Browse profiles", "تصفح الملفات")
    }</a>
    <a href="{ROOT}?drafts=1">{t("My drafts", "مسوداتي")}</a><a href="{other}">{
        opposite
    }</a></div></div>"""
    if error:
        body = mark_invalid(body, "csv" if "csv" in values else invalid, error)
    return screen(title, body, 422 if error else 200)


def catalogue(db, p, data):
    records, now, _ = library(db, p.organization_id, data.sample)
    kind = "APPLICATION" if data.need else "MATERIAL"
    choices = {r.record_id: (r, pr) for r, pr in records if r.kind == kind}
    return records, choices, now


def evidence(data, profile, pending):
    if data.need:
        return ""
    body = ""
    for i, report in enumerate(profile.reports):
        code = report.property_code
        val = data.corrections.get(code, report.value)
        body += f"""<div><p><bdi>{e(report.issuer)} · {e(report.reference)} · {
            report.observed
        }</bdi></p>
        {
            field(
                f"reading{i}",
                f"{e(term(code))} · {e(term(report.unit))} ({t('original', 'الأصل')} {
                    report.value
                } ± {report.uncertainty})",
                pending.get(f"reading{i}", val),
                16,
            )
        }</div>"""
    if not body:
        return ""
    return f"""<details {
        "open" if pending or data.corrections or extract(data.note) else ""
    }><summary>{t("Review evidence", "مراجعة الأدلة")}</summary>
    <p>{
        t(
            "Test a correction or clear an unknown reading. The original stays unchanged.",
            "عدّل القراءة لاختبار التصحيح أو امسحها عند عدم التأكد. يبقى التقرير الأصلي دون تغيير.",
        )
    }</p>{body}</details>"""


def adjusted(data, profile):
    changes = {}
    if data.need:
        if data.mass:
            from decimal import Decimal

            changes["minimum_t"] = max([data.mass, profile.minimum_t or "0"], key=Decimal)
    else:
        changes["available_t"] = data.mass
        readings = []
        for report in profile.reports:
            val = data.corrections.get(report.property_code, report.value)
            if val:
                readings.append(report.model_dump(mode="json") | {"value": val})
        changes["reports"] = readings
    return type(profile).model_validate(profile.model_dump(mode="json") | changes)


def term(key):
    return {
        "fines": t("Fine particles", "الحبيبات الدقيقة"),
        "moisture": t("Moisture", "الرطوبة"),
        "purity": t("Purity", "النقاء"),
        "ash": t("Ash", "الرماد"),
        "available_t": t("Available quantity", "الكمية المتاحة"),
        "availability": t("Availability date", "تاريخ التوفر"),
        "percent": "%",
    }.get(key, key)


def results(data, selected, records, now):
    row, profile = selected
    candidates = [pair for pair in records if pair[0].kind != row.kind]
    index = {r.record_id: (r, pr) for r, pr in candidates}
    matches = resource_paths.screen((row, adjusted(data, profile)), candidates, {}, now)["results"]
    if not matches:
        return f"<p>{
            t(
                'No shared function found. Check the profile or browse other uses.',
                'لا توجد وظيفة مشتركة. راجع الملف أو تصفح استخدامات أخرى.',
            )
        }</p>"
    body = f"<h2>{
        t('Possible materials', 'مواد محتملة')
        if data.need
        else t('Possible uses', 'استخدامات محتملة')
    }</h2>"
    body += f"<p>{
        t(
            'Based on profile evidence. Confirm batch, tests and permissions separately.',
            'سيناريو يستند إلى الملف المحدد وأدلته. تأكد من الدفعة والفحوصات والتصاريح بشكل مستقل.',
        )
    }</p>"
    body += f"<small>{
        t(
            'Review order follows evidence readiness, then fewer conflicts and missing facts.',
            'الأولوية لجاهزية الأدلة ثم لأقل عدد من التعارضات والنواقص. لا يُفترض سعر.',
        )
    }</small>"
    for rank, match in enumerate(sorted(matches, key=service.evidence_order), 1):
        pair = index[match["material" if data.need else "application"]["record_id"]]
        status = {
            "INVESTIGATE": t("Worth investigating", "يستحق الدراسة"),
            "MISSING_INPUT": t("Check evidence", "تحقق من الأدلة"),
            "CONFLICT": t("Requirement conflict", "تعارض مع المتطلبات"),
        }[match["status"]]
        body += f'<article class="paper"><strong>{rank} · {status}</strong><h3>{
            journey.title(pair, data.sample)
        }</h3>'
        action = {
            "INVESTIGATE": t(
                "Confirm capacity and obtain current terms.", "تحقق من السعة واطلب الشروط الحالية."
            ),
            "MISSING_INPUT": t(
                "Collect the missing evidence before comparing costs.",
                "اجمع الأدلة الناقصة قبل مقارنة التكاليف.",
            ),
            "CONFLICT": t(
                "Resolve the conflicting specification before proceeding.",
                "عالج تعارض المواصفات قبل المتابعة.",
            ),
        }[match["status"]]
        body += f"<p>{action}</p>"
        for check in match["checks"]:
            rule = check["required"]
            sign = "≤" if rule["bound"] == "max" else "≥"
            read = check["reading"]
            value = (
                f"{read['value']} ± {read['uncertainty']}" if read else t("Unknown", "غير معروف")
            )
            body += f"<p><bdi>{e(term(rule['property_code']))} {sign} {rule['value']} {
                e(term(rule['unit']))
            }</bdi> · {t('Reading', 'القراءة')} <bdi>{value}</bdi></p>"
        for key, label in [
            ("missing", t("Confirm", "تحقق من")),
            ("conflicts", t("Outside requirements", "خارج المتطلبات")),
            ("process", t("Processing", "المعالجة")),
        ]:
            if match[key]:
                body += f"<p>{label} · <bdi>{
                    e(
                        ', '.join(
                            journey.example_text(term(item), data.sample) for item in match[key]
                        )
                    )
                }</bdi></p>"
        if match["status"] == "INVESTIGATE" and current.get().compare:
            route = journey.url(
                "planner",
                demo=int(data.sample),
                material=match["material"]["record_id"],
                application=match["application"]["record_id"],
            )
            body += f"""<p><a class="proceed" href="{route}">{
                t("Compare original profile terms", "قارن شروط الملف الأصلي")
            }</a><small>{
                t(
                    "Uses original quantity and evidence. Draft edits stay here.",
                    "تستخدم الكمية والأدلة الأصلية. تبقى تعديلات المسودة هنا.",
                )
            }</small></p>"""
        body += (
            f"<small><bdi>{e(pair[0].source_identity)} · {pair[1].observed}</bdi></small></article>"
        )
    return body


def unavailable(status=404):
    return screen(
        t("Draft unavailable", "المسودة غير متاحة"),
        f'<a href="{ROOT}">{t("Start again", "ابدأ من جديد")}</a>',
        status,
    )


def recommendations(db, p, data):
    if data.sample or data.profile:
        return {}
    sample = data.model_copy(update={"sample": True})
    records, choices, _ = catalogue(db, p, sample)
    return {key: choices[key] for key, _ in service.suggest(sample, records, journey.EXAMPLES)}


def summary(data, selected):
    if selected:
        row, pr = selected
        name = journey.title((row, pr.model_copy(update={"available_t": None})), data.sample)
    else:
        name = e(data.name or data.note.splitlines()[0][:100])
    amount = (
        f"{data.mass} {t('t', 'طن')}" if data.mass else t("Quantity unknown", "الكمية غير معروفة")
    )
    return f"""<div class="batch-line">{icon("box")}<bdi>{name}</bdi><bdi>{amount}</bdi></div>"""


def conflict(db, p, record, form):
    # Keep old edits outside the current form. The next POST must use the latest version.
    labels = {
        "name": t("Name", "الاسم"),
        "amount": t("Amount", "الكمية"),
        "unit": t("Unit", "الوحدة"),
        "batch": t("Batch", "الدفعة"),
        "site": t("Location", "الموقع"),
    }
    for key in form:
        if key.startswith("reading") and key[7:].isdecimal() and len(key) <= 10:
            labels[key] = t("Reading", "القراءة") + f" {int(key[7:]) + 1}"
    rows = "".join(
        f"<dt>{label}</dt><dd><bdi>{e(form[key]) or '—'}</bdi></dd>"
        for key, label in labels.items()
        if key in form
    )
    warning = t(
        "A newer draft is shown. Your older edit was not applied.",
        "هذه نسخة أحدث. لم يطبق التعديل القديم.",
    )
    copy = t("Your unsaved entries · copy what you need", "تعديلاتك غير المحفوظة · انسخ ما تحتاجه")
    panel = f"<details open><summary>{copy}</summary><dl>{rows}</dl></details>"
    return review(db, p, record, warning, 409, recovery=panel)


def review(
    db, p, record, warning="", status=200, *, pending=None, invalid="", recovery="", advice=""
):
    if record is None:
        return unavailable()
    data = Draft.model_validate(record.payload)
    records, choices, now = catalogue(db, p, data)
    selected = choices.get(data.profile)
    suggestions = dict(service.suggest(data, records, journey.EXAMPLES))
    pending = pending or {}
    # Never feed unvalidated text to the solver, links, suggestions or stored revision.
    edit = data.model_copy(
        update={
            k: pending[k]
            for k in ("name", "batch", "site", "amount", "unit", "profile")
            if k in pending
        }
    )
    alert = f'<p id="form-error" role="alert">{e(warning)}</p>' if warning and not invalid else ""
    body = f"""<div class="intake">{alert}{recovery}<div class="lane">
    <span role="status">{
        t("Last saved", "آخر حفظ") if pending else icon("check") + t("Saved", "تم الحفظ")
    } · {record.updated_at.strftime("%Y-%m-%d %H:%M")} UTC</span>
    <a href="{ROOT}?drafts=1">{t("My drafts", "مسوداتي")}</a></div>"""
    if not pending:
        body += summary(data, selected)
    if data.sample:
        body += f"<p>{
            t(
                'Example library · separate from your organization’s profiles',
                'مكتبة الأمثلة · منفصلة عن ملفات المنشأة',
            )
        }</p>"
    if data.profile and not selected:
        body += f'<p role="alert">{
            t(
                "The selected profile is no longer available. Choose again.",
                "لم يعد الملف متاحًا. اختر من جديد.",
            )
        }</p>'
    if selected and not pending:
        if data.sample and can_ask(p):
            from crr.intelligence.adapters.registry import LAYA_KEY

            body += f"""<details class="paper" {"open" if advice else ""}><summary>{
                t("Ask Jev about this example", "اسأل Jev عن هذا المثال")
            }</summary>
            <p>{
                t(
                    "Only the sample title goes to local Laya. Advice cannot change the ranking.",
                    "يُرسل عنوان المثال فقط إلى Laya المحلي. لا تغير الاقتراحات الترتيب.",
                )
            }</p>
            <form method="post" action="{ROOT}/draft?draft={record.id}">
            {hidden("draft", record.id)}{hidden("version", record.version)}
            <button name="advisor" value="{LAYA_KEY}">{
                t("Check with Laya", "تحقق باستخدام Laya")
            }</button></form>
            <p role="status"><bdi>{e(advice)}</bdi></p></details>"""
        body += results(data, selected, records, now)
    stamp = hidden("version", record.version) + hidden("draft", record.id)
    body += f'<form class="paper" method="post" action="{ROOT}/draft?draft={record.id}">{stamp}'
    if selected:
        body += evidence(data, selected[1], pending)
    if data.note:
        hints = extract(data.note)
        source = service.infer_mass(data.note)
        body += f"<details {'open' if hints or not selected else ''}><summary>{
            t('Source and local suggestions', 'المصدر والاقتراحات المحلية')
        }</summary>"
        body += f'<p dir="auto">{e(data.note)}</p><small>JEV · {e(data.task)} · {data.language} · {
            t("revision", "النسخة")
        } {record.version}</small>'
        if source:
            body += f"<p>{t('Quantity in source', 'الكمية في المصدر')} · <mark>{
                e(source[2])
            }</mark></p>"
        for line, k, v, u in hints:
            body += f"<p>{t('Line', 'السطر')} {line} · <bdi>{e(k)} {e(v)} {e(u)}</bdi></p>"
        if hints:
            body += f"<p>{
                t(
                    'Check each reading. No report values were imported.',
                    'تحقق من كل قراءة. لم تُستورد قيم التقرير.',
                )
            }</p>"
        body += "</details>"
    body += name_field(edit) + quantity(edit)
    if not pending and not data.amount:
        body += f'<p class="hint">{
            t(
                "Quantity unknown. Enter one amount if known.",
                "الكمية غير معروفة. أدخل كمية واحدة إن توفرت.",
            )
        }</p>'
    elif not pending:
        body += f'<p class="hint">{data.mass} {t("tonnes", "طن")}</p>'
    body += f"<details {'open' if edit.batch or edit.site else ''}><summary>{
        t('Batch and location', 'الدفعة والموقع')
    }</summary>{field('batch', t('Batch', 'الدفعة'), edit.batch)}{
        field('site', t('Location', 'الموقع'), edit.site)
    }</details>"
    if choices:
        body += f'<label>{
            t("Profile to test", "الملف المراد اختباره")
        }<select name="profile"><option value="">{t("No profile selected", "لم يُحدد ملف")}</option>'
        for key in sorted(choices, key=lambda k: k not in suggestions):
            row, pr = choices[key]
            label = journey.title((row, pr), data.sample)
            hint = f" · {e(suggestions[key])}" if key in suggestions else ""
            body += f'<option value="{e(key)}" {"selected" if key == edit.profile else ""}>{
                label
            } · {e(row.source_identity)} · {pr.observed}{hint}</option>'
        body += "</select></label>"
        if suggestions and not selected:
            body += f"<p>{
                t('Names found · choose one to test', 'الأسماء الموجودة · اختر واحدًا للاختبار')
            } · {e(' / '.join(suggestions.values()))}</p>"
    if not choices and not data.sample:
        body += f"<p>{
            t(
                'No saved profile in this library. Try the example library or keep your draft.',
                'لا يوجد ملف محفوظ هنا. جرب مكتبة الأمثلة أو احتفظ بالمسودة.',
            )
        }</p>"
    body += f'<div class="actions"><button>{
        t("Save and check", "حفظ وفحص") if choices else t("Save draft", "حفظ المسودة")
    }</button>'
    if not data.profile:
        body += f'<button class="quiet" name="switch" value="1">{
            t("Use organization profiles", "استخدام ملفات المنشأة")
            if data.sample
            else t("Try sample profiles", "جرّب ملفات الأمثلة")
        }</button>'
    body += "</div>"
    if not suggestions and (examples := recommendations(db, p, data)):
        body += f"""<p>{
            t(
                "Try a matching example. Its measurements stay separate from your records.",
                "جرّب مثالًا مطابقًا. تبقى قياساته منفصلة عن سجلاتك.",
            )
        }</p>"""
        for key, pair in examples.items():
            body += f"""<button name="try_profile" value="{e(key)}">
            {t("Test example", "اختبر المثال")} · {journey.title(pair, True)}</button>"""
    body += "</form>"
    if invalid:
        body = mark_invalid(body, invalid, warning)
    if not pending and not data.need and current.get().discovery and not data.sample:
        from crr.recipient_workspace import named_search

        body += named_search(db, p, data.mass, data.batch)
    body += f'<p><a href="{"/workspace/market" if data.need else ROOT}">{
        t("Add another draft", "إضافة مسودة أخرى")
    }</a></p></div>'
    return screen(
        t("Your requirement", "احتياجك") if data.need else t("Your material", "مادتك"), body, status
    )


def create(db, p, form):
    need = form.get("need") == "1"
    if "csv" in form:
        try:
            items = service.parse_rows(form["csv"], need, language())
        except ValueError as exc:
            return start(
                need,
                form,
                t("Check CSV line ", "راجع السطر ")
                + str(exc.args[0])
                + t(
                    " · Check columns, positive mass, unit and unique batch. Nothing saved.",
                    " · راجع الأعمدة والكمية الموجبة والوحدة واسم الدفعة الفريد. لم يتم الحفظ.",
                ),
            )
        service.create_once(db, p, items, form.get("submission", ""))
        return RedirectResponse(ROOT + "?drafts=1", 303)
    sample = form.get("example") == "1"
    note = example(need) if sample else form.get("note", "").strip()
    name = "" if sample else form.get("name", "").strip()
    amount = "" if sample else form.get("amount", "").strip()
    unit = form.get("unit", "t")
    if not note and not name:
        return start(need, form, t("Describe a material or its use.", "صف المادة أو استخدامها."))
    if not amount and (hit := service.infer_mass(note)):
        amount, unit, _ = hit
    try:
        data = Draft(
            need=need,
            sample=sample,
            note=note,
            **service.note_fields(note),
            name=name,
            amount=amount,
            unit=unit,
            language=language(),
        )
        if data.amount:
            service.tonnes(data.amount, data.unit)
    except ValueError:
        return start(
            need,
            form,
            t(
                "Check the description and enter one positive quantity in kg or tonnes.",
                "تحقق من الوصف وأدخل كمية موجبة واحدة بالكيلوغرام أو الطن.",
            ),
            "amount",
        )
    if sample:
        records, _, _ = catalogue(db, p, data)
        data.profile = next(iter(dict(service.suggest(data, records, journey.EXAMPLES))), "")
    key = service.create_once(db, p, [data], form.get("submission", ""))
    return RedirectResponse(url(key), 303)


def can_ask(p):
    from crr.industrial_source_api import WRITE

    return "admin:*" in p.scopes or (WRITE | {"intelligence:advise"}) <= set(p.scopes)


def submit(request, db, p, form):
    if not allowed(p):
        return unavailable()
    if "advisor" in form and not form.get("draft"):
        return unavailable(403)
    if "draft" not in form and "draft" not in request.query_params:
        return create(db, p, form)
    key = form.get("draft", "")
    record = service.load(db, p, key)
    if not record or request.query_params.get("draft") != key:
        return unavailable()
    if str(record.version) != form.get("version"):
        return conflict(db, p, record, form)
    old = Draft.model_validate(record.payload)
    _, choices, _ = catalogue(db, p, old)
    if "advisor" in form:
        from crr.industrial_source_api import advisory_hint
        from crr.intelligence.adapters.registry import LAYA_KEY

        if not (
            old.sample
            and old.profile in choices
            and can_ask(p)
            and form["advisor"] == LAYA_KEY
            and request.headers.get("origin") == str(request.base_url).rstrip("/")
        ):
            return unavailable(403)
        task, question = (
            ("inverse-discovery", "feedstock") if old.need else ("discovery-focus", "focus")
        )
        hint = advisory_hint(
            request, db, p, LAYA_KEY, task, question, choices[old.profile][0].title
        )
        answer = (
            t(
                "No local suggestion. Review the evidence below.",
                "لا يوجد اقتراح محلي. راجع الأدلة أدناه.",
            )
            if isinstance(hint, str)
            else str(hint[0])
        )
        return review(db, p, record, advice=answer)
    ref = form.get("profile", "")
    if ref and ref not in choices:
        return unavailable()
    switch = form.get("switch") == "1"
    quick = form.get("try_profile")
    if quick:
        examples = recommendations(db, p, old)
        if quick not in examples or switch:
            return unavailable()
        choices = examples
    invalid = "name"
    try:
        data = Draft(
            **{k: form.get(k, "").strip() for k in ("name", "batch", "amount", "site", "unit")},
            need=old.need,
            note=old.note,
            language=language(),
            sample=bool(quick) or old.sample != switch,
            profile=quick or ("" if switch else ref),
        )
        if not data.name and not data.note:
            raise ValueError
        invalid = "amount"
        if data.amount:
            service.tonnes(data.amount, data.unit)
        if data.profile:
            ref = data.profile
            profile = choices[ref][1]
            if not data.need:
                for i, r in enumerate(profile.reports):
                    if old.profile == ref:
                        value = (
                            form.get(f"reading{i}", old.corrections.get(r.property_code, r.value))
                            .strip()
                            .translate(service.DIGITS)
                        )
                    else:
                        # A conflicting pasted line invalidates the proposed reading.
                        value = r.value
                        if any(
                            k == r.property_code and (v != r.value or u != r.unit)
                            for _, k, v, u in extract(data.note)
                        ):
                            value = ""
                    if value != r.value:
                        data.corrections[r.property_code] = value
            # Validate individual readings in form order. Cleared readings are
            # omitted from the solver, so its list indexes may no longer match.
            if old.profile == ref and not data.need:
                for i, report in enumerate(profile.reports):
                    if value := data.corrections.get(report.property_code):
                        invalid = f"reading{i}"
                        type(report).model_validate(
                            report.model_dump(mode="json") | {"value": value}
                        )
            adjusted(data, profile)
    except (ValidationError, ValueError) as exc:
        if isinstance(exc, ValidationError):
            loc = exc.errors()[0]["loc"]
            if loc and loc[0] in {"name", "amount", "unit", "site", "batch"}:
                invalid = loc[0]
        message = t(
            "Check the highlighted field. Your edits are still here.",
            "راجع الحقل المحدد. تعديلاتك ما زالت هنا.",
        )
        if invalid == "amount":
            message = t(
                "Use whole kg or up to three decimals in tonnes. Leave blank if unknown.",
                "أدخل كيلوجرامات كاملة أو أطنانًا حتى ثلاث منازل عشرية، أو اترك الحقل فارغًا.",
            )
        elif invalid.startswith("reading"):
            message = t(
                "Check the reading or clear it if unknown. Your edits are still here.",
                "راجع القراءة أو امسحها إن لم تعرفها. تعديلاتك ما زالت هنا.",
            )
        return review(
            db,
            p,
            record,
            message,
            422,
            pending=form,
            invalid=invalid,
        )
    service.save(db, p, data, record)
    try:
        db.commit()
    except StaleDataError:
        db.rollback()
        return conflict(db, p, service.load(db, p, key), form)
    return RedirectResponse(url(record.id), 303)
