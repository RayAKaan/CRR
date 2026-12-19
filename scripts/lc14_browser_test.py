"""LC14 - Real browser verification of the CRR Workspace using Playwright + Edge.

Tests the workspace areas: login, dashboard, sections, dataset load, Arabic/RTL,
and records reproducible evidence.
"""

import json
import os
import sys

sys.path.insert(0, "src")

from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "passed": bool(ok), "detail": detail})
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page()
    try:
        # 1. Login page
        r = page.goto(f"{BASE}/workspace/login", timeout=30000)
        check(
            "login page loads",
            r is not None and r.status == 200,
            f"status {r.status if r else 'none'}",
        )
        check("login form present", page.locator("input[name='api_key']").count() == 1)

        # 2. Sign in
        page.fill("input[name='api_key']", KEY)
        page.click("button[type='submit']")
        page.wait_for_load_state("domcontentloaded")
        check(
            "login redirects to dashboard",
            "/workspace" in page.url and "login" not in page.url,
            page.url,
        )
        check("dashboard renders tenant", page.locator("text=Demo tenant").count() >= 1)

        # 3. Sections index (17 areas)
        r = page.goto(f"{BASE}/workspace/sections", timeout=30000)
        check(
            "sections page loads",
            r is not None and r.status == 200,
            f"status {r.status if r else 'none'}",
        )

        # 4. Datasets page + load dataset A
        page.goto(f"{BASE}/workspace/datasets", timeout=30000)
        check("datasets page loads", page.locator("table").count() >= 1)

        # 4b. W1: load a dataset through the UI and run a real assessment
        page.click("form[action='/workspace/datasets/A_hdpe_pellet/load'] button")
        page.wait_for_load_state("domcontentloaded")
        check("dataset A loaded via UI", "Loaded A_hdpe_pellet" in page.content())

        page.goto(f"{BASE}/workspace/run", timeout=30000)
        page.select_option("select[name='resource_state_id']", index=0)
        page.select_option("select[name='demand_id']", index=0)
        page.click("form button[type='submit']")
        page.wait_for_load_state("domcontentloaded")
        run_html = page.content()
        check(
            "assessment produces candidate results",
            "FEASIBLE" in run_html or "INFEASIBLE" in run_html or "candidate" in run_html.lower(),
        )

        # persistence: the records survive a reload of the dashboard
        page.goto(f"{BASE}/workspace", timeout=30000)
        check("workspace data persisted after reload", "Resource states" in page.content())

        # 4c. Saved assessment: reopen and report generation (Journey B/E)
        page.goto(f"{BASE}/workspace/run", timeout=30000)
        page.select_option("select[name='resource_state_id']", index=0)
        page.select_option("select[name='demand_id']", index=0)
        page.click("form button[type='submit']")
        page.wait_for_load_state("domcontentloaded")
        check("assessment redirects to a saved run", "/workspace/runs/" in page.url, page.url)
        saved_html = page.content()
        run_id = page.url.rstrip("/").split("/")[-1]
        check("saved run shows results", "FEASIBLE" in saved_html or "INFEASIBLE" in saved_html)
        check(
            "saved run offers report exports",
            "export.json" in saved_html and "export.csv" in saved_html,
        )
        rep_json = page.request.get(f"{BASE}/workspace/runs/{run_id}/export.json")
        rep_csv = page.request.get(f"{BASE}/workspace/runs/{run_id}/export.csv")
        ok_json = rep_json.ok
        ok_csv = rep_csv.ok
        check("JSON report retrievable", ok_json, str(rep_json.status))
        check("CSV report retrievable", ok_csv and "," in rep_csv.text(), str(rep_csv.status))

        # 4e. W2: demand-first assessment through the UI
        page.goto(f"{BASE}/workspace/run", timeout=30000)
        page.select_option("select[name='mode']", value="demand_first")
        page.select_option("select[name='resource_state_id']", index=0)
        page.select_option("select[name='demand_id']", index=0)
        page.click("form button[type='submit']")
        page.wait_for_load_state("domcontentloaded")
        check("demand-first assessment executes", "/workspace/runs/" in page.url, page.url)

        # 4f. W3: an economic change changes the result, saved runs stay immutable
        saved_json_before = page.request.get(f"{BASE}/workspace/runs/{run_id}/export.json").text()
        page.goto(f"{BASE}/workspace/run", timeout=30000)
        page.select_option("select[name='mode']", value="resource_first")
        page.select_option("select[name='resource_state_id']", index=0)
        page.select_option("select[name='demand_id']", index=0)
        page.fill("input[name='transport']", "9999")
        page.click("form button[type='submit']")
        page.wait_for_load_state("domcontentloaded")
        changed_id = page.url.rstrip("/").split("/")[-1]
        changed_json = page.request.get(f"{BASE}/workspace/runs/{changed_id}/export.json").text()
        check("economic change produces a different result", changed_json != saved_json_before)
        saved_json_after = page.request.get(f"{BASE}/workspace/runs/{run_id}/export.json").text()
        if saved_json_after != saved_json_before:
            open("H:/CRR/.deploy/immut_before.json", "w", encoding="utf-8").write(saved_json_before)
            open("H:/CRR/.deploy/immut_after.json", "w", encoding="utf-8").write(saved_json_after)
        check("earlier saved run remains immutable", saved_json_after == saved_json_before)
        check(
            "earlier saved run still reopens",
            page.request.get(f"{BASE}/workspace/runs/{run_id}").ok,
        )

        # 4g. authorization: a saved run requires an authenticated session
        anon = browser.new_context()  # no cookies
        ap = anon.new_page()
        ap.goto(f"{BASE}/workspace/runs/{run_id}", timeout=30000)
        check("unauthenticated run access redirects to login", "login" in ap.url, ap.url)
        anon.close()

        # 4d. Arabic / RTL workspace
        page.goto(f"{BASE}/workspace/i18n/ar", timeout=30000)
        html = page.content()
        check("Arabic page renders RTL", 'dir="rtl"' in html.lower() or "rtl" in html, "dir attr")
        check(
            "Arabic translation present",
            "القائمة" in html or "لوحة" in html or "مرحب" in html or "الرئيسية" in html,
            "arabic text",
        )

        # 6. Logout
        page.goto(f"{BASE}/workspace/logout", timeout=30000)
        page.wait_for_load_state("domcontentloaded")
        check("logout redirects to login", "login" in page.url, page.url)
    finally:
        browser.close()

passed = sum(1 for r in results if r["passed"])
print(f"\n=== LC14 BROWSER VERIFICATION: {passed}/{len(results)} PASS ===")
out = {
    "base_url": BASE,
    "browser": "msedge",
    "results": results,
    "passed": passed,
    "total": len(results),
}
open("H:/CRR/browser_acceptance_results.json", "w").write(json.dumps(out, indent=2))
sys.exit(0 if passed == len(results) else 1)
