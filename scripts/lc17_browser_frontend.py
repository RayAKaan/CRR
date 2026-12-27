"""LC17 - Browser integration test for the supplied CRR frontend.

Public preview (self-contained synthetic) + authenticated Workspace bound to the
real Value Scan backend. Captures screenshots and a demonstration video.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, "src")
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
KEY2 = os.environ.get("CRR_API_KEY_2", "")
SHOTS = "H:/CRR/docs/launch/screenshots/frontend"
VIDEO = "H:/CRR/docs/launch/recording"
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(VIDEO, exist_ok=True)

results = []
def check(name, ok, detail=""):
    results.append({"check": name, "passed": bool(ok), "detail": detail})
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))

def do(page, action, timeout=15000):
    page.click(f"[data-do='{action}']", timeout=timeout)
    page.wait_for_timeout(300)

def login(page, key):
    page.goto(f"{BASE}/workspace/login", timeout=30000)
    page.fill("input[name='api_key']", key)
    page.click("button[type='submit']")
    page.wait_for_load_state("domcontentloaded")


def preview(page):
    print("\n--- Public preview (self-contained synthetic) ---")
    page.goto(f"{BASE}/value-scan", timeout=30000)
    page.wait_for_selector(".hero", timeout=15000)
    html = page.content()
    check("preview landing renders", page.locator("h1").count() >= 1)
    check("preview has no tenant key in markup", "crr_demo" not in html and "api_key" not in html)
    check("preview keeps synthetic labels", "Synthetic" in html or "synthetic" in html or "افتراضي" in html)
    page.screenshot(path=f"{SHOTS}/p01-landing.png", full_page=True)

    # Tour opens and has 6 parts
    do(page, "tour")
    check("tour opens", page.locator("dialog[open]").count() == 1)
    check("tour part 1 of 6", "01 / 06" in page.content() or "1 / 06" in page.content())
    for _ in range(5):
        do(page, "next")
    check("tour reaches part 6", "06 / 06" in page.content())
    do(page, "close")
    page.screenshot(path=f"{SHOTS}/p02-after-tour.png", full_page=True)

    # FAQ present
    check("FAQ section present", page.locator("#faq").count() == 1)

    # Example comparison is interactive (freight change flips winner)
    win0 = page.locator("#winner").inner_text() if page.locator("#winner").count() else ""
    page.fill("#fee", "2700")
    page.wait_for_timeout(300)
    win1 = page.locator("#winner").inner_text() if page.locator("#winner").count() else ""
    check("example comparison is interactive", win0 != "" and win1 != "" and win0 != win1, f"{win0!r}->{win1!r}")
    page.screenshot(path=f"{SHOTS}/p03-example.png", full_page=True)

    # Arabic toggle
    do(page, "lang")
    check("Arabic toggles RTL", page.evaluate("document.documentElement.dir") == "rtl")
    page.screenshot(path=f"{SHOTS}/p04-arabic.png", full_page=True)
    do(page, "lang")

    # Workspace button goes to the authenticated route (redirects to login when out)
    page.goto(f"{BASE}/value-scan", timeout=30000)
    page.wait_for_selector(".hero", timeout=15000)
    do(page, "work")
    check("public Workspace button reaches auth boundary", "login" in page.url.lower() or page.locator("input[name='api_key']").count() == 1, page.url)


def workspace(page):
    print("\n--- Authenticated Workspace (server-backed) ---")
    login(page, KEY)
    page.goto(f"{BASE}/workspace/value-scan", timeout=30000)
    page.wait_for_selector(".hero", timeout=15000)
    check("workspace SPA loads authenticated", page.locator("[data-do='work']").count() >= 1)
    check("server mode enabled", page.evaluate("window.CRR_SERVER_MODE") is True)
    page.screenshot(path=f"{SHOTS}/w01-home.png", full_page=True)

    # Saved list from server
    do(page, "work")
    check("workspace saved-scans screen renders", page.locator(".history").count() == 1)
    page.screenshot(path=f"{SHOTS}/w02-saved.png", full_page=True)

    # New scan through the form -> server persists -> results
    do(page, "new")
    page.wait_for_selector("#details", timeout=15000)
    vals = {"t": "20", "base": "700", "direct": "760", "price": "1100",
            "yield": "90", "cap": "20", "sort": "100", "residue": "0", "freight": "1800"}
    for k, v in vals.items():
        page.fill(f"#details input[name='{k}']", v)
    page.screenshot(path=f"{SHOTS}/w03-form.png", full_page=True)
    page.click("#details button[type='submit']")
    page.wait_for_selector("#winner", timeout=15000)
    page.wait_for_timeout(500)
    winner = page.locator("#winner").inner_text()
    check("form submit persists and shows server result", "Sorted" in winner, winner)
    check("results show positive gain", "2,000" in page.locator("#gain").inner_text() or "2000" in page.locator("#gain").inner_text(), page.locator("#gain").inner_text())
    page.screenshot(path=f"{SHOTS}/w04-results.png", full_page=True)

    # Sensitivity via server (freight -> 2700 flips to direct)
    page.fill("#fee", "2700")
    page.wait_for_timeout(1200)
    winner2 = page.locator("#winner").inner_text()
    check("server sensitivity recomputes winner", "Direct" in winner2, winner2)
    page.screenshot(path=f"{SHOTS}/w05-sensitivity.png", full_page=True)

    # Report shows the SAVED snapshot (sorted at 1800, not the 2700 sensitivity)
    do(page, "report")
    page.wait_for_timeout(300)
    paper = page.locator(".paper").inner_text() if page.locator(".paper").count() else ""
    check("report renders saved snapshot", "Sorted" in paper and "2,000" in paper, paper[:80])
    page.screenshot(path=f"{SHOTS}/w06-report.png", full_page=True)

    # Persistence: reload and reopen from history
    do(page, "return")
    page.reload()
    page.wait_for_selector("[data-do='work']", timeout=15000)
    do(page, "work")
    n_hist = page.locator(".history [data-do^='open']").count()
    check("saved scan persists across reload", n_hist >= 1, f"{n_hist} entries")
    if n_hist:
        do(page, "open0")
        page.wait_for_selector("#winner", timeout=15000)
        check("reopened saved scan renders", page.locator("#winner").count() == 1)

    # Arabic on the workspace
    do(page, "lang")
    check("workspace Arabic RTL", page.evaluate("document.documentElement.dir") == "rtl")
    page.screenshot(path=f"{SHOTS}/w07-arabic.png", full_page=True)


def tenant(browser):
    print("\n--- Tenant isolation ---")
    if not KEY2:
        check("tenant isolation SKIPPED (no second key)", True)
        return
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    login(page, KEY2)
    page.goto(f"{BASE}/workspace/value-scan", timeout=30000)
    page.wait_for_selector("[data-do='work']", timeout=15000)
    do(page, "work")
    entries = page.locator(".history [data-do^='open']").count()
    check("org2 sees none of org1's scans", entries == 0, f"{entries} entries")
    page.close()


def responsive(browser):
    print("\n--- Mobile + reduced motion ---")
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.goto(f"{BASE}/value-scan", timeout=30000)
    page.wait_for_selector(".hero", timeout=15000)
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    check("mobile: no horizontal overflow", overflow <= 2, f"overflow {overflow}px")
    page.screenshot(path=f"{SHOTS}/m01-mobile.png", full_page=True)
    ctx.close()

    ctx2 = browser.new_context(reduced_motion="reduce")
    page2 = ctx2.new_page()
    errs = []
    page2.on("pageerror", lambda e: errs.append(str(e)))
    page2.goto(f"{BASE}/value-scan", timeout=30000)
    page2.wait_for_selector(".hero", timeout=15000)
    check("reduced motion: renders without JS error", len(errs) == 0, str(errs[:2]))
    ctx2.close()

    # No unintended external requests from the preview
    ctx3 = browser.new_context()
    page3 = ctx3.new_page()
    external = []
    page3.on("request", lambda r: external.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith("data:") else None)
    page3.goto(f"{BASE}/value-scan", timeout=30000)
    page3.wait_for_selector(".hero", timeout=15000)
    page3.wait_for_timeout(1500)
    check("preview makes no external network requests", len(external) == 0, str(external[:3]))
    ctx3.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        # Demonstration recording of the workspace journey
        vctx = browser.new_context(
            viewport={"width": 1280, "height": 860},
            record_video_dir=VIDEO,
            record_video_size={"width": 1280, "height": 860},
        )
        vpage = vctx.new_page()
        try:
            preview(vpage)
            workspace(vpage)
            tenant(browser)
            responsive(browser)
        finally:
            vctx.close()
            browser.close()
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print(f"\n=== LC17 FRONTEND INTEGRATION: {passed}/{total} PASS ===")
    out = {"base_url": BASE, "results": results, "passed": passed, "total": total}
    open("H:/CRR/frontend_browser_results.json", "w").write(json.dumps(out, indent=2))
    vids = [f for f in os.listdir(VIDEO) if f.endswith(".webm")]
    print("recording:", [f"{VIDEO}/{v}" for v in vids])
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
