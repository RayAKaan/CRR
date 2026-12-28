"""Build and verify the self-contained CRR by Nazmak public demonstration."""

import argparse
import re
from pathlib import Path

from crr.showcase import render, script_source


def information(kind, ar):
    title, text = {
        "privacy": (
            ("Privacy in this demo", "الخصوصية في هذا العرض"),
            (
                "This demonstration runs in your browser. Your selections stay on the page. "
                "The demo asks for no files, email, credentials or industrial records. "
                "It sets no cookies and includes no analytics. The hosting service receives "
                "web requests and may log your IP address, browser and requested page. "
                "This notice covers the public demonstration only.",
                "يعمل العرض في متصفحك وتبقى اختياراتك في الصفحة. لا يطلب ملفات أو بريداً "
                "أو بيانات دخول أو سجلات صناعية، ولا يضع ملفات تعريف ارتباط أو يستخدم "
                "أدوات تحليل. قد تسجل خدمة الاستضافة عنوان الشبكة ومتصفحك والصفحة "
                "المطلوبة. يقتصر هذا الإشعار على العرض العام.",
            ),
        ),
        "terms": (
            ("About the figures", "حول الأرقام"),
            (
                "Explore a fictional industrial network. CRR compares routes under the "
                "assumptions shown. Figures are estimates for the example, not quotes or "
                "verified savings. No buyer, approval, payment or shipment is arranged. "
                "A real decision requires independent checks of quality, capacity, "
                "permissions and commercial terms.",
                "استكشف شبكة صناعية افتراضية. يقارن CRR المسارات وفق الافتراضات المعروضة. "
                "الأرقام تقديرات للمثال وليست عروض أسعار أو وفورات مؤكدة. لا يرتب العرض "
                "أي اتفاق أو موافقة أو دفع أو شحن. يتطلب القرار الفعلي مراجعة مستقلة "
                "للجودة والطاقة والتصاريح والشروط التجارية.",
            ),
        ),
        "404": (
            ("Page unavailable", "الصفحة غير متاحة"),
            ("Return to the CRR demonstration.", "ارجع إلى عرض CRR."),
        ),
    }[kind]
    root = "/ar/" if ar else "/"
    toggle = ("/" if ar else "/ar/") + kind + "/" if kind != "404" else "/ar/"
    return f"""<!doctype html>
<html lang="{"ar" if ar else "en"}" dir="{"rtl" if ar else "ltr"}">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title[ar]} · CRR by Nazmak</title>
<style>
body{{margin:0 auto;padding:10vh 6vw;max-width:40rem;color:#10262c;background:#fff8eb;
font:1.16rem/1.65 system-ui,sans-serif}}
nav{{display:flex;justify-content:space-between}}h1{{line-height:1.2;margin-top:12vh}}
a{{color:#07594e;text-underline-offset:.22em}}strong{{color:#a33d19}}
</style>
<nav><strong dir="ltr">CRR by Nazmak</strong>
<a href="{toggle}">{"English" if ar else "العربية"}</a></nav>
<main><h1>{title[ar]}</h1><p>{text[ar]}</p>
<a href="{root}">{"العودة إلى القصة" if ar else "Back to the story"}</a></main></html>
"""


def build():
    pages = {"404.html": information("404", False)}
    for ar in (False, True):
        root = "ar/" if ar else ""
        pages[root + "index.html"] = pages[root + "crr/index.html"] = render(ar, public=True)
        pages[root + "crr/demo/index.html"] = render(ar, public=True, demo=True)
        for kind in ("terms", "privacy"):
            pages[root + kind + "/index.html"] = information(kind, ar)

    scripts = set()
    for html in pages.values():
        if any(
            item in html
            for item in (
                "/workspace",
                "/login",
                "/v1/",
                "/auth/",
                "sb_publishable_",
                "@DATA@",
                "@VIEW@",
                "[[",
            )
        ):
            raise ValueError("Private route or unresolved placeholder in public page")
        scripts.update(re.findall(r"<script>(.*?)</script>", html, re.S))
    if len(scripts) != 1:
        raise ValueError("Expected one shared script")
    source = script_source(scripts.pop())
    policy = (
        f"default-src 'none'; script-src {source}; style-src 'unsafe-inline'; "
        "base-uri 'none'; form-action 'none'; object-src 'none'"
    )
    for key, html in pages.items():
        pages[key] = html.replace(
            '<meta charset="utf-8">',
            '<meta charset="utf-8">'
            f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
            '<meta name="referrer" content="no-referrer">',
        )
    pages["_headers"] = f"""/*
  Content-Security-Policy: {policy}; frame-ancestors 'none'
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Cache-Control: no-cache
"""
    return {key: value.encode("utf8") for key, value in pages.items()}


def package(folder, *, verify=False):
    expected = build()
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
        for name, content in expected.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Expected a release directory")
    actual = set()
    for path in folder.rglob("*"):
        if path.is_symlink() or path.is_junction():
            raise ValueError("Linked files are not allowed")
        if not path.is_dir():
            name = path.relative_to(folder).as_posix()
            if name not in expected or path.read_bytes() != expected[name]:
                raise ValueError("Unexpected or modified release file")
            actual.add(name)
    if actual != set(expected):
        raise ValueError("Incomplete release")
    return len(actual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    print(f"Verified {package(args.folder, verify=args.verify)} static files.")
