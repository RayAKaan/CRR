"""MD018 G09 — Workspace i18n (Arabic/English) and accessibility support.

- A small, explicit translation catalogue for both locales (en, ar). Unknown
  keys fail closed to the key itself — never an empty or mixed string.
- RTL layout for Arabic: dir="rtl" on <html>, mirrored navigation order is
  handled by the browser via dir; explicit logical CSS properties are used.
- Accessibility: every page carries lang, dir, a skip-to-content link, a
  <main id="main"> landmark, nav with aria-label, tables with <caption> and
  scope="col" headers, forms with <label for>, and status colors are never the
  only signal (text always accompanies color).
- Role-specific navigation: the nav shows only links the principal's role may
  use; unauthorized links are never rendered (fail-closed), not just hidden.
"""

from __future__ import annotations

from typing import Any

LOCALES = ("en", "ar")
DEFAULT_LOCALE = "en"

# Translation catalogue. Keys are stable identifiers; values are per-locale.
CATALOGUE: dict[str, dict[str, str]] = {
    "app.name": {"en": "CRR Workspace", "ar": "مساحة عمل CRR"},
    "app.banner": {
        "en": "SYNTHETIC DEMO — not for production use",
        "ar": "عرض توضيحي اصطناعي — غير مخصص للإنتاج",
    },
    "nav.dashboard": {"en": "Dashboard", "ar": "لوحة المتابعة"},
    "nav.datasets": {"en": "Datasets", "ar": "مجموعات البيانات"},
    "nav.enter": {"en": "Enter synthetic data", "ar": "إدخال بيانات اصطناعية"},
    "nav.run": {"en": "Run assessment", "ar": "تشغيل التقييم"},
    "nav.coordination": {"en": "Coordination", "ar": "التنسيق"},
    "nav.knowledge": {"en": "Knowledge", "ar": "المعرفة"},
    "nav.qualifications": {"en": "Qualifications", "ar": "المؤهلات"},
    "nav.signout": {"en": "Sign out", "ar": "تسجيل الخروج"},
    "nav.genesis": {"en": "Genesis discovery", "ar": "اكتشاف Genesis"},
    "a11y.skip": {"en": "Skip to main content", "ar": "تخطَّ إلى المحتوى الرئيسي"},
    "a11y.main": {"en": "Main content", "ar": "المحتوى الرئيسي"},
    "a11y.nav": {"en": "Workspace navigation", "ar": "تنقل مساحة العمل"},
    "role.viewer": {"en": "Viewer", "ar": "عارض"},
    "role.analyst": {"en": "Analyst", "ar": "محلل"},
    "role.admin": {"en": "Administrator", "ar": "مدير"},
    "workspace.login.title": {"en": "Sign in", "ar": "تسجيل الدخول"},
    "workspace.login.hint": {
        "en": "Use a demo API key for this disposable synthetic environment.",
        "ar": "استخدم مفتاح API تجريبي لهذه البيئة الاصطناعية القابلة للتخلص منها.",
    },
    "workspace.login.key": {"en": "API key", "ar": "مفتاح API"},
    "workspace.login.submit": {"en": "Sign in", "ar": "دخول"},
    "workspace.dashboard.title": {"en": "Dashboard", "ar": "لوحة المتابعة"},
    "common.none": {"en": "none yet", "ar": "لا يوجد بعد"},
}

# Role-specific navigation: which nav keys each role may see. Viewer sees the
# smallest set; links outside the role's set are never rendered.
ROLE_NAV: dict[str, tuple[str, ...]] = {
    "VIEWER": ("nav.dashboard", "nav.datasets", "nav.knowledge", "nav.signout"),
    "ANALYST": (
        "nav.dashboard",
        "nav.datasets",
        "nav.enter",
        "nav.run",
        "nav.coordination",
        "nav.knowledge",
        "nav.qualifications",
        "nav.signout",
    ),
    "ORG_ADMIN": (
        "nav.dashboard",
        "nav.datasets",
        "nav.enter",
        "nav.run",
        "nav.coordination",
        "nav.knowledge",
        "nav.qualifications",
        "nav.genesis",
        "nav.signout",
    ),
}

ROLE_LABEL_KEY = {"VIEWER": "role.viewer", "ANALYST": "role.analyst", "ORG_ADMIN": "role.admin"}


def normalize_locale(value: Any) -> str:
    """Accept 'en', 'ar', 'en-US', 'ar-SA', ... -> canonical 'en'/'ar'; default en."""
    if not value:
        return DEFAULT_LOCALE
    tag = str(value).strip().lower().split("-")[0].split("_")[0]
    return tag if tag in LOCALES else DEFAULT_LOCALE


def translate(key: str, locale: str = DEFAULT_LOCALE) -> str:
    """Translate a key; unknown keys fail closed to the key itself (visible, not empty)."""
    loc = normalize_locale(locale)
    entry = CATALOGUE.get(key)
    if entry is None:
        return key
    return entry.get(loc, entry[DEFAULT_LOCALE])


def direction(locale: str) -> str:
    return "rtl" if normalize_locale(locale) == "ar" else "ltr"


def role_for_scopes(scopes: Any) -> str:
    """Map principal scopes to a workspace role (fail-closed to VIEWER)."""
    scopes = set(scopes or [])
    if "admin:*" in scopes:
        return "ORG_ADMIN"
    if "assessments:compute" in scopes or "genesis:write" in scopes:
        return "ANALYST"
    return "VIEWER"


def nav_links_for_role(role: str, locale: str = DEFAULT_LOCALE) -> list[tuple[str, str, str]]:
    """Renderable nav links for a role: (key, href, label). Unauthorized links
    are absent from the list entirely (fail-closed)."""
    hrefs = {
        "nav.dashboard": "/workspace",
        "nav.datasets": "/workspace/datasets",
        "nav.enter": "/workspace/enter",
        "nav.run": "/workspace/run",
        "nav.coordination": "/workspace/coordination",
        "nav.knowledge": "/workspace/knowledge",
        "nav.qualifications": "/workspace/qualifications",
        "nav.genesis": "/v1/genesis/sessions",
        "nav.signout": "/workspace/logout",
    }
    return [(k, hrefs[k], translate(k, locale)) for k in ROLE_NAV.get(role, ROLE_NAV["VIEWER"])]


def page_shell(
    *,
    title_key: str,
    body: str,
    locale: str = DEFAULT_LOCALE,
    role: str = "VIEWER",
    status_code: int = 200,
) -> str:
    """Accessible, localized HTML shell: lang+dir, skip link, landmarks,
    aria-labeled nav, role-filtered links, banner. Inline CSS only (the
    in-app preview sandbox has no network)."""
    from html import escape

    loc = normalize_locale(locale)
    dir_ = direction(loc)
    links = nav_links_for_role(role, loc)
    nav_html = "".join(f'<a href="{escape(href)}">{escape(label)}</a>' for _, href, label in links)
    return f"""<!doctype html>
<html lang="{loc}" dir="{dir_}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(translate("app.name", loc))} — {escape(translate(title_key, loc))}</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 0; background: #f6f7f9; color: #1c2330; }}
 .banner {{ background: #7a1f1f; color: #fff; padding: 8px 16px; font-weight: 600; }}
 .skip {{ position: absolute; inset-inline-start: -9999px; }}
    allowed = ROLE_NAV.get(role, ROLE_NAV["VIEWER"])
    return [(k, hrefs[k], translate(k, locale)) for k in allowed]
 nav {{ background: #1c2330; padding: 8px 16px; }}
 nav a {{ color: #cfe3ff; margin-inline-end: 14px; text-decoration: none; }}
 main {{ padding: 16px 24px; max-width: 1100px; }}
 table {{ border-collapse: collapse; background: #fff; margin: 8px 0; }}
 caption {{ text-align: start; font-weight: 600; padding: 4px 0; }}
 th, td {{ border: 1px solid #d4d9e0; padding: 4px 8px; font-size: 13px; text-align: start; }}
 th {{ background: #eceff3; }}
 .card {{ background: #fff; border: 1px solid #d4d9e0; border-radius: 6px;
  padding: 12px 16px; margin: 10px 0; }}
 .feasible {{ color: #146c2e; font-weight: 600; }}
 .infeasible {{ color: #a12020; font-weight: 600; }}
 .unknown {{ color: #8a6100; font-weight: 600; }}
 .muted {{ color: #5b6472; font-size: 12px; }}
 form label {{ display: block; margin: 6px 0 2px; font-size: 13px; }}
 input, select {{ padding: 3px 6px; font-size: 13px; }}
 button {{ padding: 5px 12px; margin-top: 8px; }}
 pre {{ background: #eceff3; padding: 8px; overflow-x: auto; font-size: 12px; }}
</style></head><body>
<div class="banner">{escape(translate("app.banner", loc))}</div>
<a class="skip" href="#main">{escape(translate("a11y.skip", loc))}</a>
<nav aria-label="{escape(translate("a11y.nav", loc))}">{nav_html}</nav>
<main id="main" aria-label="{escape(translate("a11y.main", loc))}">
<h1>{escape(translate(title_key, loc))}</h1>{body}</main></body></html>"""
