"""MD020C item 4 - Frontend performance, accessibility, mobile and Arabic RTL.

Measures LCP, CLS, horizontal overflow, console/page errors and DOM size across
desktop and mobile viewports, English and Arabic, against the running app.
INP is approximated by a scripted click interaction where the page has controls.
"""

from __future__ import annotations

import json
import os

from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")

MEASURE_JS = """
() => new Promise((resolve) => {
  let lcp = 0, cls = 0;
  try {
    new PerformanceObserver((l) => { for (const e of l.getEntries()) lcp = e.startTime; })
      .observe({type: 'largest-contentful-paint', buffered: true});
    new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; })
      .observe({type: 'layout-shift', buffered: true});
  } catch (e) {}
  setTimeout(() => {
    const doc = document.documentElement;
    resolve({
      lcp_ms: Math.round(lcp),
      cls: Math.round(cls * 1000) / 1000,
      h_overflow: Math.max(0, doc.scrollWidth - doc.clientWidth),
      dom_nodes: document.getElementsByTagName('*').length,
      dom_content_loaded_ms: Math.round(performance.timing.domContentLoadedEventEnd - performance.timing.navigationStart),
      load_ms: Math.round(performance.timing.loadEventEnd - performance.timing.navigationStart),
      lang: doc.lang, dir: doc.dir || getComputedStyle(doc).direction,
    });
  }, 1200);
})
"""

results = []
console_errors = []

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)

    def visit(name, path, viewport, locale_note, need_login=False):
        ctx = browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]}, locale=locale_note
        )
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        r = page.goto(BASE + path, timeout=30000, wait_until="load")
        if need_login:
            page.fill("input[name='api_key']", KEY)
            page.click("button[type='submit']")
            page.wait_for_load_state("load")
        data = page.evaluate(MEASURE_JS)
        # interaction probe: click the first button if present (INP proxy)
        buttons = page.locator("button").count()
        click_ms = None
        visible = page.locator("button:visible").count()
        if visible:
            import time

            t = time.perf_counter()
            try:
                page.locator("button:visible").first.click(timeout=3000)
                click_ms = round((time.perf_counter() - t) * 1000, 1)
            except Exception:
                click_ms = None
        entry = {
            "journey": name,
            "path": path,
            "viewport": f"{viewport[0]}x{viewport[1]}",
            "locale": locale_note,
            "status": r.status if r else None,
            "console_errors": errs[:5],
            "buttons": buttons,
            "click_ms": click_ms,
            **data,
        }
        results.append(entry)
        console_errors.extend(errs)
        ctx.close()

    for vp, label in (((1280, 800), "desktop"), ((390, 844), "mobile")):
        visit(f"landing-{label}", "/", vp, "en-US")
        visit(f"login-{label}", "/workspace/login", vp, "en-US")
        visit(f"dashboard-{label}", "/workspace", vp, "en-US", need_login=True)
        visit(f"run-{label}", "/workspace/run", vp, "en-US")
        visit(f"arabic-{label}", "/workspace/i18n/ar", vp, "ar-SA")
    browser.close()

summary = {
    "base_url": BASE,
    "measurements": results,
    "console_error_total": len(console_errors),
    "lcp_max_ms": max(r["lcp_ms"] for r in results),
    "cls_max": max(r["cls"] for r in results),
    "h_overflow_max": max(r["h_overflow"] for r in results),
    "lcp_target_met": all(r["lcp_ms"] <= 2500 for r in results),
    "cls_target_met": all(r["cls"] <= 0.1 for r in results),
    "overflow_target_met": all(r["h_overflow"] == 0 for r in results),
    "console_target_met": len(console_errors) == 0,
    "inp_note": "INP approximated by click latency; not a formal field INP measurement",
}
open("H:/CRR/md020c_frontend_performance.json", "w").write(json.dumps(summary, indent=2))
for r in results:
    print(
        f"  {r['journey']:16s} status={r['status']} lcp={r['lcp_ms']:5d}ms cls={r['cls']:.3f} "
        f"overflow={r['h_overflow']} dom={r['dom_nodes']} err={len(r['console_errors'])}"
    )
print(
    f"\nLCP<=2.5s: {summary['lcp_target_met']}  CLS<=0.1: {summary['cls_target_met']}  "
    f"overflow=0: {summary['overflow_target_met']}  console clean: {summary['console_target_met']}"
)
