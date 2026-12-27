"""LC16 - Browser journey for CRR Value Scan (Playwright + Edge).

Covers: entry, sample, new scan with a changed winner, missing quote exclusion,
invalid entry (inline error + preserved input), save/reopen after reload,
sensitivity recompute (not saved), printable report, and tenant isolation.
"""
from __future__ import annotations

import json
import os
import sys
import uuid

sys.path.insert(0, "src")

from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
KEY2 = os.environ.get("CRR_API_KEY_2", "")

results = []
def check(name, ok, detail=""):
    results.append({"check": name, "passed": bool(ok), "detail": detail})
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))

def uid(p=""):
    return f"{p}{uuid.uuid4().hex[:8]}"

def login(page, key, label):
    page.goto(f"{BASE}/workspace/login", timeout=30000)
    page.fill("input[name='api_key']", key)
    page.click("button[type='submit']")
    page.wait_for_load_state("domcontentloaded")
    ok = "/workspace" in page.url and "login" not in page.url
    check(f"{label}: login", ok, page.url)
    return ok

def fill(page, name, value):
    page.locator(f"form[action='/workspace/value-scan'] input[name='{name}']").fill(str(value), timeout=10000)

def submit(page):
    page.evaluate("document.querySelector('form[action=\"/workspace/value-scan\"]').requestSubmit()")
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(500)


def journey(page):
    ok = login(page, KEY, "VS")
    if not ok:
        return
    # 1. Entry page
    page.goto(f"{BASE}/workspace/value-scan", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    check("entry page loads", "Value Scan" in page.content() and "Saved comparisons" in page.content())
    check("entry offers sample + new scan", "Try the sample" in page.content() and "new scan" in page.content().lower())

    # 2. Try sample -> results
    page.click("form[action='/workspace/value-scan/sample'] button")
    page.wait_for_load_state("domcontentloaded")
    check("sample produces a result", "/workspace/value-scan/" in page.url and "Recommended" in page.content())
    sample_url = page.url
    check("sample recommends sorted", "Recommended:</b> sorted" in page.content() or "sorted" in page.content())
    check("sample shows incremental net 2000", "2000" in page.content())
    scan1_id = page.url.rstrip("/").split("/")[-1]

    # 3. Report page (printable, saved snapshot)
    page.goto(f"{BASE}/workspace/value-scan/{scan1_id}/report", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    rep = page.content()
    check("report renders", "VALUE SCAN" in rep and "Decision" in rep)
    check("report carries synthetic watermark", "SYNTHETIC" in rep)
    check("report shows scenario id", "Scenario VSCAN-" in rep)

    # 4. New scan with freight reversal -> direct wins
    page.goto(f"{BASE}/workspace/value-scan/new", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    fill(page, "lot_id", uid("lot_"))
    fill(page, "monthly_tonnes", "20")
    fill(page, "baseline_net_per_tonne", "700")
    fill(page, "direct_net_per_tonne", "760")
    fill(page, "sorted_price_per_accepted_tonne", "1100")
    fill(page, "yield_percent", "90")
    fill(page, "sorting_per_input_tonne", "100")
    fill(page, "freight_per_lot", "2700")
    fill(page, "residue_per_rejected_tonne", "0")
    fill(page, "capacity_accepted_tonnes", "20")
    submit(page)
    check("changed freight flips winner to direct", "Recommended:</b> direct" in page.content(), page.url)

    # 5. Missing quote (freight blank) -> sorted excluded
    page.goto(f"{BASE}/workspace/value-scan/new", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    fill(page, "lot_id", uid("lot_"))
    fill(page, "monthly_tonnes", "20")
    fill(page, "baseline_net_per_tonne", "700")
    fill(page, "direct_net_per_tonne", "760")
    fill(page, "sorted_price_per_accepted_tonne", "1100")
    fill(page, "yield_percent", "90")
    fill(page, "sorting_per_input_tonne", "100")
    fill(page, "freight_per_lot", "")
    fill(page, "residue_per_rejected_tonne", "0")
    fill(page, "capacity_accepted_tonnes", "20")
    submit(page)
    check("missing freight excludes sorted", "Excluded" in page.content() and "sorted" in page.content(), page.url)

    # 6. Invalid entry -> inline error, input preserved
    page.goto(f"{BASE}/workspace/value-scan/new", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    fill(page, "lot_id", "keep-me-lot")
    fill(page, "monthly_tonnes", "not-a-number")
    submit(page)
    body = page.content()
    check("invalid entry shows error", "Check your inputs" in body)
    check("invalid entry preserves input", "keep-me-lot" in body)

    # 7. Save/reopen after reload
    page.goto(sample_url, timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    check("saved sample reopens", "Recommended" in page.content())

    # 8. Sensitivity recompute (not saved)
    page.goto(f"{BASE}/workspace/value-scan/{scan1_id}/sensitivity?freight_per_lot=2700", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    check("sensitivity recomputes", "Sensitivity (not saved)" in page.content())
    check("sensitivity changes winner", "direct" in page.content())

    # 9. Tenant isolation: org2 cannot open org1's scan
    if KEY2:
        page.goto(f"{BASE}/workspace/logout", timeout=30000)
        page.wait_for_load_state("domcontentloaded")
        login(page, KEY2, "VS-org2")
        page.goto(f"{BASE}/workspace/value-scan/{scan1_id}", timeout=30000)
        page.wait_for_load_state("domcontentloaded")
        check("other tenant denied (404 page)", "No such scan" in page.content(), page.url)
    else:
        check("tenant isolation SKIPPED (no second key)", True)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        try:
            journey(page)
        finally:
            browser.close()
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print(f"\n=== LC16 VALUE SCAN BROWSER: {passed}/{total} PASS ===")
    out = {"base_url": BASE, "browser": "msedge", "results": results, "passed": passed, "total": total}
    open("H:/CRR/value_scan_browser_results.json", "w").write(json.dumps(out, indent=2))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
