import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    # 404 resource on landing
    pg = b.new_page()
    bad = []
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(BASE + "/", wait_until="load")
    print("LANDING FAILED:", bad)
    # overflowing elements on mobile dashboard
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    m = ctx.new_page()
    m.goto(BASE + "/workspace/login", wait_until="load")
    m.fill("input[name='api_key']", "crr_demo_synthetic_only")
    m.click("button[type='submit']")
    m.wait_for_load_state("load")
    wide = m.evaluate("""() => {
        const vw = document.documentElement.clientWidth; const out = [];
        document.querySelectorAll('*').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.right > vw + 1) out.push({tag: el.tagName, cls: el.className, w: Math.round(r.width), right: Math.round(r.right)});
        });
        return out.slice(0, 8);
    }""")
    print("OVERFLOWING (mobile dashboard):", wide)
    b.close()
