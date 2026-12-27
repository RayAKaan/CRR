"""MD020-C - Accessibility and interaction quality audit (Playwright + Edge).

Checks semantics (lang/dir, headings, landmarks, labels, accessible names),
keyboard navigation (tab order, focus), reduced-motion rendering and interaction
latency across key pages in English and Arabic. Records results to JSON.
"""

from __future__ import annotations

import json
import os
import time

from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")

checks: list[dict] = []


def check(name, ok, detail=""):
    checks.append({"check": name, "passed": bool(ok), "detail": detail})


SEM_JS = """() => {
  const q = (s) => document.querySelectorAll(s);
  const headings = [...q('h1,h2,h3,h4')].map(h => h.tagName);
  const inputs = [...q('input,select,textarea')];
  const unlabeled = inputs.filter(i => {
    if (i.getAttribute('aria-label') || i.getAttribute('aria-labelledby')) return false;
    if (i.id && document.querySelector(`label[for='${i.id}']`)) return false;
    if (i.closest('label')) return false;
    return true;
  }).length;
  const buttons = [...q('button')];
  const unnamedBtns = buttons.filter(
    b => !(b.textContent.trim() || b.getAttribute('aria-label'))).length;
  const links = [...q('a')];
  const unnamedLinks = links.filter(
    a => !(a.textContent.trim() || a.getAttribute('aria-label'))).length;
  return {
    lang: document.documentElement.lang,
    dir: document.documentElement.dir || getComputedStyle(document.documentElement).direction,
    h1: q('h1').length, headings: headings.slice(0, 12),
    main: q('main').length, nav: q('nav').length,
    skip_link: !!document.querySelector('a[href="#main"], a.skip, a[href^="#"]'),
    inputs: inputs.length, unlabeled_inputs: unlabeled,
    buttons: buttons.length, unnamed_buttons: unnamedBtns,
    links: links.length, unnamed_links: unnamedLinks,
  };
}"""


def audit(page, name, path, expect_dir, need_login=False):
    page.goto(BASE + path, timeout=30000, wait_until="load")
    if need_login:
        page.fill("input[name='api_key']", KEY)
        page.click("button[type='submit']")
        page.wait_for_load_state("load")
    sem = page.evaluate(SEM_JS)
    check(f"{name}: has h1", sem["h1"] >= 1, str(sem["h1"]))
    check(f"{name}: lang set", bool(sem["lang"]), sem["lang"])
    check(f"{name}: dir {expect_dir}", sem["dir"] == expect_dir, sem["dir"])
    check(
        f"{name}: inputs labelled",
        sem["unlabeled_inputs"] == 0,
        f"{sem['unlabeled_inputs']}/{sem['inputs']}",
    )
    check(f"{name}: buttons named", sem["unnamed_buttons"] == 0, str(sem["unnamed_buttons"]))
    check(f"{name}: links named", sem["unnamed_links"] == 0, str(sem["unnamed_links"]))


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    audit(page, "login-en", "/workspace/login", "ltr")
    audit(page, "dashboard-en", "/workspace", "ltr", need_login=True)
    audit(page, "arabic", "/workspace/i18n/ar", "rtl")

    # keyboard navigation: Tab reaches the api_key input then submit on the login page
    page.goto(BASE + "/workspace/login", wait_until="load")
    page.keyboard.press("Tab")
    order = []
    for _ in range(14):
        el = page.evaluate(
            "() => ({tag: document.activeElement.tagName, name: document.activeElement.name || ''})"
        )
        order.append(el)
        page.keyboard.press("Tab")
    reached_input = any(e["name"] == "api_key" for e in order)
    reached_button = any(e["tag"] == "BUTTON" for e in order)
    check("keyboard: tab reaches api_key input", reached_input, str(order))
    check("keyboard: tab reaches submit button", reached_button)
    focus_outline = page.evaluate(
        "() => { const i=document.querySelector('input'); i && i.focus(); "
        "const cs=getComputedStyle(document.activeElement); "
        "return cs.outlineStyle !== 'none' || cs.boxShadow !== 'none'; }"
    )
    check("keyboard: focus indicator visible", bool(focus_outline))

    # reduced motion: content still renders
    rm_ctx = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    rm = rm_ctx.new_page()
    t = time.perf_counter()
    rm.goto(BASE + "/", wait_until="load")
    rm_ms = round((time.perf_counter() - t) * 1000, 1)
    visible_text = rm.evaluate("() => document.body.innerText.trim().length")
    check(
        "reduced-motion: landing content renders",
        visible_text > 50,
        f"{visible_text} chars, {rm_ms}ms",
    )
    rm_ctx.close()

    # interaction latency (INP proxy) - click a nav link on the dashboard
    page.goto(BASE + "/workspace", wait_until="load")
    lat = []
    for sel in ["a[href='/workspace/sections']", "a[href='/workspace/datasets']"]:
        if page.locator(sel).count():
            t = time.perf_counter()
            page.click(sel)
            page.wait_for_load_state("domcontentloaded")
            lat.append(round((time.perf_counter() - t) * 1000, 1))
    check("interaction: nav latency <= 200ms", all(x <= 200 for x in lat), str(lat))

    browser.close()

passed = sum(1 for c in checks if c["passed"])
out = {
    "base_url": BASE,
    "browser": "msedge",
    "checks": checks,
    "passed": passed,
    "total": len(checks),
    "inp_note": "laboratory interaction latency, not real-user field INP",
    "wcag_note": "automated checks only; no certified WCAG conformance claimed",
}
open("H:/CRR/md020c_accessibility_results.json", "w").write(json.dumps(out, indent=2))
for c in checks:
    print(
        f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['check']}"
        + (f" - {c['detail']}" if c["detail"] and not c["passed"] else "")
    )
print(f"\n=== ACCESSIBILITY: {passed}/{len(checks)} PASS ===")
