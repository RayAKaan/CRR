"""Shared server-rendered workspace navigation. Services still authorize every operation."""

from contextvars import ContextVar
from dataclasses import dataclass
from functools import cache
from html import escape
from importlib.resources import files
from urllib.parse import quote

from fastapi.responses import HTMLResponse
from sqlalchemy import select

from crr.models import Actor, Organization, OutboxEvent
from crr.workspace_run_model import WorkspaceRun

ROOT = "/workspace"
ICONS = {
    "home": "M3 10 12 3l9 7v11h-6v-7H9v7H3Z",
    "box": "m3 7 9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5M12 12v10M8 4.5l9 5",
    "search": "M17 10A7 7 0 1 1 3 10a7 7 0 1 1 14 0Zm-2 5 6 6",
    "network": "M9 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0Zm12 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0"
    "ZM9 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM9 6l6 4M9 18l6-5M6 8v8",
    "paper": "M5 2h10l4 4v16H5ZM14 2v5h5M9 12h6m-6 4h4",
    "arrow": "M4 12h16m-7-7 7 7-7 7",
    "group": "M15 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM3 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2",
    "check": "M4 4h16v16H4ZM8 12l3 3 5-6",
    "chart": "M4 20V9m7 11V4m7 16v-7",
    "layers": "m2 7 10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    "exit": "M10 3H4v18h6m-1-9h12m-5-5 5 5-5 5",
    "menu": "M3 6h18M3 12h18M3 18h18",
    "clock": "M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM12 6v6l4 2",
    "plus": "M12 4v16M4 12h16",
    "sun": "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 1v2m0 18v2M1 12h2m18 0h2M4 4l"
    "2 2m12 12 2 2M4 20l2-2M18 6l2-2",
}


def icon(name):
    return f"""<svg class="symbol {name}" aria-hidden="true" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
    <path d="{ICONS[name]}"/></svg>"""


@cache
def asset(name):
    return files("crr").joinpath(name).read_text("utf-8")


@dataclass(frozen=True)
class View:
    path: str = ROOT
    account: bool = False
    discovery: bool = False
    compare: bool = False
    network: bool = False
    team: bool = False
    reviewer: bool = False
    arabic: bool = False
    theme: str = "auto"
    preview: bool = False


# Only presentation flags travel with a rendering task. No identifiers or credentials.
DEFAULT_VIEW = View()
current = ContextVar("workspace_view", default=DEFAULT_VIEW)


def prepare(request, principal):
    from crr.recipient_api import READ

    state = request.app.state
    org = principal.organization_id
    configured = (
        org
        == getattr(state, "catalogue_development_tenant", None)
        == getattr(state, "verification_development_tenant", None)
    )
    scopes = principal.scopes
    compare = configured and ("admin:*" in scopes or READ <= scopes)
    discovery = compare and bool({"demands:read", "admin:*"} & scopes)
    tier = getattr(state, "network_plans", {}).get(org, "preview")
    from crr import invited

    example = (
        invited.enabled(request)
        and request.url.path == invited.PLANNER
        and request.query_params.get("case") == "road"
    )
    settings = request.query_params if request.url.path == ROOT or example else {}
    theme = settings.get("theme", request.cookies.get("crr_theme", "auto"))
    ar = settings.get("ar", request.cookies.get("crr_language", "0")) == "1"
    view = View(
        request.url.path,
        bool(state.nazmak),
        discovery,
        compare,
        compare and tier in {"preview", "team"},
        compare and tier == "team",
        principal.actor_id in getattr(state, "synthetic_reviewers", ()),
        ar,
        theme if theme in {"light", "dark"} else "auto",
        invited.enabled(request),
    )
    current.set(view)


def goals(view):
    if view.compare:
        yield (
            "paths",
            "box",
            "I have a resource",
            "لديّ مورد",
            "Find potential uses for a material.",
            "اكتشف استخدامات محتملة لمادة لديك.",
        )
        yield (
            "market",
            "search",
            "I need an input",
            "أحتاج إلى مادة",
            "Find materials that fit your needs.",
            "ابحث عن مواد تناسب احتياجاتك.",
        )
    else:
        yield (
            "enter",
            "plus",
            "Add a material",
            "إضافة مادة",
            "Describe a sample batch or a need.",
            "أضف دفعة تجريبية أو احتياجًا.",
        )
        yield (
            "datasets",
            "layers",
            "Try sample data",
            "تجربة بيانات نموذجية",
            "Open a prepared industrial example.",
            "استكشف مثالًا صناعيًا جاهزًا.",
        )
    if view.network:
        yield (
            "network",
            "network",
            "Improve my network",
            "تحسين شبكتي",
            "Compare routes and capacity.",
            "قارن المسارات والطاقة المتاحة.",
        )
    else:
        yield (
            "run",
            "chart",
            "Run an assessment",
            "إجراء تقييم",
            "Compare feasible alternatives.",
            "قارن البدائل الممكنة.",
        )


def links(view):
    yield ("", "home", "Overview", "نظرة عامة")
    if view.compare:
        yield ("paths", "box", "Materials", "المواد")
        yield ("market", "search", "Find inputs", "البحث عن مواد")
        if view.discovery:
            yield ("recipients/find", "group", "Find recipients", "البحث عن مستفيدين")
        yield ("recipients", "paper", "Quotes", "العروض")
        yield ("planner", "layers", "Route terms", "شروط المسارات")
    if view.network:
        yield ("network", "network", "Network", "الشبكة")
    if view.team:
        yield ("pilot", "check", "Review outcomes" if view.reviewer else "Outcomes", "النتائج")
    if view.discovery:
        yield ("sources", "layers", "Sources", "المصادر")
    yield ("run", "chart", "Assessments", "التقييمات")
    yield ("sections", "menu", "All tools", "كل الأدوات")


def href(path, ar):
    url = ROOT + ("/" + path if path else "")
    if ar and path in {"", "pilot", "network"}:
        return url + "?ar=1"
    if ar and path == "sections":
        return url + "?lang=ar"
    return url


# Advisory only. No form contents leave the page, persist in browser storage
# or get replayed on reconnect. Normal navigation works without JavaScript.
OFFLINE_GUARD = """(() => {
 const note = document.createElement("p");
 note.className = "connection";
 note.tabIndex = -1;
 note.setAttribute("role","alert");
 note.textContent = document.documentElement.lang === "ar"
  ? "انقطع الاتصال. أبقِ الصفحة مفتوحة ثم أعد المحاولة بعد عودة الاتصال."
  : "You’re offline. Keep this page open and try again when connected.";
 document.addEventListener("submit", event => {
   const form = event.target;
   if (form.method !== "post" || !form.closest("main") || event.defaultPrevented) return;
   if (navigator.onLine !== false) {
     if (form.hasAttribute("aria-busy")) return event.preventDefault();
     form.setAttribute("aria-busy","true");
     setTimeout(() => form.removeAttribute("aria-busy"),15000);
     return;
   }
   event.preventDefault();
   (event.submitter || form).before(note);
   note.focus();
 });
 window.addEventListener("pageshow", () => document.querySelectorAll('form[aria-busy]').forEach(
   form => form.removeAttribute('aria-busy')));
 window.addEventListener("online", () => note.remove());
})();"""


def guarded_forms(body, headers):
    if current.get().preview and "<form" in body:
        from crr.showcase import script_source

        headers["Content-Security-Policy"] += f"; script-src {script_source(OFFLINE_GUARD)}"
        return body + f"<script>{OFFLINE_GUARD}</script>"
    return body


def mark_invalid(html, field, message):
    """Put the error beside its control even when autofocus scrolls past the heading."""
    name = f'name="{field}"'
    alert = f'<p id="form-error" role="alert">{escape(message)}</p>'
    if not field or name not in html:
        return alert + html
    start = html.rfind("<label", 0, html.index(name))
    if start < 0:
        return alert + html
    flagged = name + ' aria-invalid="true" aria-describedby="form-error" autofocus'
    return html[:start] + alert + html[start:].replace(name, flagged, 1)


def frame(
    title,
    body,
    *,
    ar=False,
    notice="",
    extra="",
    home=False,
    nav_label="",
    main_label="",
    custom_heading=False,
):
    view = current.get()

    def t(en, arabic):
        return arabic if ar else en

    nav = ""
    secondary = ""
    expanded = ""
    for path, key, en, arabic in links(view):
        selected = view.path == href(path, False)
        if custom_heading and view.preview:
            selected = path == "paths"
        marker = ' aria-current="page"' if selected else ""
        link = f'<a href="{href(path, ar)}"{marker}>{icon(key)}{t(en, arabic)}</a>'
        if view.preview and path in {"", "paths", "pilot"}:
            label = {
                "": t("Home", "الرئيسية"),
                "paths": t("Cases", "الحالات"),
                "pilot": t("Reviews", "المراجعات"),
            }[path]
            link = f'<a href="{href(path, ar)}"{marker}>{icon(key)}{label}</a>'
        more = (
            path not in {"", "paths", "network", "pilot"}
            if view.preview
            else path in {"sources", "planner", "sections"}
        )
        if view.preview and path == "market" and view.path in {ROOT + "/paths", ROOT + "/market"}:
            more = False
        if more:
            secondary += link
            if selected:
                expanded = " open"
        else:
            nav += link
    if view.preview and view.compare:
        from crr.invited import case_url

        concrete = t("Concrete case", "حالة الخرسانة")
        secondary += f'<a href="{escape(case_url())}">{icon("layers")}{concrete}</a>'
    nav += toolbox(ar, secondary, expanded)
    profile = ""
    if view.account:
        profile = f"""<a href="/settings?ar={int(ar)}">{icon("group")}{t("Account", "الحساب")}</a>
        <form method="post" action="/logout"><button>{icon("exit")}{t("Sign out", "تسجيل الخروج")}
        </button></form>"""
    else:
        profile = f'<a href="/workspace/logout">{icon("exit")}{t("Sign out", "تسجيل الخروج")}</a>'
    styles = asset("workspace.css")
    if view.preview:
        styles += (
            asset("experience.css") + asset("case.css") + asset("intake.css") + asset("review.css")
        )
    controls = ""
    if home:
        controls = f"""<a href="/workspace?ar={int(not ar)}" lang="{t("ar", "en")}">
        {t("العربية", "English")}</a>
        <details class="appearance"><summary aria-label="{t("Appearance", "المظهر")}">
        {icon("sun")}</summary><div>"""
        for key, en, arabic in [
            ("auto", "System", "تلقائي"),
            ("light", "Light", "فاتح"),
            ("dark", "Dark", "داكن"),
        ]:
            selected = ' aria-current="true"' if view.theme == key else ""
            controls += f'<a href="/workspace?theme={key}"{selected}>{t(en, arabic)}</a>'
        controls += "</div></details>"
    heading = "" if home or custom_heading else f'<h1 dir="auto">{escape(title)}</h1>'
    return f"""<!doctype html><html lang="{t("en", "ar")}" dir="{t("ltr", "rtl")}"
    data-theme="{view.theme}"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{escape(title)} · CRR by Nazmak</title>
    <style>{styles}</style></head><body>
    <a class="skip" href="#main">{t("Skip to content", "انتقل إلى المحتوى")}</a>
    <div class="desk">
    <input type="checkbox" id="rail" aria-controls="navigation"
    aria-label="{t("Toggle navigation", "تبديل القائمة")}">
    <aside id="navigation">
    <a class="brand" href="{href("", ar)}" dir="ltr">
    <svg viewBox="0 0 42 36" fill="none" aria-hidden="true">
    <path d="M2 26 18 10h20M2 16 16 2h13M12 34l16-16h12" stroke="#c74717" stroke-width="5"/>
    </svg>CRR <small>by Nazmak</small></a>
    <nav aria-label="{escape(nav_label or t("Workspace", "مساحة العمل"))}">{nav}</nav>
    <div class="profile">{profile}</div></aside>
    <div class="surface"><header class="bar">
    <label for="rail">{icon("menu")}<span>{t("Menu", "القائمة")}</span></label>
    <details class="notice"><summary>{t("Synthetic demo", "عرض تجريبي")}</summary>
    <p>{
        escape(
            notice
            or t(
                "Sample data only. Review required. No dispatch.",
                "بيانات تجريبية فقط. تتطلب المراجعة ولا تسمح بالتنفيذ.",
            )
        )
    }</p>
    </details>{controls}</header>
    <main id="main" tabindex="-1" aria-label="{escape(main_label or title)}">
    {extra}{heading}{body}</main></div></div></body></html>"""


def toolbox(ar, secondary, expanded):
    entries = [
        ("datasets", "Sample datasets", "بيانات نموذجية"),
        ("enter", "Enter synthetic data", "إدخال بيانات تجريبية"),
        ("coordination", "Coordination", "التنسيق"),
        ("knowledge", "Knowledge", "المعرفة"),
        ("qualifications", "Qualifications", "المؤهلات"),
    ]
    label = "أدوات إضافية" if ar else "More tools"
    items = "".join(
        f'<a href="/workspace/{key}">{arabic if ar else en}</a>' for key, en, arabic in entries
    )
    return f"""<details class="more"{expanded}><summary>{label}</summary>
        {secondary}{items}</details>"""


def overview(request, db, principal, inventory, banner, page, more):
    from crr import network_api

    view = current.get()
    ar = view.arabic

    def t(en, arabic):
        return arabic if ar else en

    org = db.get(Organization, principal.organization_id)
    actor = db.get(Actor, principal.actor_id)
    title = t("Your workspace", "مساحة عملك")
    heading = t("What would you like to do?", "ماذا ترغب أن تفعل؟")
    intro = t(
        "Explore uses for industrial materials, compare options and review results.",
        "استكشف استخدامات المواد الصناعية وقارن الخيارات وراجع النتائج.",
    )
    if view.reviewer:
        intro = t(
            "Review submitted outcomes and check the evidence behind each decision.",
            "راجع النتائج المقدمة والأدلة التي تدعم كل قرار.",
        )
    cards = ""
    for path, key, en, arabic, desc, translation in goals(view):
        cards += f"""<a class="choice" href="{href(path, ar)}">
        <span class="tile">{icon(key)}</span>{icon("arrow")}
        <strong>{t(en, arabic)}</strong><span>{t(desc, translation)}</span></a>"""
    rows = ""
    priority = ""
    from crr import intake_workspace as intake

    if intake.allowed(principal):
        rows += "".join(map(intake.link, intake.service.recent(db, principal)))
    if view.team:
        if view.reviewer:
            rows += f"""<a href="{href("pilot", ar)}">{icon("check")}
            {
                t("Open reviews", "فتح المراجعات")
                if view.preview
                else t("Review pilot records", "مراجعة التجارب")
            }{icon("arrow")}</a>"""
        refs = network_api.listing(request, db, principal)["active"][:3]
        if refs:
            watches = db.scalars(
                select(OutboxEvent)
                .where(
                    OutboxEvent.organization_id == principal.organization_id,
                    OutboxEvent.actor_id == principal.actor_id,
                    OutboxEvent.aggregate_type == network_api.WATCH,
                    OutboxEvent.aggregate_id.in_(refs),
                )
                .order_by(OutboxEvent.occurred_at.desc(), OutboxEvent.id)
            )
            for watch in watches:
                if view.preview:
                    from crr.network_planning import Network, alerts
                    from crr.version_workspace import version

                    try:
                        check = network_api.compute(
                            request, db, principal, Network.model_validate(watch.payload["inputs"])
                        )
                    except (LookupError, ValueError):
                        check = None
                    changes = alerts(watch.payload["baseline"], check)
                    key = quote(watch.aggregate_id, safe="")
                    title_link = version(t, watch)
                    if not priority and any(
                        code in changes
                        for code in ("PLAN_CHANGED", "PROFILE_UNAVAILABLE", "VALUE_DOWN")
                    ):
                        caption = t("A saved allocation needs review", "خطة محفوظة تتطلب المراجعة")
                        priority = f'<p class="flow"><a href="/workspace/network?ar={
                            int(ar)
                        }&amp;ref={key}">{caption} · {title_link}</a></p>'
                    rows += f'<a href="/workspace/network?ar={int(ar)}&amp;ref={key}">{
                        icon("network")
                    }<span>{title_link}</span>{icon("arrow")}</a>'
                    continue
                ref = quote(watch.aggregate_id, safe="")
                amount = escape(watch.payload["baseline"]["downside_sar"])
                label = t("Original plan estimate", "التقدير الأولي للخطة")
                date = watch.occurred_at.date().isoformat()
                rows += f"""<a href="/workspace/network?ar={int(ar)}&amp;ref={ref}">
                {icon("network")}<span>{label} · <bdi>{amount} SAR</bdi></span>
                <time>{date}</time>{icon("arrow")}</a>"""
    runs = db.execute(
        select(WorkspaceRun.id, WorkspaceRun.subject_id, WorkspaceRun.created_at)
        .where(
            WorkspaceRun.organization_id == principal.organization_id,
            WorkspaceRun.created_by == principal.actor_id,
        )
        .order_by(WorkspaceRun.created_at.desc(), WorkspaceRun.id)
        .limit(3)
    )
    for run_id, subject, created in runs:
        rows += f"""<a href="/workspace/runs/{quote(run_id, safe="")}">{icon("paper")}
        <bdi>{escape(subject)}</bdi><time>{created.date().isoformat()}</time>{icon("arrow")}</a>"""
    returning = bool(rows)
    if not rows and not view.preview:
        sample = "paths?demo=1&amp;guided=1" if view.compare else "datasets"
        note = (
            t(
                "Your saved assessments and watched plans will appear here.",
                "ستظهر هنا تقييماتك المحفوظة وخططك قيد المتابعة.",
            )
            if view.team
            else t("Your saved assessments will appear here.", "ستظهر هنا تقييماتك المحفوظة.")
        )
        rows = f"""<div class="empty">{icon("clock")}<span>{note}</span>
        <a href="/workspace/{sample}">{t("Try an example", "جرّب مثالًا")}</a></div>"""
    tables = ""
    for content, caption, headers in zip(
        inventory,
        [
            t("Materials", "المواد"),
            t("Active demand", "الطلبات النشطة"),
            t("Processing capabilities", "قدرات المعالجة"),
        ],
        [
            t("Reference|State|Quantity|Source", "المرجع|الحالة|الكمية|المصدر"),
            t("Reference|Required state|Target", "المرجع|الحالة المطلوبة|الهدف"),
            t("Reference|Output", "المرجع|المخرجات"),
        ],
        strict=True,
    ):
        cells = "".join(f'<th scope="col">{label}</th>' for label in headers.split("|"))
        tables += f"<h3>{caption}</h3>"
        if content:
            tables += f"<table><thead><tr>{cells}</tr></thead><tbody>{content}</tbody></table>"
        else:
            tables += t("No records yet.", "لا توجد سجلات بعد.")
    pager = ""
    if page > 1:
        pager += f'<a href="?records={page - 1}#records">{t("Previous", "السابق")}</a>'
    if more:
        pager += f'<a href="?records={page + 1}#records">{t("Next", "التالي")}</a>'
    opened = " open" if "records" in request.query_params else ""
    heading_records = t("Organization records", "سجلات المؤسسة")
    inventory = f"""<details id="records" class="records"{opened}><summary>{heading_records}
    </summary><bdi>{escape(org.id)}</bdi>{tables}<div class="toolset">{pager}</div></details>"""
    if ar:
        banner = "بيانات تجريبية فقط. النتائج ليست عروض أسعار ولا تسمح بالتنفيذ أو الدفع."
    body = f"""<div class="panorama">{asset("horizon.svg")}<div class="welcome">
    <div class="org"><bdi>{escape(org.name)}</bdi> · <bdi>{escape(actor.name)}</bdi></div>
    <h1>{title}</h1><p>{intro}</p></div></div>
    <h2 class="subtitle">{heading}</h2><div class="choices">{cards}</div>
    <h2 class="subtitle">{t("Your work", "أعمالك")}</h2><div class="work">{rows}</div>
    {inventory}"""
    if view.preview:
        from crr.invited import case_url

        title = t("Home", "الرئيسية")
        start = t("Explore the concrete case", "استكشف حالة الخرسانة")
        headline = t("Could rubble replace new stone?", "هل يحل الركام محل الحجر الجديد؟")
        lead = t(
            "See what both sides could gain, then change the delivery terms.",
            "راجع المكسب المحتمل للطرفين ثم غيّر شروط التوصيل.",
        )
        link = escape(case_url())
        if view.reviewer and view.team:
            headline = t("Review the evidence", "راجع الأدلة")
            lead = t(
                "Check the reported result against the plan before recording a decision.",
                "قارن النتيجة المبلّغ عنها بالخطة قبل تسجيل قرار.",
            )
            start = t("Open reviews", "فتح المراجعات")
            link = href("pilot", ar)
        tag = "h2" if returning else "h1"
        welcome = (
            f"""<div class="panorama"><div class="welcome">
            <div class="org"><bdi>{escape(org.name)}</bdi> · <bdi>{escape(actor.name)}</bdi></div>
            <{tag}>{headline}</{tag}><p>{lead}</p>
            <a class="action" href="{link}">{start}{icon("arrow")}</a></div>
            {asset("horizon.svg")}</div>"""
            if view.compare
            else ""
        )
        recent = (
            f"""<h2 class="subtitle">{t("Continue work", "متابعة العمل")}</h2>
        <div class="work">{rows}</div>"""
            if returning
            else ""
        )
        if request.query_params.get("welcome") == "1":
            role = t("Reviewer", "مراجع") if view.reviewer else t("Operator", "مشغّل")
            greeting = t("Welcome to CRR", "مرحبًا بك في CRR")
            priority = (
                f'<section class="flow"><h2>{greeting}</h2>'
                f"<p><bdi>{escape(org.name)}</bdi> · {role}</p></section>" + priority
            )
        page_title = f"<h1>{title}</h1>" if returning or not view.compare else ""
        heading = t("Start a case", "بدء حالة")
        body = (
            page_title
            + priority
            + recent
            + ("" if returning else welcome)
            + f'<h2 class="subtitle">{heading}</h2><div class="choices">{cards}</div>'
            + inventory
        )
    response = HTMLResponse(
        frame(title, body, ar=ar, notice=banner, home=True),
        headers={
            "Cache-Control": "no-store",
            "Referrer-Policy": "same-origin",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        },
    )
    for key, value, cookie in [
        ("theme", view.theme, "crr_theme"),
        ("ar", str(int(ar)), "crr_language"),
    ]:
        if key in request.query_params:
            if view.preview and key == "ar":
                from crr.accounts import remember_language

                remember_language(response, ar, shared=True, max_age=31536000)
                continue
            response.set_cookie(
                cookie,
                value,
                httponly=True,
                secure=request.url.scheme == "https",
                samesite="lax",
                max_age=31536000,
                path="/workspace",
            )
    return response
